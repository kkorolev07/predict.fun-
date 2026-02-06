"""
==========================================================
ОБЩИЕ УТИЛИТЫ PREDICT.FUN BOT
==========================================================

Модуль с общими функциями, используемыми в разных частях бота.

==========================================================
"""
from typing import Dict, Any, Optional


def is_no_token(outcome: Dict[str, Any]) -> bool:
    """
    Определяет является ли outcome токеном NO.
    
    Args:
        outcome: Словарь с данными outcome
        
    Returns:
        True если это NO токен
    """
    name = outcome.get("name", "").upper()
    return name == "NO" or name == "НЕТ"


def generate_unique_key(market_id: Any, token_id: str) -> str:
    """
    Генерирует уникальный ключ для позиции.
    
    Args:
        market_id: ID маркета
        token_id: Token ID (может быть длинным)
        
    Returns:
        Уникальный ключ формата "market_id_token_id_prefix"
    """
    if not token_id:
        return str(market_id)
    
    # Безопасный срез - берём первые 20 символов
    token_prefix = token_id[:20] if len(token_id) >= 20 else token_id
    return f"{market_id}_{token_prefix}"


def safe_int(value: Any, default: int = 0) -> int:
    """
    Безопасное преобразование в int.
    
    Args:
        value: Значение для конвертации
        default: Значение по умолчанию
        
    Returns:
        int значение или default
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    """
    Безопасное преобразование в float.
    
    Args:
        value: Значение для конвертации
        default: Значение по умолчанию
        
    Returns:
        float значение или default
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def wei_to_shares(amount_wei: int) -> int:
    """
    Конвертирует wei в shares.
    
    Args:
        amount_wei: Количество в wei
        
    Returns:
        Количество shares
    """
    # Используем целочисленное деление для избежания потери точности
    return amount_wei // 10**18


def shares_to_wei(shares: int) -> int:
    """
    Конвертирует shares в wei.
    
    Args:
        shares: Количество shares
        
    Returns:
        Количество в wei
    """
    # Используем целочисленное умножение для точности
    return shares * 10**18


# Минимальный размер ордера в shares
MIN_ORDER_SIZE = 1

# Максимальное количество ордеров за раз
MAX_ORDERS_PER_BATCH = 10

