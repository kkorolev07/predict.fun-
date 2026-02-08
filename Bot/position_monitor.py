"""
==========================================================
МОНИТОРИНГ ПОЗИЦИИ В СТАКАНЕ PREDICT.FUN
==========================================================

Модуль для отслеживания позиции ордера в orderbook.

Функции:
- Определение позиции ордера в стакане
- Расчёт безопасной цены (3-е место от лучшего)
- Проверка необходимости переставки

ИСПРАВЛЕНИЯ:
- Добавлены таймауты на запросы
- Добавлена обработка исключений
- Настройки берутся из settings.py
- Rate limiting через api_client

==========================================================
"""
import time
import requests
from typing import Dict, Any, Optional

from config import config
from logger import setup_logger
from settings import get_setting

log = setup_logger("Monitor")

# Таймаут для HTTP запросов
REQUEST_TIMEOUT = 15
# Повторы при сбоях DNS/сети
ORDERBOOK_MAX_RETRIES = 3
ORDERBOOK_RETRY_DELAY = 2


def get_min_price() -> int:
    """Получает минимальную цену из настроек."""
    return get_setting("min_price", 10)


def get_max_price() -> int:
    """Получает максимальную цену из настроек."""
    return get_setting("max_price", 90)


def get_safe_position() -> int:
    """Получает безопасную позицию из настроек."""
    return get_setting("safe_position", 3)


# УДАЛЕНО: Константы больше не экспортируются
# Используйте функции get_min_price(), get_max_price(), get_safe_position()
# чтобы всегда получать актуальные значения из настроек


# Rate limiting для прямых запросов
_last_request_time = 0.0
MIN_REQUEST_INTERVAL = 0.1


def _rate_limit():
    """Обеспечивает минимальный интервал между запросами."""
    global _last_request_time
    elapsed = time.time() - _last_request_time
    if elapsed < MIN_REQUEST_INTERVAL:
        time.sleep(MIN_REQUEST_INTERVAL - elapsed)
    _last_request_time = time.time()


def get_orderbook(market_id: int) -> Dict[str, Any]:
    """
    Получает orderbook для маркета. При сбоях DNS/сети делает несколько попыток.
    
    Args:
        market_id: ID маркета
        
    Returns:
        Словарь с bids и asks или пустой стакан при ошибке
    """
    headers = {"x-api-key": config.API_KEY}
    url = f"{config.BASE_URL}/v1/markets/{market_id}/orderbook"
    last_error = None

    for attempt in range(1, ORDERBOOK_MAX_RETRIES + 1):
        try:
            _rate_limit()
            resp = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
            if resp.status_code == 200:
                return resp.json().get("data", {"bids": [], "asks": []})
            log.warning(f"⚠️  Ошибка получения стакана ({resp.status_code}): {market_id}")
            return {"bids": [], "asks": []}
        except requests.exceptions.Timeout as e:
            last_error = e
            log.warning(f"⚠️  Таймаут стакана {market_id}, попытка {attempt}/{ORDERBOOK_MAX_RETRIES}")
        except requests.exceptions.RequestException as e:
            last_error = e
            is_dns = "resolve" in str(e).lower() or "nodename" in str(e).lower() or "NameResolutionError" in type(e).__name__
            if is_dns and attempt == 1:
                log.error(f"❌ Ошибка сети при получении стакана: {e}")
                log.info("💡 Проверьте интернет и DNS (например, в настройках Wi‑Fi укажите DNS 8.8.8.8 или 1.1.1.1).")
            else:
                log.error(f"❌ Ошибка сети при получении стакана: {e}")
            if attempt < ORDERBOOK_MAX_RETRIES:
                log.info(f"🔄 Повтор через {ORDERBOOK_RETRY_DELAY} сек...")
                time.sleep(ORDERBOOK_RETRY_DELAY)

    if last_error:
        if "resolve" in str(last_error).lower() or "nodename" in str(last_error).lower():
            log.error("❌ Не удалось разрешить api.predict.fun. Проверьте DNS и интернет.")
        else:
            log.error(f"❌ Стакан после {ORDERBOOK_MAX_RETRIES} попыток: {last_error}")
    return {"bids": [], "asks": []}


def get_safe_sell_price(orderbook: Dict[str, Any], is_no_outcome: bool = False) -> Optional[int]:
    """
    Определяет безопасную цену для SELL ордера.
    
    Возвращает цену на SAFE_POSITION месте от лучшего ask.
    Цена в центах (54 = 0.54).
    
    ВАЖНО для NO токенов:
    - Orderbook показывает цены YES токена
    - Для продажи NO используем: NO_price = 100 - YES_price
    - Смотрим на BIDS (покупатели YES = продавцы NO)
    
    Args:
        orderbook: Данные стакана
        is_no_outcome: True если продаём NO токен
    
    Returns:
        Цена в центах или None если нет подходящей
    """
    min_price = get_min_price()
    max_price = get_max_price()
    safe_position = get_safe_position()
    
    if is_no_outcome:
        # Для NO токена: смотрим на bids YES (инвертируем)
        # ВАЖНО: Для NO лучший ask = самая НИЗКАЯ цена
        # Чтобы быть ДАЛЬШЕ от исполнения, нужно ПОВЫШАТЬ цену
        bids = orderbook.get("bids", [])
        
        if not bids:
            return None
        
        if len(bids) < safe_position:
            # Мало ордеров - берём последний и добавляем отступ
            yes_price = int(bids[-1][0] * 100)
            no_price = 100 - yes_price
            safe_price = min(no_price + 1, max_price)  # +1 чтобы быть ДАЛЬШЕ
        else:
            # Берём bid на SAFE_POSITION месте
            yes_price = int(bids[safe_position - 1][0] * 100)
            no_price = 100 - yes_price
            safe_price = no_price + 1  # +1 цент ВЫШЕ (дальше от исполнения для NO)
        
        if safe_price < min_price or safe_price > max_price:
            return None
        
        return safe_price
    else:
        # Для YES токена: стандартная логика с asks
        asks = orderbook.get("asks", [])
        
        if not asks:
            return None
        
        if len(asks) < safe_position:
            last_price = int(asks[-1][0] * 100)
            safe_price = min(last_price + 1, max_price)
        else:
            target_price = int(asks[safe_position - 1][0] * 100)
            safe_price = target_price + 1
        
        if safe_price < min_price or safe_price > max_price:
            return None
        
        return safe_price


def find_order_position(orderbook: Dict[str, Any], our_price: float, is_no_outcome: bool = False) -> int:
    """
    Находит позицию нашего ордера в стакане.
    
    ВАЖНО: Orderbook агрегирует ордера по цене, поэтому мы не можем
    точно определить позицию нашего ордера. Возвращаем позицию
    ценового уровня как приближение.
    
    Args:
        orderbook: Данные стакана
        our_price: Наша цена (0.54)
        is_no_outcome: True если ищем NO ордер
        
    Returns:
        Позиция (1 = лучший) или -1 если не найден
    """
    # Допуск для сравнения цен (0.1 цента = 0.001)
    PRICE_TOLERANCE = 0.001
    
    if is_no_outcome:
        # Для NO: смотрим на bids (инвертированные) 
        bids = orderbook.get("bids", [])
        
        if not bids:
            return -1
        
        # Конвертируем нашу NO цену в YES
        yes_price = 1.0 - our_price
        
        for i, bid in enumerate(bids):
            if abs(bid[0] - yes_price) < PRICE_TOLERANCE:
                return i + 1
        return -1
    else:
        # Для YES: стандартно asks
        asks = orderbook.get("asks", [])
        
        if not asks:
            return -1
        
        for i, ask in enumerate(asks):
            if abs(ask[0] - our_price) < PRICE_TOLERANCE:
                return i + 1
        
        return -1


def should_move_order(current_position: int) -> bool:
    """
    Проверяет нужно ли переставить ордер.
    
    Returns:
        True если ордер слишком близко к исполнению (позиция < SAFE_POSITION)
    """
    safe_position = get_safe_position()
    
    if current_position == -1:
        return False  # Ордер не найден в стакане
    
    return current_position < safe_position


def is_price_at_boundary(price_cents: int) -> bool:
    """
    Проверяет достигла ли цена границы диапазона.
    
    Если цена на границе (min_price или max_price), 
    ордер следует закрыть для безопасности.
    
    Args:
        price_cents: Цена в центах
        
    Returns:
        True если цена на границе
    """
    min_price = get_min_price()
    max_price = get_max_price()
    return price_cents <= min_price or price_cents >= max_price


def is_price_safe(price_cents: int) -> bool:
    """
    Проверяет что цена в безопасном диапазоне.
    
    Args:
        price_cents: Цена в центах
        
    Returns:
        True если цена в допустимом диапазоне
    """
    min_price = get_min_price()
    max_price = get_max_price()
    return min_price < price_cents < max_price


def get_market_info(market_id: int) -> Dict[str, Any]:
    """
    Получает информацию о маркете.
    
    Args:
        market_id: ID маркета
        
    Returns:
        Словарь с данными маркета или пустой словарь при ошибке
    """
    headers = {"x-api-key": config.API_KEY}
    
    try:
        _rate_limit()
        
        resp = requests.get(
            f"{config.BASE_URL}/v1/markets/{market_id}",
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )
        
        if resp.status_code == 200:
            return resp.json().get("data", {})
        return {}
        
    except Exception as e:
        log.warning(f"⚠️  Ошибка получения маркета {market_id}: {e}")
        return {}


def format_orderbook_preview(orderbook: Dict[str, Any], our_price: float = None) -> str:
    """
    Форматирует превью стакана для логов.
    
    Args:
        orderbook: Данные стакана
        our_price: Наша цена (опционально, для маркировки)
        
    Returns:
        Форматированная строка
    """
    asks = orderbook.get("asks", [])[:5]
    lines = ["ASKS:"]
    
    for i, ask in enumerate(asks):
        marker = " 👈" if our_price and abs(ask[0] - our_price) < 0.005 else ""
        lines.append(f"  {i+1}. {ask[0]:.2f} x {ask[1]:,.0f}{marker}")
    
    return "\n".join(lines)


def get_current_best_price(orderbook: Dict[str, Any], is_no_outcome: bool = False) -> Optional[int]:
    """
    Получает текущую лучшую цену из стакана.
    
    Args:
        orderbook: Данные стакана
        is_no_outcome: True для NO токена
        
    Returns:
        Лучшая цена в центах или None
    """
    if is_no_outcome:
        bids = orderbook.get("bids", [])
        if not bids:
            return None
        yes_price = int(bids[0][0] * 100)
        return 100 - yes_price
    else:
        asks = orderbook.get("asks", [])
        if not asks:
            return None
        return int(asks[0][0] * 100)
