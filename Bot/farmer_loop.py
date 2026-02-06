"""
==========================================================
ЦИКЛ МОНИТОРИНГА LIQUIDITY FARMER
==========================================================

Модуль с основным циклом мониторинга и переставки ордеров.

ИСПРАВЛЕНИЯ:
- Исправлен парсинг positions (теперь это список)
- Добавлено логирование ошибок создания ордеров
- Добавлен graceful shutdown
- Используется is_no_token из utils
- Проверка на достижение границ цены
- Проверка на ту же цену при переставке
- Лимит на количество ордеров

==========================================================
"""
import time
import signal
import sys
import logging
from typing import Dict, Any, List

from logger import setup_logger
from order_manager import create_sell_order, cancel_orders
from position_monitor import (
    get_orderbook, get_safe_sell_price, find_order_position,
    should_move_order, format_orderbook_preview, is_price_at_boundary,
    get_current_best_price
)
from get_event_dates import get_event_dates
from settings import get_setting
from get_positions import get_positions
from auth import refresh_jwt
from utils import is_no_token, generate_unique_key, wei_to_shares, MAX_ORDERS_PER_BATCH, MIN_ORDER_SIZE
from telegram_notifier import send_logs, TelegramLogHandler, flush_logs

log = setup_logger("FarmerLoop")

# Добавляем Telegram handler к корневому логгеру, чтобы уведомления шли из всех модулей:
# создание ордеров (OrderManager, Farmer), запуск цикла (FarmerLoop) и т.д.
_root_logger = logging.getLogger()
if not any(isinstance(h, TelegramLogHandler) for h in _root_logger.handlers):
    _root_logger.addHandler(TelegramLogHandler(level=logging.INFO))

# Интервал обновления JWT (в секундах) - каждые 30 минут
JWT_REFRESH_INTERVAL = 30 * 60

# Флаг для graceful shutdown
_shutdown_requested = False


def _signal_handler(signum, frame):
    """Обработчик сигналов для graceful shutdown."""
    global _shutdown_requested
    _shutdown_requested = True
    log.info("\n⛔ Получен сигнал завершения...")


def get_current_shares(client, token_id: str) -> int:
    """
    Получает актуальное количество shares для токена из позиций.
    
    Важно для обнаружения частичного исполнения ордера.
    
    Args:
        client: API клиент
        token_id: ID токена
        
    Returns:
        Количество shares или 0 если не найдено
    """
    try:
        # get_positions возвращает СПИСОК позиций, не словарь!
        positions = get_positions(client)
        
        if not positions:
            return 0
        
        # positions - это список словарей
        for pos in positions:
            outcome = pos.get("outcome", {})
            if outcome.get("onChainId") == token_id:
                amount_wei = int(pos.get("amount", 0))
                return wei_to_shares(amount_wei)
        
        return 0
        
    except Exception as e:
        log.warning(f"⚠️  Ошибка получения текущих shares: {e}")
        return 0


def place_initial_orders(farmer, eligible_positions: list) -> Dict[str, Dict]:
    """
    Выставляет начальные ордера для всех позиций.
    
    Args:
        farmer: Объект LiquidityFarmer
        eligible_positions: Список подходящих позиций
        
    Returns:
        Словарь активных ордеров {unique_key: order_info}
    """
    active_orders = {}
    created_count = 0
    
    for item in eligible_positions:
        # Лимит на количество ордеров за раз
        if created_count >= MAX_ORDERS_PER_BATCH:
            log.warning(f"⚠️  Достигнут лимит {MAX_ORDERS_PER_BATCH} ордеров за раз")
            break
        
        market = item["market"]
        outcome = item["outcome"]
        position = item["position"]
        orderbook = item["orderbook"]
        
        market_id = market.get("id")
        token_id = outcome.get("onChainId", "")
        shares = wei_to_shares(int(position.get("amount", 0)))
        
        # Генерируем уникальный ключ безопасно
        unique_key = generate_unique_key(market_id, token_id)
        
        # Проверка минимального размера
        if shares < MIN_ORDER_SIZE:
            log.warning(f"⚠️  {market.get('title')[:30]}: слишком мало shares ({shares})")
            continue
        
        # Определяем тип токена (YES/NO)
        is_no = is_no_token(outcome)
        
        # Определяем безопасную цену с учётом типа токена
        safe_price = get_safe_sell_price(orderbook, is_no_outcome=is_no)
        if not safe_price:
            log.warning(f"⚠️  {market.get('title')[:30]}: не удалось определить цену")
            continue
        
        # Проверяем что цена не на границе
        if is_price_at_boundary(safe_price):
            log.warning(f"⚠️  {market.get('title')[:30]}: цена на границе ({safe_price/100:.2f})")
            continue
        
        # Получаем инфо о маркете
        is_neg_risk = market.get("isNegRisk", False)
        is_yield_bearing = market.get("isYieldBearing", False)
        
        # Создаём ордер
        result = create_sell_order(
            builder=farmer.builder,
            token_id=token_id,
            shares=shares,
            price_cents=safe_price,
            is_neg_risk=is_neg_risk,
            is_yield_bearing=is_yield_bearing,
            jwt_token=farmer.client.jwt_token
        )
        
        if result:
            active_orders[unique_key] = {
                "order_id": result.get("orderId"),
                "price": safe_price / 100,
                "shares": shares,
                "token_id": token_id,
                "market_id": market_id,
                "market": market,
                "outcome": outcome,
                "is_no": is_no
            }
            token_type = "NO" if is_no else "YES"
            log.info(f"✅ {market.get('title')[:30]} [{outcome.get('name')}] ({token_type}): "
                     f"SELL {shares} @ {safe_price/100:.2f}")
            created_count += 1
        else:
            # Логируем ошибку создания
            log.error(f"❌ Не удалось создать ордер: {market.get('title')[:30]} [{outcome.get('name')}]")
    
    return active_orders


def monitor_and_adjust(farmer, active_orders: Dict[str, Dict], last_date_check: float = 0) -> tuple:
    """
    Мониторит и переставляет ордера при необходимости.
    
    Args:
        farmer: Объект LiquidityFarmer
        active_orders: Текущие активные ордера
        last_date_check: Время последней проверки даты события (timestamp)
        
    Returns:
        Tuple (обновлённый словарь активных ордеров, новое время проверки даты)
    """
    global _shutdown_requested
    
    updated_orders = dict(active_orders)
    
    # Получаем настройки
    check_event_date = get_setting("check_event_date", True)
    min_hours = get_setting("min_hours_before_event", 24)  # часов до конца события (1 = 1 час, 24 = 1 день)
    
    # Проверяем дату события реже (раз в 60 секунд) для оптимизации
    current_time = time.time()
    should_check_date = check_event_date and (current_time - last_date_check >= 60)
    
    for unique_key, order_info in list(active_orders.items()):
        # Проверяем запрос на остановку
        if _shutdown_requested:
            break
        
        market = order_info["market"]
        outcome = order_info["outcome"]
        market_id = order_info.get("market_id", market.get("id"))
        our_price = order_info["price"]
        old_order_id = order_info.get("order_id")
        is_paused = old_order_id is None and order_info.get("paused_reason") == "boundary"
        
        # Определяем тип токена (YES/NO)
        is_no = order_info.get("is_no", is_no_token(outcome))
        
        # Проверяем дату события (если включено и прошло достаточно времени)
        if should_check_date:
            try:
                dates = get_event_dates(farmer.client, market)
                if dates.get("time_remaining"):
                    days, hours, mins, secs = dates["time_remaining"]
                    remaining_hours = days * 24 + hours + mins / 60.0 + secs / 3600.0
                    if remaining_hours < min_hours:
                        log.warning(f"⏰ {market.get('title')[:30]} [{outcome.get('name')}]: < {min_hours} ч до события - отмена!")
                        if old_order_id:
                            success, _ = cancel_orders([old_order_id], farmer.client.jwt_token)
                            if success:
                                del updated_orders[unique_key]
                        else:
                            del updated_orders[unique_key]
                        continue
            except Exception as e:
                log.warning(f"⚠️  Ошибка проверки даты: {e}")
        
        # Позиция в ожидании (цена вышла из диапазона) — проверяем возврат цены и повторный вход
        if is_paused:
            orderbook = get_orderbook(market_id)
            if not orderbook.get("asks") and not orderbook.get("bids"):
                continue
            current_best = get_current_best_price(orderbook, is_no_outcome=is_no)
            if current_best and is_price_at_boundary(current_best):
                continue  # Цена всё ещё на границе — ждём
            current_shares = get_current_shares(farmer.client, order_info["token_id"])
            if current_shares < MIN_ORDER_SIZE:
                log.warning(f"⚠️  Позиция продана полностью - убираем из мониторинга")
                del updated_orders[unique_key]
                continue
            safe_price = get_safe_sell_price(orderbook, is_no_outcome=is_no)
            if not safe_price or is_price_at_boundary(safe_price):
                continue
            log.info(f"🔄 {market.get('title')[:30]} [{outcome.get('name')}]: цена в диапазоне — повторный вход")
            result = create_sell_order(
                builder=farmer.builder,
                token_id=order_info["token_id"],
                shares=current_shares,
                price_cents=safe_price,
                is_neg_risk=market.get("isNegRisk", False),
                is_yield_bearing=market.get("isYieldBearing", False),
                jwt_token=farmer.client.jwt_token
            )
            if result:
                updated_orders[unique_key]["order_id"] = result.get("orderId")
                updated_orders[unique_key]["price"] = safe_price / 100
                updated_orders[unique_key]["shares"] = current_shares
                updated_orders[unique_key].pop("paused_reason", None)
                log.info(f"✅ Повторный вход: SELL {current_shares} @ {safe_price/100:.2f}")
            continue
        
        # Получаем свежий orderbook
        orderbook = get_orderbook(market_id)
        
        if not orderbook.get("asks") and not orderbook.get("bids"):
            log.warning(f"⚠️  Пустой стакан для {market.get('title')[:30]}")
            continue
        
        # Проверяем текущую лучшую цену - не достигла ли она границы
        current_best = get_current_best_price(orderbook, is_no_outcome=is_no)
        if current_best and is_price_at_boundary(current_best):
            log.warning(f"🚨 {market.get('title')[:30]}: цена на границе ({current_best/100:.2f}) - отмена, ожидание возврата в диапазон")
            if old_order_id:
                success, _ = cancel_orders([old_order_id], farmer.client.jwt_token)
                if success:
                    updated_orders[unique_key]["order_id"] = None
                    updated_orders[unique_key]["paused_reason"] = "boundary"
            continue
        
        # Находим позицию ордера с учётом типа токена
        position = find_order_position(orderbook, our_price, is_no_outcome=is_no)
        
        if should_move_order(position):
            token_type = "NO" if is_no else "YES"
            log.warning(f"⚠️  {market.get('title')[:30]} [{outcome.get('name')}] ({token_type}): позиция {position} - переставка!")
            
            # Определяем новую цену ПЕРЕД отменой с учётом типа токена
            new_price = get_safe_sell_price(orderbook, is_no_outcome=is_no)
            
            if not new_price:
                log.warning(f"⚠️  Не удалось определить новую цену - пропускаем")
                continue
            
            # Проверяем что цена не на границе
            if is_price_at_boundary(new_price):
                log.warning(f"🚨 Новая цена на границе ({new_price/100:.2f}) - отмена, ожидание возврата в диапазон")
                success, _ = cancel_orders([old_order_id], farmer.client.jwt_token)
                if success:
                    updated_orders[unique_key]["order_id"] = None
                    updated_orders[unique_key]["paused_reason"] = "boundary"
                continue
            
            # Проверяем что новая цена отличается от текущей
            if new_price == int(our_price * 100):
                log.info(f"ℹ️  Цена не изменилась ({new_price/100:.2f}) - пропускаем")
                continue
            
            # ШАГ 1: СНАЧАЛА отменяем старый ордер (освобождаем shares)
            log.info(f"🗑️  Отмена старого ордера {old_order_id}...")
            cancel_success, cancelled_count = cancel_orders([old_order_id], farmer.client.jwt_token)
            
            if not cancel_success:
                log.error(f"❌ Не удалось отменить ордер - пропускаем переставку")
                continue
            
            # Небольшая пауза чтобы API успел обработать отмену
            time.sleep(0.5)
            
            # Проверяем актуальное количество shares (на случай частичного исполнения)
            current_shares = get_current_shares(farmer.client, order_info["token_id"])
            
            if current_shares < MIN_ORDER_SIZE:
                log.warning(f"⚠️  Позиция продана полностью - убираем из мониторинга")
                del updated_orders[unique_key]
                continue
            
            if current_shares != order_info["shares"]:
                log.info(f"📊 Частичное исполнение: {order_info['shares']} -> {current_shares} shares")
            
            # ШАГ 2: ПОТОМ создаём новый ордер с актуальным количеством
            log.info(f"📝 Создание нового ордера @ {new_price/100:.2f} ({current_shares} shares)...")
            result = create_sell_order(
                builder=farmer.builder,
                token_id=order_info["token_id"],
                shares=current_shares,
                price_cents=new_price,
                is_neg_risk=market.get("isNegRisk", False),
                is_yield_bearing=market.get("isYieldBearing", False),
                jwt_token=farmer.client.jwt_token
            )
            
            if result:
                updated_orders[unique_key]["order_id"] = result.get("orderId")
                updated_orders[unique_key]["price"] = new_price / 100
                updated_orders[unique_key]["shares"] = current_shares
                log.info(f"✅ Переставлен на {new_price/100:.2f}")
            else:
                # Не удалось создать новый ордер - убираем из активных
                log.error(f"❌ Не удалось создать новый ордер! Позиция без защиты!")
                del updated_orders[unique_key]
    
    # Обновляем время последней проверки даты
    if should_check_date:
        last_date_check = current_time
    
    return updated_orders, last_date_check


def run_farmer_loop(farmer, active_orders: Dict[str, Dict]):
    """
    Основной цикл мониторинга.
    
    Args:
        farmer: Объект LiquidityFarmer
        active_orders: Начальные активные ордера
    """
    global _shutdown_requested
    _shutdown_requested = False
    
    # Устанавливаем обработчики сигналов для graceful shutdown
    original_sigint = signal.signal(signal.SIGINT, _signal_handler)
    original_sigterm = signal.signal(signal.SIGTERM, _signal_handler)
    
    check_interval = get_setting("check_interval", 10)
    check_event_date = get_setting("check_event_date", True)
    min_hours = get_setting("min_hours_before_event", 24)
    
    log.info("=" * 60)
    log.info("🔄 ЗАПУСК ЦИКЛА МОНИТОРИНГА")
    log.info(f"   Интервал: {check_interval} сек")
    log.info(f"   Активных ордеров: {len(active_orders)}")
    date_check = "✅ ВКЛ" if check_event_date else "❌ ВЫКЛ"
    log.info(f"   Проверка даты события: {date_check}" + (f" (отмена за {min_hours} ч до конца)" if check_event_date else ""))
    log.info(f"   Обновление JWT: каждые {JWT_REFRESH_INTERVAL // 60} мин")
    log.info("=" * 60)
    
    # Отправляем логи запуска сразу
    flush_logs()
    
    # Счётчик для отслеживания времени с последнего обновления JWT
    time_since_jwt_refresh = 0
    
    # Время последней проверки даты события (для оптимизации)
    last_date_check_time = 0
    
    try:
        while active_orders and not _shutdown_requested:
            time.sleep(check_interval)
            time_since_jwt_refresh += check_interval
            
            if _shutdown_requested:
                break
            
            # Периодическое обновление JWT
            if time_since_jwt_refresh >= JWT_REFRESH_INTERVAL:
                try:
                    refresh_jwt(farmer.client)
                    # Также нужно пересоздать builder с новым токеном
                    farmer.refresh_builder()
                except Exception as e:
                    log.error(f"❌ Ошибка обновления JWT: {e}")
                time_since_jwt_refresh = 0
            
            log.info(f"🔍 Проверка {len(active_orders)} ордеров...")
            active_orders, last_date_check_time = monitor_and_adjust(farmer, active_orders, last_date_check_time)
            
    except Exception as e:
        log.error(f"❌ Критическая ошибка в цикле: {e}")
    finally:
        # Восстанавливаем оригинальные обработчики
        signal.signal(signal.SIGINT, original_sigint)
        signal.signal(signal.SIGTERM, original_sigterm)
        
        log.info("\n⛔ Остановка Farmer...")
        
        # Отменяем все ордера с обработкой ошибок
        order_ids = [o["order_id"] for o in active_orders.values() if o.get("order_id")]
        if order_ids:
            log.info(f"🗑️  Отмена {len(order_ids)} ордеров...")
            try:
                success, count = cancel_orders(order_ids, farmer.client.jwt_token)
                if success and count > 0:
                    log.info(f"✅ Отменено {count} ордеров")
                elif success and count == 0:
                    log.warning("⚠️  Ордера не найдены (возможно уже отменены)")
                else:
                    log.error("❌ Не удалось отменить ордера!")
            except Exception as e:
                log.error(f"❌ Ошибка при отмене ордеров: {e}")
                log.warning("⚠️  Возможно остались активные ордера!")
        
        log.info("✅ Farmer остановлен")
        
        # Отправляем накопленные логи
        flush_logs()
