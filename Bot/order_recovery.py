"""
==========================================================
ВОССТАНОВЛЕНИЕ ОРДЕРОВ ПРИ ПЕРЕЗАПУСКЕ
==========================================================

Модуль для обнаружения и взятия под управление
существующих ордеров после перезапуска бота.

Функции:
- Получение активных ордеров пользователя
- Сопоставление ордеров с позициями
- Восстановление состояния для мониторинга

==========================================================
"""
from typing import Dict, Any, List, Tuple

from api_client import APIClient
from logger import setup_logger
from utils import is_no_token, generate_unique_key, wei_to_shares

log = setup_logger("Recovery")


def get_user_orders(client: APIClient) -> List[Dict[str, Any]]:
    """
    Получает все активные ордера пользователя.
    
    Args:
        client: API клиент с JWT токеном
        
    Returns:
        Список активных ордеров
    """
    try:
        response = client.get("/v1/orders", authenticated=True)
        return response.get("data", [])
    except Exception as e:
        log.error(f"❌ Ошибка получения ордеров: {e}")
        return []


def get_order_details(client: APIClient, order_id: str) -> Dict[str, Any]:
    """
    Получает детали ордера по ID.
    
    Args:
        client: API клиент с JWT токеном
        order_id: ID ордера
        
    Returns:
        Словарь с деталями ордера
    """
    try:
        response = client.get(f"/v1/orders/{order_id}", authenticated=True)
        return response.get("data", {})
    except Exception as e:
        log.warning(f"⚠️  Ошибка получения деталей ордера: {e}")
        return {}


def match_orders_with_positions(
    orders: List[Dict],
    positions: List[Dict]
) -> Dict[str, Dict]:
    """
    Сопоставляет ордера с позициями.
    
    Обрабатывает:
    - Полные ордера
    - Частично исполненные ордера (remainingAmount < makerAmount)
    
    Args:
        orders: Список активных ордеров
        positions: Список позиций пользователя
        
    Returns:
        Dict {unique_key: order_info} where unique_key = f"{market_id}_{token_id_prefix}"
    """
    matched: Dict[str, Dict] = {}
    
    # Создаём маппинг token_id -> position info
    token_map: Dict[str, Dict] = {}
    for pos in positions:
        outcome = pos.get("outcome", {})
        market = pos.get("market", {})
        token_id = outcome.get("onChainId")
        
        if token_id:
            token_map[token_id] = {
                "position": pos,
                "market": market,
                "outcome": outcome
            }
    
    # Ищем совпадения
    for order_data in orders:
        order_id = order_data.get("id")
        market_id = order_data.get("marketId")
        
        # tokenId внутри вложенного order объекта
        inner_order = order_data.get("order", {})
        token_id = inner_order.get("tokenId")
        
        if not token_id:
            continue
            
        if token_id in token_map:
            pos_info = token_map[token_id]
        else:
            # Ордер без позиции - всё равно берём под управление
            pos_info = {"market": {"id": market_id}, "outcome": {}, "position": {}}
        
        # Извлекаем цену из amounts
        maker = int(inner_order.get("makerAmount", 0))
        taker = int(inner_order.get("takerAmount", 0))
        price = taker / maker if maker > 0 else 0
        
        # Проверяем частичное исполнение
        remaining_amount = int(order_data.get("remainingAmount", maker))
        filled_amount = maker - remaining_amount
        shares = wei_to_shares(remaining_amount)  # Оставшееся количество
        
        if filled_amount > 0:
            filled_shares = wei_to_shares(filled_amount)
            log.info(f"📊 Ордер частично исполнен: {filled_shares} shares уже продано")
        
        # Определяем тип токена (YES/NO)
        outcome = pos_info.get("outcome", {})
        is_no = is_no_token(outcome)
        
        # Генерируем уникальный ключ безопасно
        unique_key = generate_unique_key(market_id, token_id)
        
        matched[unique_key] = {
            "order_id": str(order_id),
            "order_hash": inner_order.get("hash"),
            "price": float(price),
            "shares": shares,  # Оставшееся количество
            "original_shares": wei_to_shares(maker),  # Изначальное количество
            "token_id": token_id,
            "market_id": market_id,
            "market": pos_info.get("market", {}),
            "outcome": outcome,
            "status": order_data.get("status", "UNKNOWN"),
            "is_no": is_no  # Тип токена
        }
        
        market_title = pos_info.get("market", {}).get("title", f"Market {market_id}")
        outcome_name = outcome.get("name", "N/A")
        token_type = "NO" if is_no else "YES"
        log.info(f"🔗 Найден ордер: {market_title[:35]} [{outcome_name}] ({token_type})")
    
    return matched


def recover_orders(client: APIClient, positions: List[Dict]) -> Tuple[Dict[str, Dict], int]:
    """
    Восстанавливает контроль над существующими ордерами.
    
    Args:
        client: API клиент с JWT токеном
        positions: Список позиций пользователя
        
    Returns:
        Tuple (matched_orders: Dict[str, Dict], count: int)
    """
    log.info("=" * 60)
    log.info("🔄 ВОССТАНОВЛЕНИЕ ОРДЕРОВ")
    log.info("=" * 60)
    
    # Получаем активные ордера
    orders = get_user_orders(client)
    log.info(f"📋 Найдено активных ордеров: {len(orders)}")
    
    if not orders:
        log.info("✅ Нет ордеров для восстановления")
        return {}, 0
    
    # Сопоставляем с позициями
    matched = match_orders_with_positions(orders, positions)
    
    log.info(f"✅ Восстановлено ордеров: {len(matched)}")
    log.info("=" * 60)
    
    return matched, len(matched)


def display_recovered_orders(orders: Dict[str, Dict]) -> None:
    """
    Выводит информацию о восстановленных ордерах.
    
    Args:
        orders: Словарь восстановленных ордеров
    """
    if not orders:
        return
    
    log.info("📋 ОРДЕРА ПОД УПРАВЛЕНИЕМ:")
    log.info("-" * 60)
    
    for key, info in orders.items():
        market = info.get("market", {})
        outcome = info.get("outcome", {})
        market_title = market.get("title", f"Market {info.get('market_id')}")
        outcome_name = outcome.get("name", "N/A")
        token_type = "NO" if info.get("is_no") else "YES"
        
        log.info(f"  📌 {market_title[:45]}")
        log.info(f"      Исход: {outcome_name} ({token_type})")
        log.info(f"      ID: {info.get('order_id')} | "
                 f"Цена: {info.get('price', 0):.2f} | "
                 f"Shares: {info.get('shares', 0):,}")
        log.info("")
