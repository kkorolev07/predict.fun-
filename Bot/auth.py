"""
==========================================================
АУТЕНТИФИКАЦИЯ В PREDICT.FUN API
==========================================================

Этот модуль отвечает за:
- Получение сообщения для подписи (GET /v1/auth/message)
- Подпись сообщения (EIP-191 для EOA, SDK для Predict Account)
- Получение JWT токена (POST /v1/auth)

Два типа аутентификации:
1. EOA (обычный кошелёк): eth_account.sign_message
2. Predict Account (Smart Wallet): builder.sign_predict_account_message

Документация:
https://dev.predict.fun/py-how-to-authenticate-your-api-requests
==========================================================
"""
from eth_account import Account
from eth_account.messages import encode_defunct
from predict_sdk import OrderBuilder, OrderBuilderOptions

from api_client import APIClient
from config import config
from logger import setup_logger

# Создаём логгер для этого модуля
log = setup_logger("Auth")


def get_auth_message(client: APIClient) -> str:
    """
    Получает сообщение для подписи от API.
    
    Endpoint: GET /v1/auth/message
    """
    log.info("📨 Запрос сообщения для аутентификации...")
    
    # Увеличенный таймаут для auth (эндпоинт может отвечать медленно)
    response = client.get("/v1/auth/message", timeout=45)
    message = response.get("data", {}).get("message", "")
    
    if not message:
        log.error("❌ Сообщение для подписи не получено!")
        raise ValueError("Не удалось получить сообщение для подписи")
    
    log.info("✅ Сообщение получено")
    return message


def authenticate_eoa(client: APIClient) -> str:
    """
    Аутентификация для EOA (обычный кошелёк).
    
    Использует стандартную подпись EIP-191.
    """
    log.info("🔐 Режим: EOA (обычный кошелёк)")
    
    # Получаем сообщение
    message = get_auth_message(client)
    
    # Создаём аккаунт из приватного ключа
    private_key = config.PRIVATE_KEY
    if not private_key.startswith("0x"):
        private_key = "0x" + private_key
    
    account = Account.from_key(private_key)
    log.info(f"📍 Адрес: {account.address}")
    
    # Подписываем сообщение (EIP-191)
    signable = encode_defunct(text=message)
    signed = account.sign_message(signable)
    signature = "0x" + signed.signature.hex()
    
    # Отправляем запрос на получение JWT
    body = {
        "signer": account.address,
        "message": message,
        "signature": signature,
    }
    
    response = client.post("/v1/auth", data=body)
    jwt_token = response.get("data", {}).get("token", "")
    
    if jwt_token:
        client.set_jwt(jwt_token)
        log.info("✅ JWT токен получен (EOA)")
    
    return jwt_token


def authenticate_predict_account(client: APIClient) -> str:
    """
    Аутентификация для Predict Account (Smart Wallet).
    
    Использует специальный метод подписи из SDK:
    builder.sign_predict_account_message()
    """
    log.info("🔐 Режим: Predict Account (Smart Wallet)")
    log.info(f"📍 Predict Account: {config.PREDICT_ACCOUNT}")
    
    # Создаём OrderBuilder с Predict Account
    private_key = config.PRIVATE_KEY
    if not private_key.startswith("0x"):
        private_key = "0x" + private_key
    
    # chain_id из конфига (56 mainnet, 97 testnet) — как в liquidity_farmer
    builder = OrderBuilder.make(
        config.CHAIN_ID,
        private_key,
        OrderBuilderOptions(predict_account=config.PREDICT_ACCOUNT),
    )
    log.debug("OrderBuilder создан")
    
    # Получаем сообщение
    message = get_auth_message(client)
    
    # Подписываем СПЕЦИАЛЬНЫМ методом для Predict Account!
    log.info("🔏 Подписание через sign_predict_account_message...")
    signature = builder.sign_predict_account_message(message)
    log.debug(f"Подпись: {signature[:40]}...")
    
    # ВАЖНО: signer = PREDICT_ACCOUNT (Smart Wallet), не Privy Wallet!
    body = {
        "signer": config.PREDICT_ACCOUNT,
        "message": message,
        "signature": signature,
    }
    
    log.debug(f"Signer: {config.PREDICT_ACCOUNT}")
    
    response = client.post("/v1/auth", data=body)
    jwt_token = response.get("data", {}).get("token", "")
    
    if jwt_token:
        client.set_jwt(jwt_token)
        log.info("✅ JWT токен получен (Predict Account)")
    
    return jwt_token


def authenticate(client: APIClient) -> str:
    """
    Полный процесс аутентификации.
    
    Автоматически выбирает режим:
    - Если PREDICT_ACCOUNT установлен → Predict Account (Smart Wallet)
    - Иначе → EOA (обычный кошелёк)
    """
    log.info("=" * 50)
    log.info("🔐 НАЧАЛО АУТЕНТИФИКАЦИИ")
    log.info("=" * 50)
    
    # Проверяем наличие приватного ключа
    if not config.PRIVATE_KEY:
        log.error("❌ PRIVATE_KEY не установлен!")
        raise ValueError("PRIVATE_KEY не установлен в конфигурации")
    
    # Выбираем режим аутентификации
    if config.PREDICT_ACCOUNT:
        jwt = authenticate_predict_account(client)
    else:
        jwt = authenticate_eoa(client)
    
    log.info("=" * 50)
    log.info("✅ АУТЕНТИФИКАЦИЯ УСПЕШНА!")
    log.info("=" * 50)
    
    return jwt


def refresh_jwt(client: APIClient) -> str:
    """
    Обновляет JWT токен.
    
    Вызывается периодически для предотвращения истечения токена.
    JWT токены обычно действительны несколько часов.
    """
    log.info("🔄 Обновление JWT токена...")
    
    try:
        # Выбираем режим аутентификации
        if config.PREDICT_ACCOUNT:
            jwt = authenticate_predict_account(client)
        else:
            jwt = authenticate_eoa(client)
        
        log.info("✅ JWT токен обновлён")
        return jwt
        
    except Exception as e:
        log.error(f"❌ Ошибка обновления JWT: {e}")
        return client.jwt_token  # Возвращаем старый токен
