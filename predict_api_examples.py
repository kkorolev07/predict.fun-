"""
Predict.fun API - Примеры работы с API
======================================

Этот файл содержит примеры работы с Predict.fun REST API.
Документация: https://dev.predict.fun/
Swagger: https://api.predict.fun/docs
"""

import requests
import json
from eth_account import Account
from eth_account.messages import encode_defunct
from typing import Optional, Dict, Any, List

# ============================================
# КОНФИГУРАЦИЯ
# ============================================

# Базовые URL
MAINNET_URL = "https://api.predict.fun"
TESTNET_URL = "https://api-testnet.predict.fun"

# Выберите сеть
BASE_URL = TESTNET_URL  # Для тестирования используйте testnet

# API ключ (требуется только для mainnet)
API_KEY = "your_api_key_here"  # Получите в Discord: https://discord.gg/predictdotfun


class PredictAPI:
    """Класс для работы с Predict.fun REST API"""
    
    def __init__(
        self,
        base_url: str = TESTNET_URL,
        api_key: Optional[str] = None,
        private_key: Optional[str] = None
    ):
        """
        Инициализация клиента API
        
        Args:
            base_url: Базовый URL API (mainnet или testnet)
            api_key: API ключ (требуется для mainnet)
            private_key: Приватный ключ для подписи (для аутентификации)
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.private_key = private_key
        self.jwt_token: Optional[str] = None
        
        if private_key:
            self.account = Account.from_key(private_key)
            self.address = self.account.address
        else:
            self.account = None
            self.address = None
    
    def _get_headers(self, authenticated: bool = False) -> Dict[str, str]:
        """Получить заголовки для запроса"""
        headers = {
            "Content-Type": "application/json"
        }
        
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        
        if authenticated and self.jwt_token:
            headers["Authorization"] = f"Bearer {self.jwt_token}"
        
        return headers
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        authenticated: bool = False
    ) -> Dict[str, Any]:
        """Выполнить HTTP запрос"""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers(authenticated)
        
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            json=data
        )
        
        if response.status_code >= 400:
            raise Exception(f"API Error: {response.status_code} - {response.text}")
        
        return response.json()
    
    # ============================================
    # АУТЕНТИФИКАЦИЯ
    # ============================================
    
    def get_auth_message(self) -> Dict[str, Any]:
        """
        Получить сообщение для подписи
        
        GET /v1/auth/message
        
        Returns:
            dict: Сообщение для подписи и timestamp
        """
        return self._request("GET", "/v1/auth/message")
    
    def authenticate(self) -> str:
        """
        Аутентифицироваться и получить JWT токен
        
        Returns:
            str: JWT токен
        """
        if not self.account:
            raise ValueError("Private key is required for authentication")
        
        # Шаг 1: Получить сообщение для подписи
        auth_message = self.get_auth_message()
        message = auth_message.get("message", "")
        
        # Шаг 2: Подписать сообщение
        message_hash = encode_defunct(text=message)
        signed_message = self.account.sign_message(message_hash)
        signature = signed_message.signature.hex()
        if not signature.startswith("0x"):
            signature = "0x" + signature
        
        # Шаг 3: Отправить подпись и получить JWT
        response = self._request(
            "POST",
            "/v1/auth",
            data={
                "signature": signature,
                "address": self.address
            }
        )
        
        self.jwt_token = response.get("token")
        return self.jwt_token
    
    # ============================================
    # РЫНКИ (MARKETS)
    # ============================================
    
    def get_markets(
        self,
        category: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Получить список рынков
        
        GET /v1/markets
        
        Args:
            category: Фильтр по категории
            status: Фильтр по статусу
            limit: Максимальное количество результатов
            offset: Смещение для пагинации
            
        Returns:
            list: Список рынков
        """
        params = {
            "limit": limit,
            "offset": offset
        }
        if category:
            params["category"] = category
        if status:
            params["status"] = status
        
        return self._request("GET", "/v1/markets", params=params)
    
    def get_market(self, market_id: str) -> Dict[str, Any]:
        """
        Получить рынок по ID
        
        GET /v1/markets/{id}
        
        Args:
            market_id: ID рынка
            
        Returns:
            dict: Информация о рынке
        """
        return self._request("GET", f"/v1/markets/{market_id}")
    
    def get_market_stats(self, market_id: str) -> Dict[str, Any]:
        """
        Получить статистику рынка
        
        GET /v1/markets/{id}/stats
        
        Args:
            market_id: ID рынка
            
        Returns:
            dict: Статистика рынка
        """
        return self._request("GET", f"/v1/markets/{market_id}/stats")
    
    def get_market_last_sale(self, market_id: str) -> Dict[str, Any]:
        """
        Получить информацию о последней сделке
        
        GET /v1/markets/{id}/last-sale
        
        Args:
            market_id: ID рынка
            
        Returns:
            dict: Информация о последней сделке
        """
        return self._request("GET", f"/v1/markets/{market_id}/last-sale")
    
    def get_market_orderbook(self, market_id: str) -> Dict[str, Any]:
        """
        Получить orderbook для рынка
        
        GET /v1/markets/{id}/orderbook
        
        Args:
            market_id: ID рынка
            
        Returns:
            dict: Orderbook с bids и asks
        """
        return self._request("GET", f"/v1/markets/{market_id}/orderbook")
    
    # ============================================
    # ОРДЕРА (ORDERS)
    # ============================================
    
    def get_order(self, order_hash: str) -> Dict[str, Any]:
        """
        Получить ордер по хешу
        
        GET /v1/orders/{hash}
        
        Args:
            order_hash: Хеш ордера
            
        Returns:
            dict: Информация об ордере
        """
        return self._request("GET", f"/v1/orders/{order_hash}")
    
    def get_orders(
        self,
        market_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Получить список ордеров
        
        GET /v1/orders
        
        Args:
            market_id: Фильтр по ID рынка
            status: Фильтр по статусу
            limit: Максимальное количество результатов
            offset: Смещение для пагинации
            
        Returns:
            list: Список ордеров
        """
        params = {
            "limit": limit,
            "offset": offset
        }
        if market_id:
            params["marketId"] = market_id
        if status:
            params["status"] = status
        
        return self._request("GET", "/v1/orders", params=params, authenticated=True)
    
    def create_order(
        self,
        market_id: str,
        side: str,
        outcome: str,
        price: str,
        size: str,
        expiration: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Создать новый ордер
        
        POST /v1/orders
        
        Args:
            market_id: ID рынка
            side: "BUY" или "SELL"
            outcome: "YES" или "NO"
            price: Цена (от 0.01 до 0.99)
            size: Размер ордера
            expiration: Время истечения (Unix timestamp)
            
        Returns:
            dict: Созданный ордер
        """
        if not self.jwt_token:
            self.authenticate()
        
        # Примечание: Реальная подпись ордера требует использования SDK
        # Здесь показан упрощенный пример структуры
        data = {
            "marketId": market_id,
            "side": side,
            "outcome": outcome,
            "price": price,
            "size": size
        }
        
        if expiration:
            data["expiration"] = expiration
        
        return self._request("POST", "/v1/orders", data=data, authenticated=True)
    
    def cancel_orders(self, order_hashes: List[str]) -> Dict[str, Any]:
        """
        Отменить ордера
        
        POST /v1/orders/remove
        
        Args:
            order_hashes: Список хешей ордеров для отмены
            
        Returns:
            dict: Результат отмены
        """
        if not self.jwt_token:
            self.authenticate()
        
        return self._request(
            "POST",
            "/v1/orders/remove",
            data={"orderHashes": order_hashes},
            authenticated=True
        )
    
    def get_order_matches(
        self,
        market_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Получить события сопоставления ордеров
        
        GET /v1/orders/matches
        
        Args:
            market_id: Фильтр по ID рынка
            limit: Максимальное количество результатов
            
        Returns:
            list: Список match событий
        """
        params = {"limit": limit}
        if market_id:
            params["marketId"] = market_id
        
        return self._request("GET", "/v1/orders/matches", params=params)
    
    # ============================================
    # АККАУНТ (ACCOUNT)
    # ============================================
    
    def get_account(self) -> Dict[str, Any]:
        """
        Получить информацию об аккаунте
        
        GET /v1/account
        
        Returns:
            dict: Информация об аккаунте
        """
        if not self.jwt_token:
            self.authenticate()
        
        return self._request("GET", "/v1/account", authenticated=True)
    
    def set_referral(self, referral_code: str) -> Dict[str, Any]:
        """
        Установить реферальный код
        
        POST /v1/account/referral
        
        Args:
            referral_code: Реферальный код
            
        Returns:
            dict: Результат
        """
        if not self.jwt_token:
            self.authenticate()
        
        return self._request(
            "POST",
            "/v1/account/referral",
            data={"referralCode": referral_code},
            authenticated=True
        )
    
    # ============================================
    # ПОЗИЦИИ (POSITIONS)
    # ============================================
    
    def get_positions(
        self,
        market_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Получить позиции пользователя
        
        GET /v1/positions
        
        Args:
            market_id: Фильтр по ID рынка
            
        Returns:
            list: Список позиций
        """
        if not self.jwt_token:
            self.authenticate()
        
        params = {}
        if market_id:
            params["marketId"] = market_id
        
        return self._request("GET", "/v1/positions", params=params, authenticated=True)
    
    # ============================================
    # КАТЕГОРИИ (CATEGORIES)
    # ============================================
    
    def get_categories(self) -> List[Dict[str, Any]]:
        """
        Получить список категорий
        
        GET /v1/categories
        
        Returns:
            list: Список категорий
        """
        return self._request("GET", "/v1/categories")
    
    def get_category(self, slug: str) -> Dict[str, Any]:
        """
        Получить категорию по slug
        
        GET /v1/categories/{slug}
        
        Args:
            slug: Slug категории
            
        Returns:
            dict: Информация о категории
        """
        return self._request("GET", f"/v1/categories/{slug}")


# ============================================
# ПРИМЕРЫ ИСПОЛЬЗОВАНИЯ
# ============================================

def example_basic_usage():
    """Пример базового использования API"""
    
    # Инициализация клиента (без аутентификации)
    api = PredictAPI(base_url=TESTNET_URL)
    
    # Получить список рынков
    print("=== Получение рынков ===")
    try:
        markets = api.get_markets(limit=5)
        print(f"Найдено рынков: {len(markets)}")
        for market in markets[:3]:
            print(f"  - {market.get('title', 'N/A')}: {market.get('id', 'N/A')}")
    except Exception as e:
        print(f"Ошибка: {e}")
    
    # Получить категории
    print("\n=== Получение категорий ===")
    try:
        categories = api.get_categories()
        print(f"Найдено категорий: {len(categories)}")
        for cat in categories[:5]:
            print(f"  - {cat.get('name', 'N/A')}: {cat.get('slug', 'N/A')}")
    except Exception as e:
        print(f"Ошибка: {e}")


def example_authenticated_usage():
    """Пример использования с аутентификацией"""
    
    # ВНИМАНИЕ: Замените на ваш приватный ключ
    private_key = "0x..."  # Ваш приватный ключ
    
    if private_key == "0x...":
        print("Пожалуйста, укажите ваш приватный ключ для аутентификации")
        return
    
    # Инициализация клиента с приватным ключом
    api = PredictAPI(
        base_url=TESTNET_URL,
        private_key=private_key
    )
    
    print(f"Адрес кошелька: {api.address}")
    
    # Аутентификация
    print("\n=== Аутентификация ===")
    try:
        jwt = api.authenticate()
        print(f"JWT токен получен: {jwt[:50]}...")
    except Exception as e:
        print(f"Ошибка аутентификации: {e}")
        return
    
    # Получить информацию об аккаунте
    print("\n=== Информация об аккаунте ===")
    try:
        account = api.get_account()
        print(f"Аккаунт: {json.dumps(account, indent=2)}")
    except Exception as e:
        print(f"Ошибка: {e}")
    
    # Получить позиции
    print("\n=== Позиции ===")
    try:
        positions = api.get_positions()
        print(f"Позиций: {len(positions)}")
        for pos in positions[:5]:
            print(f"  - Market: {pos.get('marketId')}, Outcome: {pos.get('outcome')}, Size: {pos.get('size')}")
    except Exception as e:
        print(f"Ошибка: {e}")


def example_orderbook():
    """Пример работы с orderbook"""
    
    api = PredictAPI(base_url=TESTNET_URL)
    
    # Получить рынки
    print("=== Получение рынка и orderbook ===")
    try:
        markets = api.get_markets(limit=1)
        if markets:
            market_id = markets[0].get('id')
            print(f"Рынок: {markets[0].get('title')}")
            print(f"ID: {market_id}")
            
            # Получить orderbook
            orderbook = api.get_market_orderbook(market_id)
            print(f"\nOrderbook:")
            print(f"  Bids: {len(orderbook.get('bids', []))}")
            print(f"  Asks: {len(orderbook.get('asks', []))}")
            
            # Показать лучшие цены
            bids = orderbook.get('bids', [])
            asks = orderbook.get('asks', [])
            
            if bids:
                best_bid = bids[0]
                print(f"\n  Лучший bid: {best_bid.get('price')} ({best_bid.get('size')} shares)")
            
            if asks:
                best_ask = asks[0]
                print(f"  Лучший ask: {best_ask.get('price')} ({best_ask.get('size')} shares)")
    except Exception as e:
        print(f"Ошибка: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("Predict.fun API - Примеры")
    print("=" * 60)
    
    # Запустить примеры
    example_basic_usage()
    print("\n" + "=" * 60)
    example_orderbook()
    
    # Раскомментируйте для теста с аутентификацией
    # print("\n" + "=" * 60)
    # example_authenticated_usage()




