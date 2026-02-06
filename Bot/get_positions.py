"""
==========================================================
ПОЛУЧЕНИЕ ПОЗИЦИЙ ПОЛЬЗОВАТЕЛЯ PREDICT.FUN
==========================================================

Этот модуль отвечает за:
- Получение списка позиций (GET /v1/positions)
- Парсинг данных позиций
- Форматированный вывод позиций

Endpoint: GET /v1/positions
Требует: JWT токен (аутентификация)

Структура позиции из API:
- id: Уникальный ID позиции
- valueUsd: Стоимость в USD
- amount: Количество токенов (в wei, делим на 10^18)
- outcome: {name: "Yes"/"No", ...}
- market: {title, question, status, ...}

Документация:
https://dev.predict.fun/get-positions
==========================================================
"""
from typing import List, Dict, Any, Optional

from api_client import APIClient
from logger import setup_logger

log = setup_logger("Positions")


def get_positions(
    client: APIClient,
    market_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Получает список позиций пользователя.
    
    Endpoint: GET /v1/positions
    Требует: JWT токен
    """
    log.info("📋 Запрос позиций...")
    
    params = {}
    if market_id:
        params["marketId"] = market_id
    
    response = client.get("/v1/positions", params=params, authenticated=True)
    positions = response.get("data", [])
    
    log.info(f"✅ Найдено позиций: {len(positions)}")
    
    return positions


def display_positions(positions: List[Dict[str, Any]]) -> None:
    """
    Красиво выводит список позиций в лог.
    """
    log.info("=" * 70)
    log.info(f"{'💼 МОИ ПОЗИЦИИ':^70}")
    log.info("=" * 70)
    
    if not positions:
        log.info("📭 Позиций не найдено")
        log.info("=" * 70)
        return
    
    total_value = 0
    
    for i, pos in enumerate(positions, 1):
        # Извлекаем данные из правильной структуры API
        market = pos.get("market", {})
        outcome = pos.get("outcome", {})
        
        # Название маркета
        market_title = market.get("question", market.get("title", "N/A"))
        if len(market_title) > 45:
            market_title = market_title[:42] + "..."
        
        # Outcome (Yes/No)
        outcome_name = outcome.get("name", "N/A")
        
        # Стоимость в USD
        value_usd = float(pos.get("valueUsd", 0))
        total_value += value_usd
        
        # Количество токенов (amount в wei, делим на 10^18)
        amount_wei = int(pos.get("amount", 0))
        amount = amount_wei / (10 ** 18)
        
        # Статус маркета
        status = market.get("status", "N/A")
        
        # Эмодзи
        outcome_emoji = "🟢 YES" if outcome_name.upper() == "YES" else "🔴 NO "
        
        log.info(f"{i:2}. {outcome_emoji} | {market_title}")
        log.info(f"    📊 Shares: {amount:,.0f}")
        log.info(f"    💰 Value: ${value_usd:,.2f}")
        log.info(f"    📍 Status: {status}")
        log.info("-" * 70)
    
    # Итого
    log.info(f"{'📊 ИТОГО':^70}")
    log.info(f"    Позиций: {len(positions)}")
    log.info(f"    💎 Общая стоимость: ${total_value:,.2f}")
    log.info("=" * 70)


# ==========================================================
# ЗАПУСК КАК ОТДЕЛЬНЫЙ СКРИПТ
# ==========================================================
if __name__ == "__main__":
    from auth import authenticate
    
    log.info("🚀 Запуск модуля get_positions.py")
    
    client = APIClient()
    authenticate(client)
    
    positions = get_positions(client)
    display_positions(positions)
