"""
==========================================================
PREDICT.FUN BOT - PYTHON SDK
==========================================================

Бот для взаимодействия с Predict.fun API.

Модули:
    config       - Конфигурация (URL, ключи, таймауты)
    logger       - Цветное логирование
    api_client   - HTTP клиент для API
    auth         - Аутентификация (JWT)
    get_balance  - Получение баланса
    get_markets  - Получение маркетов
    get_orderbook- Получение стакана
    get_orders   - Получение ордеров
    get_positions- Получение позиций

Использование:
    from Bot.api_client import APIClient
    from Bot.auth import authenticate
    
    client = APIClient()
    authenticate(client)
    
Документация: https://dev.predict.fun/
==========================================================
"""

__version__ = "1.0.0"
__author__ = "Predict.fun Bot"

# Экспорты модулей
from .config import config, Config
from .logger import setup_logger
from .api_client import APIClient
from .auth import authenticate, get_auth_message
from .get_balance import get_balance, get_account_info
from .get_markets import get_markets, display_markets, get_market_by_id
from .get_orderbook import get_orderbook, display_orderbook, parse_orderbook
from .get_orders import get_orders, display_orders, get_order_by_hash
from .get_positions import get_positions, display_positions

__all__ = [
    # Config
    "config",
    "Config",
    # Logger
    "setup_logger",
    # API Client
    "APIClient",
    # Auth
    "authenticate",
    "get_auth_message",
    # Balance
    "get_balance",
    "get_account_info",
    # Markets
    "get_markets",
    "display_markets",
    "get_market_by_id",
    # Orderbook
    "get_orderbook",
    "display_orderbook",
    "parse_orderbook",
    # Orders
    "get_orders",
    "display_orders",
    "get_order_by_hash",
    # Positions
    "get_positions",
    "display_positions",
]
