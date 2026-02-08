"""
==========================================================
HTTP КЛИЕНТ ДЛЯ PREDICT.FUN API
==========================================================

Этот модуль отвечает за:
- Отправку HTTP запросов к API
- Управление заголовками (API key, JWT)
- Обработку ответов и ошибок
- Rate limiting и retry логику
- Логирование всех запросов

Документация API:
- Swagger UI: https://api.predict.fun/docs
- Dev docs: https://dev.predict.fun/

Endpoints:
- GET /v1/auth/message - получить сообщение для подписи
- POST /v1/auth - получить JWT токен
- GET /v1/markets - список маркетов
- GET /v1/orders - список ордеров (требует JWT)
- GET /v1/positions - позиции (требует JWT)
- GET /v1/account - информация об аккаунте (требует JWT)
==========================================================
"""
import time
import requests
from typing import Optional, Dict, Any

from config import config
from logger import setup_logger

# Создаём логгер для этого модуля
log = setup_logger("API.Client")

# Rate limiting настройки
MIN_REQUEST_INTERVAL = 0.1  # Минимум 100ms между запросами
MAX_RETRIES = 3  # Максимум попыток при 429 или сетевых ошибках
RETRY_DELAY = 5  # Секунд ожидания при 429

# Исключения при которых делаем retry (сеть, таймаут, разрыв соединения)
RETRYABLE_EXCEPTIONS = (
    requests.exceptions.Timeout,
    requests.exceptions.ConnectionError,
    requests.exceptions.ChunkedEncodingError,
    ConnectionResetError,
    BrokenPipeError,
)


class APIClient:
    """
    HTTP клиент для работы с Predict.fun REST API.
    
    Поддерживает:
    - GET и POST запросы
    - Автоматическое добавление API ключа
    - JWT токен для аутентифицированных запросов
    - Таймауты и обработку ошибок
    
    Атрибуты:
        base_url: Базовый URL API (mainnet или testnet)
        api_key: API ключ для mainnet
        jwt_token: JWT токен для аутентифицированных запросов
        session: requests.Session для переиспользования соединений
    """
    
    def __init__(self, jwt_token: Optional[str] = None):
        """
        Инициализация API клиента.
        
        Args:
            jwt_token: Опциональный JWT токен (можно установить позже)
        """
        # Берём настройки из конфигурации
        self.base_url = config.BASE_URL
        self.api_key = config.API_KEY
        self.jwt_token = jwt_token
        
        # Создаём сессию для переиспользования TCP соединений
        # Это ускоряет последующие запросы
        self.session = requests.Session()
        
        # Rate limiting: время последнего запроса
        self._last_request_time = 0.0
        
        log.info(f"API клиент инициализирован: {self.base_url}")
        log.debug(f"API ключ: {'установлен' if self.api_key else 'не установлен'}")
    
    def _rate_limit(self):
        """Обеспечивает минимальный интервал между запросами."""
        elapsed = time.time() - self._last_request_time
        if elapsed < MIN_REQUEST_INTERVAL:
            sleep_time = MIN_REQUEST_INTERVAL - elapsed
            time.sleep(sleep_time)
        self._last_request_time = time.time()
    
    def _get_headers(self, authenticated: bool = False) -> Dict[str, str]:
        """
        Формирует заголовки для HTTP запроса.
        
        Заголовки:
        - Content-Type: application/json (всегда)
        - x-api-key: API ключ (если установлен, требуется для mainnet)
        - Authorization: Bearer JWT (если authenticated=True)
        
        Args:
            authenticated: Нужна ли аутентификация (JWT токен)
            
        Returns:
            Словарь заголовков
        """
        headers = {
            "Content-Type": "application/json"
        }
        
        # Добавляем API ключ если есть (требуется для mainnet)
        if self.api_key:
            headers["x-api-key"] = self.api_key
            log.debug("Добавлен заголовок x-api-key")
        
        # Добавляем JWT токен для аутентифицированных запросов
        if authenticated and self.jwt_token:
            headers["Authorization"] = f"Bearer {self.jwt_token}"
            log.debug("Добавлен заголовок Authorization (JWT)")
        elif authenticated and not self.jwt_token:
            log.warning("⚠️  Запрошена аутентификация, но JWT токен не установлен!")
        
        return headers
    
    def get(
        self,
        endpoint: str,
        params: Optional[Dict] = None,
        authenticated: bool = False,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Выполняет GET запрос к API с rate limiting и retry.
        
        Args:
            endpoint: Путь эндпоинта (например, "/v1/markets")
            params: Query параметры (например, {"limit": 10})
            authenticated: Требуется ли JWT токен
            timeout: Таймаут в секундах (если None — из config.REQUEST_TIMEOUT)
            
        Returns:
            JSON ответ в виде словаря
            
        Raises:
            requests.HTTPError: При ошибке HTTP (4xx, 5xx) после всех попыток
        """
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers(authenticated)
        request_timeout = timeout if timeout is not None else config.REQUEST_TIMEOUT
        
        # Логируем запрос
        log.debug(f"GET {endpoint}")
        if params:
            log.debug(f"Параметры: {params}")
        
        last_exception = None
        response = None
        for attempt in range(MAX_RETRIES):
            try:
                # Rate limiting
                self._rate_limit()
                
                # Выполняем запрос
                response = self.session.get(
                    url,
                    headers=headers,
                    params=params,
                    timeout=request_timeout
                )
                
                # Логируем статус ответа
                log.debug(f"Ответ: {response.status_code}")
                
                # Обработка rate limiting (429)
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", RETRY_DELAY))
                    log.warning(f"⚠️  Rate limit! Ожидание {retry_after} сек...")
                    time.sleep(retry_after)
                    continue
                
                # Проверяем на ошибки HTTP
                response.raise_for_status()
                
                try:
                    return response.json()
                except ValueError:
                    log.warning("⚠️  Пустой или невалидный JSON ответ")
                    return {}
                    
            except RETRYABLE_EXCEPTIONS as e:
                last_exception = e
                log.warning(f"⚠️  Сетевая ошибка (попытка {attempt + 1}/{MAX_RETRIES}): {e}")
                if attempt < MAX_RETRIES - 1:
                    delay = RETRY_DELAY
                    log.info(f"🔄 Повтор через {delay} сек...")
                    time.sleep(delay)
                else:
                    raise
        
        # Все попытки исчерпаны (например, 429 все 3 раза)
        if response is not None:
            response.raise_for_status()
        if last_exception:
            raise last_exception
        return {}
    
    def post(
        self,
        endpoint: str,
        data: Optional[Dict] = None,
        authenticated: bool = False
    ) -> Dict[str, Any]:
        """
        Выполняет POST запрос к API с rate limiting и retry.
        
        Args:
            endpoint: Путь эндпоинта (например, "/v1/auth")
            data: Тело запроса (будет сериализовано в JSON)
            authenticated: Требуется ли JWT токен
            
        Returns:
            JSON ответ в виде словаря
            
        Raises:
            requests.HTTPError: При ошибке HTTP (4xx, 5xx) после всех попыток
        """
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers(authenticated)
        
        # Логируем запрос
        log.debug(f"POST {endpoint}")
        if data:
            # Не логируем полные данные (могут быть секреты)
            log.debug(f"Ключи данных: {list(data.keys())}")
        
        last_exception = None
        response = None
        for attempt in range(MAX_RETRIES):
            try:
                # Rate limiting
                self._rate_limit()
                
                # Выполняем запрос
                response = self.session.post(
                    url,
                    headers=headers,
                    json=data,
                    timeout=config.REQUEST_TIMEOUT
                )
                
                # Логируем статус ответа
                log.debug(f"Ответ: {response.status_code}")
                
                # Обработка rate limiting (429)
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", RETRY_DELAY))
                    log.warning(f"⚠️  Rate limit! Ожидание {retry_after} сек...")
                    time.sleep(retry_after)
                    continue
                
                # Проверяем на ошибки HTTP
                response.raise_for_status()
                
                try:
                    return response.json()
                except ValueError:
                    log.warning("⚠️  Пустой или невалидный JSON ответ")
                    return {}
                    
            except RETRYABLE_EXCEPTIONS as e:
                last_exception = e
                log.warning(f"⚠️  Сетевая ошибка (попытка {attempt + 1}/{MAX_RETRIES}): {e}")
                if attempt < MAX_RETRIES - 1:
                    delay = RETRY_DELAY
                    log.info(f"🔄 Повтор через {delay} сек...")
                    time.sleep(delay)
                else:
                    raise
        
        # Все попытки исчерпаны
        if response is not None:
            response.raise_for_status()
        if last_exception:
            raise last_exception
        return {}
    
    def set_jwt(self, token: str) -> None:
        """
        Устанавливает JWT токен для аутентификации.
        
        JWT токен получается через:
        1. GET /v1/auth/message - получить сообщение
        2. Подписать сообщение кошельком
        3. POST /v1/auth - отправить подпись, получить JWT
        
        Args:
            token: JWT токен строкой
        """
        self.jwt_token = token
        log.info("✅ JWT токен установлен")
        log.debug(f"JWT (первые 50 символов): {token[:50]}...")
