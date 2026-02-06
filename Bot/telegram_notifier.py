"""
==========================================================
TELEGRAM УВЕДОМЛЕНИЯ - ПРОСТОЙ ФОРВАРД ЛОГОВ
==========================================================

Просто пересылает логи из терминала в Telegram.

Использование:
    from telegram_notifier import send_logs, TelegramLogHandler
    
    # Отправить логи
    send_logs("Бот запущен\nСоздано 4 ордера")
    
    # Добавить handler для автоматической отправки
    logger.addHandler(TelegramLogHandler())
==========================================================
"""
import os
import logging
import requests
from typing import Optional, List
from datetime import datetime
from pathlib import Path
from collections import deque

from logger import setup_logger

log = setup_logger("Telegram")

# ==========================================================
# КОНФИГУРАЦИЯ
# ==========================================================

# Название софта (можно менять)
SOFT_NAME = "PREDICT.FUN"

# Telegram credentials
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# URL для Telegram API
TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/{method}"

# Буфер для накопления логов
_log_buffer: deque = deque(maxlen=50)
_last_send_time: float = 0
BATCH_INTERVAL = 30  # Отправлять логи каждые 30 секунд


# ==========================================================
# НАСТРОЙКА
# ==========================================================

def set_soft_name(name: str) -> None:
    """Устанавливает название софта в заголовке."""
    global SOFT_NAME
    SOFT_NAME = name
    log.info(f"Название софта: {SOFT_NAME}")


def set_credentials(bot_token: str, chat_id: str) -> None:
    """Устанавливает Telegram credentials."""
    global TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    TELEGRAM_BOT_TOKEN = bot_token
    TELEGRAM_CHAT_ID = chat_id


def get_chat_id(bot_token: Optional[str] = None) -> Optional[str]:
    """Получает chat_id из последнего сообщения боту."""
    token = bot_token or TELEGRAM_BOT_TOKEN
    if not token:
        return None
    
    try:
        url = TELEGRAM_API_URL.format(token=token, method="getUpdates")
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if data.get("ok") and data.get("result"):
            last_update = data["result"][-1]
            message = last_update.get("message", {})
            chat = message.get("chat", {})
            return str(chat.get("id", ""))
        return None
    except Exception:
        return None


# ==========================================================
# ОСНОВНАЯ ФУНКЦИЯ - ОТПРАВКА ЛОГОВ
# ==========================================================

def send_logs(logs: str, silent: bool = True) -> bool:
    """
    Отправляет логи в Telegram.
    
    Формат:
    🎰 PREDICT.FUN SOFT
    ━━━━━━━━━━━━━━━━━━━━━━
    ЛОГИ
    ЛОГИ
    ЛОГИ
    
    Args:
        logs: Текст логов (многострочный)
        silent: Без звука (по умолчанию True)
        
    Returns:
        True если отправлено
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    
    # Формируем сообщение
    text = (
        f"🎰 <b>{SOFT_NAME} SOFT</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<code>{logs[:3800]}</code>"  # Лимит Telegram ~4096
    )
    
    try:
        url = TELEGRAM_API_URL.format(token=TELEGRAM_BOT_TOKEN, method="sendMessage")
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_notification": silent
        }
        
        response = requests.post(url, json=payload, timeout=10)
        return response.json().get("ok", False)
        
    except Exception as e:
        log.error(f"Ошибка отправки в Telegram: {e}")
        return False


def send_log_line(line: str) -> None:
    """
    Добавляет строку в буфер логов.
    Логи отправляются батчами каждые BATCH_INTERVAL секунд.
    """
    global _last_send_time
    
    _log_buffer.append(line)
    
    current_time = datetime.now().timestamp()
    
    # Отправляем если прошло достаточно времени или буфер полон
    if current_time - _last_send_time >= BATCH_INTERVAL or len(_log_buffer) >= 50:
        flush_logs()


def flush_logs() -> bool:
    """Отправляет накопленные логи."""
    global _last_send_time
    
    if not _log_buffer:
        return False
    
    logs = "\n".join(_log_buffer)
    _log_buffer.clear()
    _last_send_time = datetime.now().timestamp()
    
    return send_logs(logs)


# ==========================================================
# TELEGRAM HANDLER ДЛЯ ЛОГГЕРА
# ==========================================================

# Сообщения, которые НЕ отправлять в Telegram (рутинная проверка)
TELEGRAM_SKIP_PATTERNS = (
    "Проверка ",           # "🔍 Проверка N ордеров..."
    "ордеров...",          # конец той же фразы
)

# Ключевые слова важных событий (INFO с ними отправляем)
TELEGRAM_IMPORTANT_KEYWORDS = (
    "переставк", "Переставлен", "Отмен", "отмен", "Создан", "создан",
    "Ордер создан", "Создание ордера", "Создание ордеров", "Создано новых",
    "ошибк", "ОШИБКА", "ОТМЕНА", "ЗАПУСК", "Остановка",
    "остановлен", "Farmer остановлен", "Цена не изменилась", "Частичное исполнение",
    "позиция продана", "на границе", "дня - отмена", "Не удалось",
    "критическая ошибка", "Отменено", "сигнал завершения", "Отменено:", "ордеров",
    "Повторный вход", "ожидание возврата", "цена в диапазоне",
    "Активных ордеров", "SELL ", "ID=",
)


def _should_send_to_telegram(record: logging.LogRecord) -> bool:
    """
    Решает, отправлять ли запись в Telegram.
    Отправляем: WARNING, ERROR, CRITICAL и важные INFO.
    Не отправляем: рутинные INFO (например "Проверка N ордеров...").
    """
    message = record.getMessage()
    # Убираем ANSI коды для проверки
    import re
    msg_clean = re.sub(r'\033\[[0-9;]*m', '', message)
    
    # Всегда отправляем предупреждения и ошибки
    if record.levelno >= logging.WARNING:
        return True
    
    # INFO: пропускаем рутинные сообщения о проверке
    if record.levelno == logging.INFO:
        if any(p in msg_clean for p in TELEGRAM_SKIP_PATTERNS):
            return False
        # Отправляем INFO только с важными ключевыми словами
        if any(kw in msg_clean for kw in TELEGRAM_IMPORTANT_KEYWORDS):
            return True
        # Остальные INFO (общие старты цикла, настройки) не слать
        return False
    
    return False


class TelegramLogHandler(logging.Handler):
    """
    Logging handler - отправляет в Telegram только важные события:
    перестановки ордеров, отмены, ошибки, изменения. Без рутинных "Проверка ордеров".
    """
    
    def __init__(self, level: int = logging.INFO, batch_mode: bool = True):
        """
        Args:
            level: Минимальный уровень логов (INFO по умолчанию)
            batch_mode: Накапливать логи и отправлять батчами
        """
        super().__init__(level)
        self.batch_mode = batch_mode
    
    def emit(self, record: logging.LogRecord) -> None:
        """Обрабатывает лог-запись. В Telegram уходят только важные сообщения."""
        try:
            if not _should_send_to_telegram(record):
                return
            
            timestamp = datetime.now().strftime("%H:%M:%S")
            level = record.levelname[:4]
            message = record.getMessage()
            
            import re
            message = re.sub(r'\033\[[0-9;]*m', '', message)
            
            log_line = f"[{timestamp}] [{level}] {record.name}: {message}"
            
            if self.batch_mode:
                send_log_line(log_line)
            else:
                send_logs(log_line)
                
        except Exception:
            self.handleError(record)


# ==========================================================
# УТИЛИТЫ
# ==========================================================

def test_connection(bot_token: Optional[str] = None) -> bool:
    """Тестирует подключение к боту."""
    token = bot_token or TELEGRAM_BOT_TOKEN
    if not token:
        return False
    
    try:
        url = TELEGRAM_API_URL.format(token=token, method="getMe")
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if data.get("ok"):
            bot_info = data.get("result", {})
            log.info(f"✅ Бот: @{bot_info.get('username')}")
            return True
        return False
    except Exception:
        return False


def notify(message: str) -> bool:
    """Простое уведомление (алиас для send_logs)."""
    return send_logs(message, silent=False)


def notify_error(message: str, exception: Optional[Exception] = None) -> bool:
    """Уведомление об ошибке."""
    text = f"❌ ОШИБКА: {message}"
    if exception:
        text += f"\n{type(exception).__name__}: {str(exception)[:200]}"
    return send_logs(text, silent=False)


# ==========================================================
# ИНИЦИАЛИЗАЦИЯ
# ==========================================================

# Пытаемся загрузить из .env
def _init():
    global TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

_init()
