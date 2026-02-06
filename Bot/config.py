"""
==========================================================
КОНФИГУРАЦИЯ БОТА PREDICT.FUN
==========================================================

Этот модуль отвечает за:
- Загрузку настроек из .env файла
- Хранение URL-адресов API (mainnet/testnet)
- Хранение ключей и секретов
- Настройки таймаутов и лимитов

ИСПРАВЛЕНИЯ:
- Добавлен CHAIN_ID
- Логирование вынесено в функцию (не при импорте)
- Добавлена поддержка testnet chain_id

Документация API: https://dev.predict.fun/
==========================================================
"""
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


def _load_env_file(env_path: Path) -> dict:
    """
    Загружает переменные из .env файла.
    
    Args:
        env_path: Путь к .env файлу
        
    Returns:
        Словарь загруженных переменных
    """
    loaded = {}
    
    if not env_path.exists():
        return loaded
    
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            # Пропускаем пустые строки и комментарии
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                # Убираем кавычки если есть
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                # Устанавливаем только если переменная не задана
                os.environ.setdefault(key, value)
                if value:
                    loaded[key] = value
    
    return loaded


# ==========================================================
# ЗАГРУЗКА .ENV ФАЙЛА
# ==========================================================
_env_path = Path(__file__).parent / ".env"
_loaded_vars = _load_env_file(_env_path)

# Логируем при первой загрузке
if _loaded_vars:
    print(f"[CONFIG] Загрузка .env из: {_env_path}")
    for key in _loaded_vars:
        print(f"[CONFIG] Загружено: {key}=***")
elif not _env_path.exists():
    print(f"[CONFIG] ⚠️  .env файл не найден: {_env_path}")


@dataclass
class Config:
    """
    Класс конфигурации с настройками API.
    
    Атрибуты:
        MAINNET_URL: URL для боевой сети BNB (требует API ключ)
        TESTNET_URL: URL для тестовой сети BNB (без API ключа)
        BASE_URL: Текущий активный URL (mainnet или testnet)
        API_KEY: Ключ API для mainnet (получить в Discord)
        PRIVATE_KEY: Приватный ключ кошелька для подписи
        PREDICT_ACCOUNT: Адрес Predict Account (для Smart Wallet)
        CHAIN_ID: ID блокчейна (56 для mainnet, 97 для testnet)
        REQUEST_TIMEOUT: Таймаут HTTP запросов в секундах
    """
    
    # ==========================================================
    # API ENDPOINTS
    # ==========================================================
    MAINNET_URL: str = "https://api.predict.fun"
    TESTNET_URL: str = "https://api-testnet.predict.fun"
    
    # ==========================================================
    # CHAIN IDS
    # ==========================================================
    MAINNET_CHAIN_ID: int = 56   # BNB Smart Chain Mainnet
    TESTNET_CHAIN_ID: int = 97   # BNB Smart Chain Testnet
    
    # ==========================================================
    # АКТИВНАЯ СЕТЬ
    # ==========================================================
    # Можно переключить через переменную окружения PREDICT_NETWORK
    _network: str = field(default_factory=lambda: os.getenv("PREDICT_NETWORK", "mainnet").lower())
    
    @property
    def BASE_URL(self) -> str:
        """Возвращает активный URL в зависимости от сети."""
        return self.TESTNET_URL if self._network == "testnet" else self.MAINNET_URL
    
    @property
    def CHAIN_ID(self) -> int:
        """Возвращает Chain ID в зависимости от сети."""
        return self.TESTNET_CHAIN_ID if self._network == "testnet" else self.MAINNET_CHAIN_ID
    
    @property
    def IS_TESTNET(self) -> bool:
        """Проверяет используется ли testnet."""
        return self._network == "testnet"
    
    # ==========================================================
    # АУТЕНТИФИКАЦИЯ
    # ==========================================================
    API_KEY: str = field(default_factory=lambda: os.getenv("PREDICT_API_KEY", ""))
    PRIVATE_KEY: str = field(default_factory=lambda: os.getenv("PREDICT_PRIVATE_KEY", ""))
    PREDICT_ACCOUNT: str = field(default_factory=lambda: os.getenv("PREDICT_ACCOUNT", ""))
    
    # ==========================================================
    # НАСТРОЙКИ ЗАПРОСОВ
    # ==========================================================
    REQUEST_TIMEOUT: int = 30
    
    # ==========================================================
    # RATE LIMITING
    # ==========================================================
    RATE_LIMIT_REQUESTS: int = 240
    RATE_LIMIT_PERIOD: int = 60


# ==========================================================
# ГЛОБАЛЬНЫЙ ЭКЗЕМПЛЯР КОНФИГУРАЦИИ
# ==========================================================
config = Config()

# Логируем активную конфигурацию
print(f"[CONFIG] Активная сеть: {config.BASE_URL}")
print(f"[CONFIG] Chain ID: {config.CHAIN_ID}")
print(f"[CONFIG] API ключ: {'✅ Установлен' if config.API_KEY else '❌ Не установлен'}")
print(f"[CONFIG] Private key: {'✅ Установлен' if config.PRIVATE_KEY else '❌ Не установлен'}")
