"""
==========================================================
ПОЛУЧЕНИЕ СТАКАНА (ORDERBOOK) PREDICT.FUN
==========================================================

Этот модуль отвечает за:
- Получение orderbook для маркета (GET /v1/markets/{id}/orderbook)
- Парсинг bid/ask данных
- Расчёт спреда
- Форматированный вывод стакана

Endpoint: GET /v1/markets/{id}/orderbook

Структура ответа:
{
    "marketId": 875,
    "updateTimestampMs": 1234567890,
    "bids": [[price, size], ...],  # Покупка YES (лучшая цена первая)
    "asks": [[price, size], ...]   # Продажа YES (лучшая цена первая)
}

ВАЖНО: Стакан содержит цены ТОЛЬКО для YES outcome!
Для NO: NO_price = 1 - YES_price

Документация:
https://dev.predict.fun/understanding-the-orderbook
==========================================================
"""
from typing import Dict, Any, List, Union, Optional

from api_client import APIClient
from logger import setup_logger

log = setup_logger("Orderbook")


def get_orderbook(client: APIClient, market_id: Union[str, int]) -> Dict[str, Any]:
    """
    Получает orderbook для указанного маркета.
    
    Endpoint: GET /v1/markets/{id}/orderbook
    
    Args:
        client: API клиент
        market_id: ID маркета
        
    Returns:
        Словарь с данными стакана:
        - marketId: ID маркета
        - bids: [[price, size], ...] - заявки на покупку YES
        - asks: [[price, size], ...] - заявки на продажу YES
        - updateTimestampMs: Время обновления
    """
    log.info(f"📖 Запрос стакана для маркета: {market_id}")
    
    response = client.get(f"/v1/markets/{market_id}/orderbook")
    data = response.get("data", {})
    
    bids = data.get("bids", [])
    asks = data.get("asks", [])
    
    log.info(f"✅ Получено: Bids: {len(bids)} | Asks: {len(asks)}")
    
    return data


def calculate_spread(bids: List, asks: List) -> Optional[float]:
    """
    Вычисляет спред между лучшим bid и ask.
    
    Spread = Best Ask - Best Bid
    
    Args:
        bids: Список [[price, size], ...]
        asks: Список [[price, size], ...]
        
    Returns:
        Спред или None если стакан пустой
    """
    if not bids or not asks:
        return None
    
    best_bid = bids[0][0]
    best_ask = asks[0][0]
    spread = best_ask - best_bid
    
    return round(spread, 4)


def display_orderbook(
    market_title: str,
    market_id: Any,
    orderbook: Dict[str, Any],
    depth: int = 5
) -> None:
    """
    Красиво выводит стакан в лог.
    
    Args:
        market_title: Название маркета
        market_id: ID маркета
        orderbook: Данные стакана от API
        depth: Глубина отображения (количество уровней)
    """
    bids = orderbook.get("bids", [])
    asks = orderbook.get("asks", [])
    
    # Обрезаем название
    if len(market_title) > 50:
        market_title = market_title[:47] + "..."
    
    log.info("=" * 70)
    log.info(f"📊 {market_title}")
    log.info(f"   ID: {market_id}")
    log.info("-" * 70)
    
    # Лучший bid/ask и спред
    best_bid = bids[0] if bids else [0, 0]
    best_ask = asks[0] if asks else [0, 0]
    spread = calculate_spread(bids, asks)
    
    log.info(f"   🟢 Best Bid: {best_bid[0]:.2f} ({best_bid[1]:,.0f} shares)")
    log.info(f"   🔴 Best Ask: {best_ask[0]:.2f} ({best_ask[1]:,.0f} shares)")
    
    if spread is not None:
        log.info(f"   📊 Spread: {spread:.2f} ({spread*100:.1f}%)")
    
    # Глубина стакана
    log.info("")
    log.info(f"   {'BIDS (Покупка YES)':<35}{'ASKS (Продажа YES)':>35}")
    log.info(f"   {'Price x Size':<35}{'Price x Size':>35}")
    
    max_depth = min(depth, max(len(bids), len(asks)))
    for i in range(max_depth):
        bid_str = ""
        ask_str = ""
        
        if i < len(bids):
            bid_str = f"{bids[i][0]:.2f} x {bids[i][1]:>10,.0f}"
        if i < len(asks):
            ask_str = f"{asks[i][0]:.2f} x {asks[i][1]:>10,.0f}"
        
        log.info(f"   {bid_str:<35}{ask_str:>35}")
    
    log.info("=" * 70)


def get_orderbooks_for_positions(client: APIClient, positions: List[Dict]) -> Dict[int, Dict]:
    """
    Получает orderbook для всех маркетов из позиций.
    
    Args:
        client: API клиент
        positions: Список позиций
        
    Returns:
        Словарь {market_id: orderbook_data}
    """
    # Собираем уникальные маркеты
    seen = set()
    markets = []
    
    for pos in positions:
        market = pos.get("market", {})
        market_id = market.get("id")
        if market_id and market_id not in seen:
            seen.add(market_id)
            markets.append(market)
    
    log.info(f"📋 Загрузка стаканов для {len(markets)} маркетов...")
    
    orderbooks = {}
    for market in markets:
        market_id = market.get("id")
        try:
            orderbook = get_orderbook(client, market_id)
            orderbooks[market_id] = {
                "market": market,
                "orderbook": orderbook
            }
        except Exception as e:
            log.warning(f"⚠️  Маркет {market_id}: {e}")
    
    log.info(f"✅ Загружено стаканов: {len(orderbooks)}")
    
    return orderbooks


def display_all_orderbooks(orderbooks: Dict[int, Dict]) -> None:
    """
    Выводит все стаканы.
    
    Args:
        orderbooks: Словарь {market_id: {market, orderbook}}
    """
    log.info("=" * 70)
    log.info(f"{'📊 ORDERBOOK ДЛЯ ВАШИХ ПОЗИЦИЙ':^70}")
    log.info("=" * 70)
    
    for market_id, data in orderbooks.items():
        market = data.get("market", {})
        orderbook = data.get("orderbook", {})
        title = market.get("question", market.get("title", "N/A"))
        
        display_orderbook(title, market_id, orderbook)


# ==========================================================
# ЗАПУСК КАК ОТДЕЛЬНЫЙ СКРИПТ
# ==========================================================
if __name__ == "__main__":
    from auth import authenticate
    from get_positions import get_positions
    
    log.info("🚀 Запуск модуля get_orderbook.py")
    
    client = APIClient()
    authenticate(client)
    
    # Получаем позиции
    positions = get_positions(client)
    
    # Получаем orderbook для каждого маркета из позиций
    orderbooks = get_orderbooks_for_positions(client, positions)
    
    # Выводим все стаканы
    display_all_orderbooks(orderbooks)
