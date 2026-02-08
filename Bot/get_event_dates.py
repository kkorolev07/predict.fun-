"""
==========================================================
ОПРЕДЕЛЕНИЕ ДАТ СОБЫТИЙ PREDICT.FUN
==========================================================

Этот модуль отвечает за:
- Получение дат начала/окончания события
- Расчёт оставшегося времени до события
- Парсинг дат из категории и ticker

Даты берутся из:
1. Category API: startsAt, endsAt (главный источник)
2. kalshiMarketTicker: содержит дату в формате YYMMMDD

Endpoint: GET /v1/categories/{slug}

==========================================================
"""
import re
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple

from api_client import APIClient
from logger import setup_logger

log = setup_logger("EventDates")

# Маппинг месяцев для парсинга ticker
MONTHS = {
    'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4,
    'MAY': 5, 'JUN': 6, 'JUL': 7, 'AUG': 8,
    'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
}


# Таймаут для запроса категории (часто отвечает дольше остальных эндпоинтов)
CATEGORY_REQUEST_TIMEOUT = 30

# Кэш категорий: slug -> (data, timestamp). TTL 55 сек (меньше интервала проверки 60)
_category_cache: Dict[str, tuple] = {}
CATEGORY_CACHE_TTL = 55


def get_category_info(client: APIClient, category_slug: str) -> Dict[str, Any]:
    """
    Получает информацию о категории включая даты.
    Использует кэш для уменьшения дублирующих запросов.
    
    Endpoint: GET /v1/categories/{slug}
    
    Args:
        client: API клиент
        category_slug: Slug категории (например: ole-miss-vs-georgia)
        
    Returns:
        Словарь с данными категории включая startsAt, endsAt
    """
    now = time.time()
    if category_slug in _category_cache:
        cached_data, cached_at = _category_cache[category_slug]
        if now - cached_at < CATEGORY_CACHE_TTL:
            log.debug(f"Кэш категории: {category_slug}")
            return cached_data
        del _category_cache[category_slug]
    
    log.debug(f"Запрос категории: {category_slug}")
    response = client.get(
        f"/v1/categories/{category_slug}",
        timeout=CATEGORY_REQUEST_TIMEOUT
    )
    data = response.get("data", {})
    # Кэшируем только успешный ответ с датами (не пустой/ошибочный)
    if data and (data.get("startsAt") or data.get("endsAt")):
        _category_cache[category_slug] = (data, now)
    return data


def parse_date_from_ticker(ticker: str) -> Optional[datetime]:
    """
    Парсит дату из kalshiMarketTicker.
    
    Формат: KXNCAAFGAME-26JAN01MISSUGA-MISS
    Извлекает: 26JAN01 → January 01, 2026
    
    Args:
        ticker: Строка ticker (например: KXNCAAFGAME-26JAN01MISSUGA-MISS)
        
    Returns:
        datetime или None если не удалось распарсить
    """
    if not ticker:
        return None
    
    # Паттерн: YYMMMDD (год, месяц 3 буквы, день)
    pattern = r'(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(\d{2})'
    match = re.search(pattern, ticker, re.IGNORECASE)
    
    if not match:
        return None
    
    year = int('20' + match.group(1))
    month = MONTHS.get(match.group(2).upper(), 1)
    day = int(match.group(3))
    
    try:
        return datetime(year, month, day, tzinfo=timezone.utc)
    except ValueError:
        return None


def parse_iso_date(date_str: str) -> Optional[datetime]:
    """
    Парсит ISO дату из API.
    
    Args:
        date_str: Строка даты (например: 2026-01-02T04:00:00.000Z)
        
    Returns:
        datetime или None
    """
    if not date_str:
        return None
    
    try:
        # Убираем Z и парсим
        date_str = date_str.replace('Z', '+00:00')
        return datetime.fromisoformat(date_str)
    except (ValueError, AttributeError):
        return None


def get_time_remaining(end_date: datetime) -> Tuple[int, int, int, int]:
    """
    Вычисляет оставшееся время до даты.
    
    Args:
        end_date: Дата окончания
        
    Returns:
        Tuple (дни, часы, минуты, секунды)
    """
    now = datetime.now(timezone.utc)
    delta = end_date - now
    
    if delta.total_seconds() < 0:
        return (0, 0, 0, 0)
    
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    return (days, hours, minutes, seconds)


def format_time_remaining(days: int, hours: int, mins: int, secs: int) -> str:
    """
    Форматирует оставшееся время в читаемую строку.
    """
    if days == 0 and hours == 0 and mins == 0 and secs == 0:
        return "⏰ Событие завершено!"
    
    parts = []
    if days > 0:
        parts.append(f"{days}д")
    if hours > 0:
        parts.append(f"{hours}ч")
    if mins > 0:
        parts.append(f"{mins}м")
    if days == 0 and hours == 0:
        parts.append(f"{secs}с")
    
    return " ".join(parts)


def get_event_dates(client: APIClient, market: Dict[str, Any]) -> Dict[str, Any]:
    """
    Получает даты события для маркета.
    
    Приоритет источников:
    1. Category API (startsAt, endsAt) - наиболее точно
    2. kalshiMarketTicker - резервный вариант
    
    Args:
        client: API клиент
        market: Данные маркета
        
    Returns:
        Словарь с датами:
        - starts_at: datetime начала
        - ends_at: datetime окончания
        - time_remaining: (days, hours, mins, secs)
        - time_remaining_str: Форматированная строка
        - is_ended: True если событие завершено
    """
    result = {
        "starts_at": None,
        "ends_at": None,
        "time_remaining": None,
        "time_remaining_str": "❓ Неизвестно",
        "is_ended": False,
        "source": None
    }
    
    # Пробуем получить из категории (API клиент уже делает retry, но при сбоях возвращаем пустой результат)
    category_slug = market.get("categorySlug")
    if category_slug:
        try:
            category = get_category_info(client, category_slug)
            starts_at = parse_iso_date(category.get("startsAt"))
            ends_at = parse_iso_date(category.get("endsAt"))
            
            if ends_at:
                result["starts_at"] = starts_at
                result["ends_at"] = ends_at
                result["source"] = "category"
        except Exception as e:
            log.warning(f"⚠️  Ошибка получения категории: {e}")
            # Одна повторная попытка при любой сетевой ошибке
            is_retryable = any(x in str(e).lower() for x in (
                "timed out", "timeout", "connection", "remote", "disconnected", "aborted"
            ))
            if is_retryable:
                try:
                    time.sleep(2)
                    # Сбрасываем кэш для повторной попытки
                    if category_slug in _category_cache:
                        del _category_cache[category_slug]
                    category = get_category_info(client, category_slug)
                    starts_at = parse_iso_date(category.get("startsAt"))
                    ends_at = parse_iso_date(category.get("endsAt"))
                    if ends_at:
                        result["starts_at"] = starts_at
                        result["ends_at"] = ends_at
                        result["source"] = "category"
                except Exception as e2:
                    log.warning(f"⚠️  Повторная попытка категории не удалась: {e2}")
    
    # Резервный вариант: парсинг из ticker
    if not result["ends_at"]:
        ticker = market.get("kalshiMarketTicker")
        if ticker:
            ticker_date = parse_date_from_ticker(ticker)
            if ticker_date:
                result["ends_at"] = ticker_date
                result["source"] = "ticker"
    
    # Вычисляем оставшееся время
    if result["ends_at"]:
        remaining = get_time_remaining(result["ends_at"])
        result["time_remaining"] = remaining
        result["time_remaining_str"] = format_time_remaining(*remaining)
        result["is_ended"] = all(v == 0 for v in remaining)
    
    return result


def display_event_dates(
    market_title: str,
    market_id: Any,
    dates: Dict[str, Any]
) -> None:
    """
    Красиво выводит информацию о датах события.
    """
    log.info("=" * 60)
    log.info(f"📅 {market_title[:50]}")
    log.info(f"   ID: {market_id}")
    log.info("-" * 60)
    
    if dates["ends_at"]:
        end_str = dates["ends_at"].strftime("%d %B %Y, %H:%M UTC")
        log.info(f"   📆 Окончание: {end_str}")
        log.info(f"   ⏳ Осталось: {dates['time_remaining_str']}")
        
        if dates["is_ended"]:
            log.info(f"   ⚠️  СОБЫТИЕ ЗАВЕРШЕНО!")
    else:
        log.info(f"   ❓ Дата окончания неизвестна")
    
    log.info(f"   📡 Источник: {dates.get('source', 'N/A')}")
    log.info("=" * 60)


# ==========================================================
# ЗАПУСК КАК ОТДЕЛЬНЫЙ СКРИПТ
# ==========================================================
if __name__ == "__main__":
    from auth import authenticate
    from get_positions import get_positions
    
    log.info("🚀 Определение дат событий")
    
    client = APIClient()
    authenticate(client)
    
    # Получаем позиции
    positions = get_positions(client)
    
    # Собираем уникальные маркеты
    seen = set()
    for pos in positions:
        market = pos.get("market", {})
        market_id = market.get("id")
        
        if market_id in seen:
            continue
        seen.add(market_id)
        
        title = market.get("question", market.get("title", "N/A"))
        
        # Получаем даты
        dates = get_event_dates(client, market)
        display_event_dates(title, market_id, dates)




