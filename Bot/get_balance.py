"""
==========================================================
ПОЛУЧЕНИЕ БАЛАНСА АККАУНТА PREDICT.FUN
==========================================================

Этот модуль отвечает за:
- Получение информации об аккаунте (GET /v1/account)
- Извлечение данных о балансе
- Форматированный вывод баланса

Endpoint: GET /v1/account
Требует: JWT токен (аутентификация)

Возвращаемые данные:
- address: Адрес кошелька
- balance: Общий баланс USDT
- availableBalance: Доступный баланс (не в ордерах)
- lockedBalance: Заблокированный баланс (в ордерах)

Документация:
https://dev.predict.fun/get-connected-account
==========================================================
"""
from typing import Dict, Any, Optional

from api_client import APIClient
from logger import setup_logger

# Создаём логгер для этого модуля
log = setup_logger("Balance")


def get_account_info(client: APIClient) -> Dict[str, Any]:
    """
    Получает полную информацию об аккаунте.
    
    Endpoint: GET /v1/account
    Требует: JWT токен
    
    Args:
        client: API клиент с установленным JWT токеном
        
    Returns:
        Словарь с данными аккаунта:
        - address: Адрес кошелька
        - balance: Общий баланс
        - availableBalance: Доступный баланс
        - lockedBalance: Заблокированный в ордерах
        - И другие поля...
        
    Raises:
        requests.HTTPError: При ошибке запроса
    """
    log.info("📊 Запрос информации об аккаунте...")
    log.debug("Endpoint: GET /v1/account")
    log.debug("Требуется аутентификация: Да")
    
    # Выполняем запрос (authenticated=True добавляет JWT)
    response = client.get("/v1/account", authenticated=True)
    
    # Извлекаем данные из ответа
    # Структура: {"success": true, "data": {...}}
    data = response.get("data", {})
    
    log.info("✅ Данные аккаунта получены")
    log.debug(f"Полученные поля: {list(data.keys())}")
    
    return data


def get_balance(client: APIClient) -> Optional[Dict[str, Any]]:
    """
    Получает и отображает баланс аккаунта.
    
    Вызывает get_account_info и извлекает данные о балансе.
    Выводит красиво отформатированную информацию в лог.
    
    Args:
        client: API клиент с установленным JWT токеном
        
    Returns:
        Словарь с балансом или None при ошибке:
        - address: Адрес кошелька
        - balance: Общий баланс
        - available: Доступный баланс
        - locked: Заблокированный баланс
    """
    log.info("💰 Получение баланса...")
    
    try:
        # Получаем данные аккаунта
        account = get_account_info(client)
        
        # Извлекаем нужные поля
        balance_info = {
            "address": account.get("address", "N/A"),
            "balance": account.get("balance", "0"),
            "available": account.get("availableBalance", "0"),
            "locked": account.get("lockedBalance", "0"),
        }
        
        # Красивый вывод
        log.info("=" * 50)
        log.info(f"{'💰 БАЛАНС АККАУНТА':^50}")
        log.info("=" * 50)
        log.info(f"💳 Адрес:      {balance_info['address']}")
        log.info(f"💵 Баланс:     {balance_info['balance']} USDT")
        log.info(f"✅ Доступно:   {balance_info['available']} USDT")
        log.info(f"🔒 В ордерах:  {balance_info['locked']} USDT")
        log.info("=" * 50)
        
        return balance_info
        
    except Exception as e:
        log.error(f"❌ Ошибка получения баланса: {e}")
        log.debug(f"Тип ошибки: {type(e).__name__}")
        return None


# ==========================================================
# ЗАПУСК КАК ОТДЕЛЬНЫЙ СКРИПТ
# ==========================================================
if __name__ == "__main__":
    """
    Запуск модуля напрямую для тестирования:
    python get_balance.py
    """
    from auth import authenticate
    
    log.info("🚀 Запуск модуля get_balance.py")
    
    # Создаём клиент
    client = APIClient()
    
    # Аутентифицируемся
    authenticate(client)
    
    # Получаем баланс
    get_balance(client)
