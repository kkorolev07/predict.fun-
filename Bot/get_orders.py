"""
==========================================================
ПОЛУЧЕНИЕ ОРДЕРОВ ПОЛЬЗОВАТЕЛЯ PREDICT.FUN
==========================================================

Этот модуль отвечает за:
- Получение списка ордеров (GET /v1/orders)
- Получение ордера по хешу (GET /v1/orders/{hash})
- Форматированный вывод ордеров

Endpoint: GET /v1/orders
Требует: JWT токен (аутентификация)

Параметры запроса:
- limit: Максимальное количество
- marketId: Фильтр по маркету
- status: Фильтр по статусу (OPEN, FILLED, CANCELLED)

Структура ордера:
- hash: Уникальный хеш ордера
- marketId: ID маркета
- side: BUY или SELL
- outcome: YES или NO
- price: Цена (0.01 - 0.99)
- size: Размер ордера
- filledSize: Исполненный объём
- status: Статус ордера

Документация:
https://dev.predict.fun/get-orders
==========================================================
"""
import logging
from typing import List, Dict, Any, Optional

from api_client import APIClient
from logger import setup_logger

# Создаём логгер для этого модуля
log = setup_logger("Orders")


def get_orders(
    client: APIClient,
    market_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """
    Получает список ордеров пользователя.
    
    Endpoint: GET /v1/orders
    Требует: JWT токен
    
    Args:
        client: API клиент с JWT токеном
        market_id: Фильтр по ID маркета (опционально)
        status: Фильтр по статусу: OPEN, FILLED, CANCELLED
        limit: Максимальное количество (по умолчанию 100)
        
    Returns:
        Список словарей с данными ордеров
    """
    log.info("📋 Запрос активных ордеров...")
    log.debug("Endpoint: GET /v1/orders")
    log.debug("Требуется аутентификация: Да")
    
    # Формируем параметры
    params = {"limit": limit}
    
    if market_id:
        params["marketId"] = market_id
        log.debug(f"Фильтр по маркету: {market_id}")
        
    if status:
        params["status"] = status
        log.debug(f"Фильтр по статусу: {status}")
    
    log.debug(f"Параметры: {params}")
    
    # Выполняем запрос с аутентификацией
    response = client.get("/v1/orders", params=params, authenticated=True)
    
    # Извлекаем данные
    orders = response.get("data", [])
    
    log.info(f"✅ Найдено ордеров: {len(orders)}")
    
    # Логируем статистику только если debug включён
    if orders and log.isEnabledFor(logging.DEBUG):
        open_count = sum(1 for o in orders if o.get("status") == "OPEN")
        buy_count = sum(1 for o in orders if o.get("side") == "BUY")
        sell_count = sum(1 for o in orders if o.get("side") == "SELL")
        log.debug(f"Открытых: {open_count} | BUY: {buy_count} | SELL: {sell_count}")
    
    return orders


def get_order_by_hash(client: APIClient, order_hash: str) -> Dict[str, Any]:
    """
    Получает ордер по его хешу.
    
    Endpoint: GET /v1/orders/{hash}
    Требует: JWT токен
    
    Args:
        client: API клиент с JWT токеном
        order_hash: Хеш ордера
        
    Returns:
        Словарь с данными ордера
    """
    log.info(f"🔍 Запрос ордера: {order_hash[:16]}...")
    log.debug(f"Endpoint: GET /v1/orders/{order_hash}")
    
    response = client.get(f"/v1/orders/{order_hash}", authenticated=True)
    data = response.get("data", {})
    
    log.info(f"✅ Ордер получен")
    
    return data


def display_orders(orders: List[Dict[str, Any]]) -> None:
    """
    Красиво выводит список ордеров в лог.
    
    Показывает для каждого ордера:
    - Тип (BUY/SELL) и outcome (YES/NO)
    - ID маркета и хеш ордера
    - Цена, размер, исполненный объём
    - Статус
    
    Args:
        orders: Список ордеров
    """
    log.info("=" * 70)
    log.info(f"{'📝 МОИ ОРДЕРА':^70}")
    log.info("=" * 70)
    
    if not orders:
        log.info("📭 Активных ордеров не найдено")
        log.info("=" * 70)
        return
    
    for i, order in enumerate(orders, 1):
        # Извлекаем поля
        order_hash = order.get("hash", "N/A")[:16]
        market_id = str(order.get("marketId", "N/A"))[:15]
        side = order.get("side", "N/A")
        outcome = order.get("outcome", "N/A")
        price = float(order.get("price", 0))
        size = float(order.get("size", 0))
        filled = float(order.get("filledSize", 0))
        status = order.get("status", "N/A")
        
        # Эмодзи для визуализации
        side_emoji = "🟢 BUY " if side == "BUY" else "🔴 SELL"
        outcome_emoji = "✅ YES" if outcome == "YES" else "❌ NO "
        status_emoji = "⏳" if status == "OPEN" else "✅" if status == "FILLED" else "❌"
        
        # Процент исполнения
        fill_pct = (filled / size * 100) if size > 0 else 0
        
        log.info(f"{i}. {side_emoji} {outcome_emoji}")
        log.info(f"   📍 Маркет: {market_id} | Хеш: {order_hash}...")
        log.info(f"   💰 Цена: {price:.3f} | Размер: {size:.2f}")
        log.info(f"   📊 Исполнено: {filled:.2f} ({fill_pct:.1f}%)")
        log.info(f"   {status_emoji} Статус: {status}")
        log.info("-" * 70)
    
    log.info("=" * 70)


def get_orders_summary(orders: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Формирует сводку по ордерам.
    
    Args:
        orders: Список ордеров
        
    Returns:
        Словарь со статистикой:
        - total: Общее количество
        - buy: Количество BUY ордеров
        - sell: Количество SELL ордеров
        - volume: Общий объём в USDT
    """
    if not orders:
        return {"total": 0, "buy": 0, "sell": 0, "volume": 0}
    
    buy_count = sum(1 for o in orders if o.get("side") == "BUY")
    sell_count = sum(1 for o in orders if o.get("side") == "SELL")
    total_volume = sum(
        float(o.get("size", 0)) * float(o.get("price", 0)) 
        for o in orders
    )
    
    summary = {
        "total": len(orders),
        "buy": buy_count,
        "sell": sell_count,
        "volume": round(total_volume, 2),
    }
    
    log.debug(f"Сводка: {summary}")
    
    return summary


# ==========================================================
# ЗАПУСК КАК ОТДЕЛЬНЫЙ СКРИПТ
# ==========================================================
if __name__ == "__main__":
    from auth import authenticate
    
    log.info("🚀 Запуск модуля get_orders.py")
    
    client = APIClient()
    authenticate(client)
    
    orders = get_orders(client)
    display_orders(orders)
