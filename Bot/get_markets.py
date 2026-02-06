"""
==========================================================
ПОЛУЧЕНИЕ МАРКЕТОВ PREDICT.FUN
==========================================================

Этот модуль отвечает за:
- Получение списка маркетов (GET /v1/markets)
- Получение маркета по ID (GET /v1/markets/{id})
- Форматированный вывод списка маркетов

Endpoint: GET /v1/markets
Требует: API ключ (только mainnet)

Параметры запроса:
- limit: Максимальное количество (по умолчанию 100)
- offset: Смещение для пагинации
- category: Фильтр по категории
- status: Фильтр по статусу (ACTIVE, RESOLVED, etc.)

Документация:
https://dev.predict.fun/get-markets
==========================================================
"""
from typing import List, Dict, Any, Optional

from api_client import APIClient
from logger import setup_logger

# Создаём логгер для этого модуля
log = setup_logger("Markets")


def get_markets(
    client: APIClient,
    limit: int = 20,
    status: Optional[str] = None,
    category: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Получает список маркетов с API.
    
    Endpoint: GET /v1/markets
    
    Args:
        client: API клиент
        limit: Максимальное количество маркетов (1-100)
        status: Фильтр по статусу (ACTIVE, RESOLVED, PAUSED)
        category: Фильтр по категории (crypto, sports, etc.)
        
    Returns:
        Список словарей с данными маркетов:
        - id: ID маркета
        - title: Название
        - status: Статус
        - volume: Объём торгов
        - И другие поля...
    """
    log.info(f"📈 Запрос маркетов (лимит: {limit})...")
    log.debug("Endpoint: GET /v1/markets")
    
    # Формируем параметры запроса
    params = {"limit": limit}
    
    if status:
        params["status"] = status
        log.debug(f"Фильтр по статусу: {status}")
        
    if category:
        params["category"] = category
        log.debug(f"Фильтр по категории: {category}")
    
    log.debug(f"Параметры: {params}")
    
    # Выполняем запрос
    response = client.get("/v1/markets", params=params)
    
    # Извлекаем данные
    # Структура: {"success": true, "data": [...]}
    markets = response.get("data", [])
    
    log.info(f"✅ Получено маркетов: {len(markets)}")
    
    return markets


def display_markets(markets: List[Dict[str, Any]], max_display: int = 10) -> None:
    """
    Красиво выводит список маркетов в лог.
    
    Args:
        markets: Список маркетов
        max_display: Максимум для отображения
    """
    log.info("=" * 70)
    log.info(f"{'📊 АКТИВНЫЕ МАРКЕТЫ':^70}")
    log.info("=" * 70)
    
    if not markets:
        log.info("📭 Маркеты не найдены")
        log.info("=" * 70)
        return
    
    for i, market in enumerate(markets[:max_display], 1):
        # Извлекаем поля
        market_id = market.get("id", "N/A")
        title = market.get("title", "Без названия")
        # Обрезаем длинные названия
        if len(title) > 50:
            title = title[:47] + "..."
        status = market.get("status", "unknown")
        volume = market.get("volume", "0")
        
        # Эмодзи статуса
        status_emoji = "🟢" if status == "ACTIVE" else "🔴"
        
        # Выводим
        log.info(f"{i:2}. {status_emoji} {title}")
        log.info(f"    ID: {market_id} | Объём: ${volume} | Статус: {status}")
        log.info("-" * 70)
    
    # Показываем сколько ещё осталось
    if len(markets) > max_display:
        remaining = len(markets) - max_display
        log.info(f"... и ещё {remaining} маркетов")
    
    log.info("=" * 70)


def get_market_by_id(client: APIClient, market_id: str) -> Dict[str, Any]:
    """
    Получает детальную информацию о маркете по ID.
    
    Endpoint: GET /v1/markets/{id}
    
    Args:
        client: API клиент
        market_id: ID маркета
        
    Returns:
        Словарь с полной информацией о маркете
    """
    log.info(f"🔍 Запрос маркета ID: {market_id}")
    log.debug(f"Endpoint: GET /v1/markets/{market_id}")
    
    response = client.get(f"/v1/markets/{market_id}")
    data = response.get("data", {})
    
    log.info(f"✅ Маркет получен: {data.get('title', 'N/A')}")
    
    return data


# ==========================================================
# ЗАПУСК КАК ОТДЕЛЬНЫЙ СКРИПТ
# ==========================================================
if __name__ == "__main__":
    log.info("🚀 Запуск модуля get_markets.py")
    
    client = APIClient()
    markets = get_markets(client, limit=10)
    display_markets(markets)
