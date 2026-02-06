"""
==========================================================
СИСТЕМА ЛОГИРОВАНИЯ PREDICT.FUN BOT
==========================================================

Этот модуль отвечает за:
- Настройку цветного вывода в консоль
- Форматирование логов с временными метками
- Создание логгеров для разных модулей

Уровни логирования:
- DEBUG:    Детальная отладочная информация (синий)
- INFO:     Общая информация о работе (зелёный)
- WARNING:  Предупреждения (жёлтый)
- ERROR:    Ошибки (красный)
- CRITICAL: Критические ошибки (пурпурный)
==========================================================
"""
import logging
import sys
from datetime import datetime


# ==========================================================
# ANSI ЦВЕТА ДЛЯ ТЕРМИНАЛА
# ==========================================================
class Colors:
    """
    ANSI escape коды для цветного вывода в терминал.
    Работает в большинстве Unix-терминалов и Windows 10+.
    """
    RESET = "\033[0m"      # Сброс всех стилей
    RED = "\033[91m"       # Красный (ошибки)
    GREEN = "\033[92m"     # Зелёный (успех, info)
    YELLOW = "\033[93m"    # Жёлтый (предупреждения)
    BLUE = "\033[94m"      # Синий (время, debug)
    MAGENTA = "\033[95m"   # Пурпурный (имя модуля, critical)
    CYAN = "\033[96m"      # Голубой (debug)
    WHITE = "\033[97m"     # Белый
    BOLD = "\033[1m"       # Жирный текст


# ==========================================================
# ФОРМАТТЕР С ЦВЕТНЫМ ВЫВОДОМ
# ==========================================================
class ColoredFormatter(logging.Formatter):
    """
    Кастомный форматтер для цветного вывода логов.
    
    Формат вывода:
    [HH:MM:SS] [LEVEL] module_name → сообщение
    
    Цвета уровней:
    - DEBUG:    Голубой
    - INFO:     Зелёный  
    - WARNING:  Жёлтый
    - ERROR:    Красный
    - CRITICAL: Пурпурный
    """
    
    # Соответствие уровней логирования и цветов
    LEVEL_COLORS = {
        logging.DEBUG: Colors.CYAN,
        logging.INFO: Colors.GREEN,
        logging.WARNING: Colors.YELLOW,
        logging.ERROR: Colors.RED,
        logging.CRITICAL: Colors.MAGENTA,
    }
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Форматирует запись лога с цветами.
        
        Args:
            record: Объект записи лога
            
        Returns:
            Отформатированная строка с ANSI цветами
        """
        # Получаем цвет для уровня
        color = self.LEVEL_COLORS.get(record.levelno, Colors.WHITE)
        
        # Форматируем время (только время без даты)
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Форматируем уровень (центрированный, 8 символов)
        level = f"{color}{Colors.BOLD}[{record.levelname:^8}]{Colors.RESET}"
        
        # Форматируем время
        time_str = f"{Colors.BLUE}[{timestamp}]{Colors.RESET}"
        
        # Форматируем имя модуля
        name = f"{Colors.MAGENTA}{record.name}{Colors.RESET}"
        
        # Собираем итоговую строку
        return f"{time_str} {level} {name} → {record.getMessage()}"


# ==========================================================
# ФАБРИКА ЛОГГЕРОВ
# ==========================================================
def setup_logger(name: str, level: int = logging.DEBUG) -> logging.Logger:
    """
    Создаёт и настраивает логгер для модуля.
    
    Args:
        name: Имя логгера (обычно имя модуля)
        level: Уровень логирования (по умолчанию DEBUG)
        
    Returns:
        Настроенный объект логгера
        
    Пример использования:
        from logger import setup_logger
        log = setup_logger("MyModule")
        log.info("Сообщение")
    """
    # Получаем или создаём логгер
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Добавляем handler только если его ещё нет
    # (избегаем дублирования при повторных вызовах)
    if not logger.handlers:
        # Создаём handler для вывода в stdout
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(ColoredFormatter())
        logger.addHandler(handler)
    
    return logger


# ==========================================================
# ИСПОЛЬЗОВАНИЕ
# ==========================================================
# from logger import setup_logger
# log = setup_logger("MyModule")
# log.info("Сообщение")
