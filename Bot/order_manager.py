"""
==========================================================
МЕНЕДЖЕР ОРДЕРОВ PREDICT.FUN
==========================================================

Модуль для создания и отмены ордеров.

Endpoints:
- POST /v1/orders - создание ордера
- POST /v1/orders/remove - отмена ордеров
- GET /v1/orders - получение активных ордеров

ИСПРАВЛЕНИЯ:
- Добавлен retry при создании ордера
- Исправлен расчёт precision
- Добавлен rate limiting
- Проверка минимального размера ордера
- Лучшая обработка ошибок

==========================================================
"""
import time
import requests
import predict_sdk
from typing import Dict, Any, List, Optional, Tuple

from config import config
from logger import setup_logger
from utils import MIN_ORDER_SIZE

log = setup_logger("OrderManager")

# Precision для amounts (должны быть кратны этому значению)
PRECISION = 10**13

# Retry настройки
MAX_RETRIES = 3
RETRY_DELAY = 1  # секунды

# Rate limiting
_last_request_time = 0.0
MIN_REQUEST_INTERVAL = 0.15  # 150ms между запросами

# Таймаут запросов
REQUEST_TIMEOUT = 30


def _rate_limit():
    """Обеспечивает минимальный интервал между запросами."""
    global _last_request_time
    elapsed = time.time() - _last_request_time
    if elapsed < MIN_REQUEST_INTERVAL:
        time.sleep(MIN_REQUEST_INTERVAL - elapsed)
    _last_request_time = time.time()


def calculate_order_amounts(shares: int, price_cents: int) -> Dict[str, int]:
    """
    Рассчитывает maker_amount и taker_amount для SELL ордера.
    
    Args:
        shares: Количество shares (целое число, минимум 1)
        price_cents: Цена в центах (54 = 0.54)
        
    Returns:
        Dict с maker_amount, taker_amount, price_per_share_wei
        
    Raises:
        ValueError: Если shares или price_cents некорректны
    """
    if shares < MIN_ORDER_SIZE:
        raise ValueError(f"Минимальный размер ордера: {MIN_ORDER_SIZE} shares")
    
    if price_cents < 1 or price_cents > 99:
        raise ValueError(f"Цена должна быть от 1 до 99 центов, получено: {price_cents}")
    
    # Базовые значения (целочисленные операции для точности)
    maker_amount = shares * 10**18
    taker_amount = shares * price_cents * 10**16
    price_per_share_wei = price_cents * 10**16
    
    # Округление до precision с сохранением пропорции
    maker_rounded = (maker_amount // PRECISION) * PRECISION
    taker_rounded = (taker_amount // PRECISION) * PRECISION
    
    # Если после округления maker стал 0, используем минимальные значения
    # с правильным соотношением цены
    if maker_rounded == 0:
        # Минимальный ордер = PRECISION wei = 0.00001 share
        maker_rounded = PRECISION
        # taker = maker * price / 100 (цена в долях от 1)
        taker_rounded = (PRECISION * price_cents) // 100
        # Округляем taker тоже до precision
        taker_rounded = max((taker_rounded // PRECISION) * PRECISION, PRECISION)
        log.warning(f"⚠️  Очень маленький ордер, используем минимальные amounts")
    
    # Если taker стал 0 после округления
    if taker_rounded == 0:
        taker_rounded = PRECISION
    
    return {
        "maker_amount": maker_rounded,
        "taker_amount": taker_rounded,
        "price_per_share_wei": price_per_share_wei
    }


def create_sell_order(
    builder: predict_sdk.OrderBuilder,
    token_id: str,
    shares: int,
    price_cents: int,
    is_neg_risk: bool,
    is_yield_bearing: bool,
    fee_rate_bps: int = 200,
    jwt_token: str = None
) -> Optional[Dict[str, Any]]:
    """
    Создаёт SELL лимитный ордер с retry логикой.
    
    Args:
        builder: OrderBuilder для подписи
        token_id: ID токена
        shares: Количество shares
        price_cents: Цена в центах
        is_neg_risk: Флаг негативного риска маркета
        is_yield_bearing: Флаг yield bearing
        fee_rate_bps: Комиссия в basis points
        jwt_token: JWT токен для авторизации
        
    Returns:
        Dict с orderId и orderHash или None при ошибке
    """
    # Валидация
    if shares < MIN_ORDER_SIZE:
        log.error(f"❌ Слишком мало shares: {shares} < {MIN_ORDER_SIZE}")
        return None
    
    if not token_id:
        log.error("❌ token_id не указан")
        return None
    
    try:
        amounts = calculate_order_amounts(shares, price_cents)
    except ValueError as e:
        log.error(f"❌ Ошибка расчёта amounts: {e}")
        return None
    
    log.info(f"📝 Создание ордера: SELL {shares} @ 0.{price_cents:02d}")
    
    for attempt in range(MAX_RETRIES):
        try:
            _rate_limit()
            
            # Строим ордер
            order = builder.build_order(
                strategy='LIMIT',
                data=predict_sdk.BuildOrderInput(
                    side=predict_sdk.Side.SELL,
                    token_id=token_id,
                    maker_amount=str(amounts["maker_amount"]),
                    taker_amount=str(amounts["taker_amount"]),
                    fee_rate_bps=fee_rate_bps
                )
            )
            
            # Подписываем
            typed_data = builder.build_typed_data(
                order, is_neg_risk=is_neg_risk, is_yield_bearing=is_yield_bearing
            )
            signed = builder.sign_typed_data_order(typed_data)
            
            # Формируем payload
            payload = {
                "data": {
                    "strategy": "LIMIT",
                    "pricePerShare": str(amounts["price_per_share_wei"]),
                    "order": {
                        "salt": order.salt,
                        "maker": order.maker,
                        "signer": order.signer,
                        "taker": order.taker,
                        "tokenId": order.token_id,
                        "makerAmount": order.maker_amount,
                        "takerAmount": order.taker_amount,
                        "expiration": order.expiration,
                        "nonce": order.nonce,
                        "feeRateBps": order.fee_rate_bps,
                        "side": int(order.side),
                        "signatureType": int(order.signature_type),
                        "signature": signed.signature
                    }
                }
            }
            
            # Отправляем
            headers = {
                "x-api-key": config.API_KEY,
                "Authorization": f"Bearer {jwt_token}",
                "Content-Type": "application/json"
            }
            
            resp = requests.post(
                f"{config.BASE_URL}/v1/orders", 
                json=payload, 
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            
            if resp.status_code in [200, 201]:
                data = resp.json().get("data", {})
                log.info(f"✅ Ордер создан: ID={data.get('orderId')}")
                return data
            elif resp.status_code == 429:
                # Rate limit - ждём и повторяем
                retry_after = int(resp.headers.get("Retry-After", 5))
                log.warning(f"⚠️  Rate limit, ожидание {retry_after} сек...")
                time.sleep(retry_after)
                continue
            else:
                error_text = resp.text[:300]
                log.error(f"❌ Ошибка создания (попытка {attempt+1}/{MAX_RETRIES}): {error_text}")
                
                # Если ошибка не временная, не повторяем
                if resp.status_code in [400, 401, 403]:
                    return None
                
                time.sleep(RETRY_DELAY)
                
        except requests.exceptions.Timeout:
            log.error(f"❌ Таймаут (попытка {attempt+1}/{MAX_RETRIES})")
            time.sleep(RETRY_DELAY)
        except requests.exceptions.RequestException as e:
            log.error(f"❌ Ошибка сети (попытка {attempt+1}/{MAX_RETRIES}): {e}")
            time.sleep(RETRY_DELAY)
        except Exception as e:
            log.error(f"❌ Неожиданная ошибка: {e}")
            return None
    
    log.error(f"❌ Все {MAX_RETRIES} попыток исчерпаны")
    return None


def cancel_orders(order_ids: List[str], jwt_token: str) -> Tuple[bool, int]:
    """
    Отменяет ордера по их ID с retry логикой.
    
    Args:
        order_ids: Список ID ордеров для отмены
        jwt_token: JWT токен для авторизации
        
    Returns:
        Tuple (success: bool, cancelled_count: int)
        - success=True, count>0: ордера успешно отменены
        - success=True, count=0: ордера не найдены (уже отменены/исполнены)
        - success=False, count=0: ошибка при отмене
    """
    if not order_ids:
        return True, 0
    
    log.debug(f"🗑️  Отмена ордеров: {order_ids}")
    
    headers = {
        "x-api-key": config.API_KEY,
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json"
    }
    
    # order_ids должны быть строками
    str_ids = [str(oid) for oid in order_ids]
    payload = {"data": {"ids": str_ids}}
    
    for attempt in range(MAX_RETRIES):
        try:
            _rate_limit()
            
            resp = requests.post(
                f"{config.BASE_URL}/v1/orders/remove", 
                json=payload, 
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            
            if resp.status_code == 200:
                data = resp.json()
                removed = data.get("removed", data.get("data", {}).get("removed", []))
                
                if removed:
                    log.info(f"✅ Отменено: {len(removed)} ордеров")
                    return True, len(removed)
                else:
                    # Ордера не найдены - возможно уже отменены или исполнены
                    log.warning(f"⚠️  Ордера не найдены (возможно уже отменены/исполнены)")
                    return True, 0
            elif resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", 5))
                log.warning(f"⚠️  Rate limit, ожидание {retry_after} сек...")
                time.sleep(retry_after)
                continue
            else:
                log.error(f"❌ Ошибка отмены ({resp.status_code}): {resp.text[:200]}")
                
                if resp.status_code in [400, 401, 403]:
                    return False, 0
                
                time.sleep(RETRY_DELAY)
                
        except requests.exceptions.Timeout:
            log.error(f"❌ Таймаут при отмене (попытка {attempt+1}/{MAX_RETRIES})")
            time.sleep(RETRY_DELAY)
        except requests.exceptions.RequestException as e:
            log.error(f"❌ Ошибка сети при отмене: {e}")
            time.sleep(RETRY_DELAY)
        except Exception as e:
            log.error(f"❌ Исключение при отмене: {e}")
            return False, 0
    
    log.error(f"❌ Все {MAX_RETRIES} попыток отмены исчерпаны")
    return False, 0


def get_active_orders(jwt_token: str) -> List[Dict[str, Any]]:
    """
    Получает список активных ордеров с rate limiting.
    
    Args:
        jwt_token: JWT токен для авторизации
        
    Returns:
        Список активных ордеров
    """
    headers = {
        "x-api-key": config.API_KEY,
        "Authorization": f"Bearer {jwt_token}"
    }
    
    try:
        _rate_limit()
        
        resp = requests.get(
            f"{config.BASE_URL}/v1/orders", 
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )
        
        if resp.status_code == 200:
            return resp.json().get("data", [])
        else:
            log.warning(f"⚠️  Ошибка получения ордеров: {resp.status_code}")
            return []
            
    except Exception as e:
        log.error(f"❌ Ошибка получения ордеров: {e}")
        return []


def is_order_active(order_id: str, jwt_token: str) -> bool:
    """
    Проверяет что ордер всё ещё активен.
    
    Args:
        order_id: ID ордера
        jwt_token: JWT токен для авторизации
        
    Returns:
        True если ордер активен (OPEN), False иначе
    """
    headers = {
        "x-api-key": config.API_KEY,
        "Authorization": f"Bearer {jwt_token}"
    }
    
    try:
        _rate_limit()
        
        resp = requests.get(
            f"{config.BASE_URL}/v1/orders/{order_id}",
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )
        
        if resp.status_code == 200:
            data = resp.json().get("data", {})
            status = data.get("status", "")
            return status == "OPEN"
        elif resp.status_code == 404:
            # Ордер не найден - уже исполнен или отменён
            return False
        else:
            log.warning(f"⚠️  Ошибка проверки ордера {order_id}: {resp.status_code}")
            return True  # Считаем активным при ошибке (безопаснее)
            
    except Exception as e:
        log.warning(f"⚠️  Ошибка проверки ордера: {e}")
        return True  # Считаем активным при ошибке
