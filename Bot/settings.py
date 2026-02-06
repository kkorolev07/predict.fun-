"""
==========================================================
НАСТРОЙКИ БОТА
==========================================================

Глобальные настройки которые можно менять во время работы.
Сохраняются в JSON файл.

==========================================================
"""
import json
import os
from typing import Dict, Any

from logger import setup_logger

log = setup_logger("Settings")

# Файл настроек
SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "bot_settings.json")

# Настройки по умолчанию
DEFAULT_SETTINGS = {
    "check_event_date": True,       # Проверять дату события
    "min_days_before_event": 1,     # (устарело, используйте min_hours_before_event)
    "min_hours_before_event": 24,   # Минимум часов до конца события (24 = 1 день, 1 = 1 час)
    "check_interval": 10,           # Интервал проверки (сек)
    "min_price": 10,               # Мин. цена (центы)
    "max_price": 90,               # Макс. цена (центы)
    "safe_position": 3,            # Безопасная позиция в стакане
}

# Глобальные настройки (в памяти)
_settings: Dict[str, Any] = {}


def load_settings() -> Dict[str, Any]:
    """Загружает настройки из файла."""
    global _settings
    
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                _settings = json.load(f)
                log.debug(f"Настройки загружены из {SETTINGS_FILE}")
        except Exception as e:
            log.warning(f"Ошибка загрузки настроек: {e}")
            _settings = DEFAULT_SETTINGS.copy()
    else:
        _settings = DEFAULT_SETTINGS.copy()
    
    # Миграция: min_days -> min_hours (для старых конфигов)
    if "min_hours_before_event" not in _settings:
        old_days = _settings.get("min_days_before_event", 1)
        _settings["min_hours_before_event"] = int(old_days) * 24
    
    # Добавляем отсутствующие настройки
    for key, value in DEFAULT_SETTINGS.items():
        if key not in _settings:
            _settings[key] = value
    
    return _settings


def save_settings() -> None:
    """Сохраняет настройки в файл."""
    global _settings
    
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(_settings, f, indent=2)
        log.debug("Настройки сохранены")
    except Exception as e:
        log.error(f"Ошибка сохранения настроек: {e}")


def get_setting(key: str, default: Any = None) -> Any:
    """Получает значение настройки."""
    global _settings
    
    if not _settings:
        load_settings()
    
    return _settings.get(key, default)


def set_setting(key: str, value: Any) -> None:
    """Устанавливает значение настройки."""
    global _settings
    
    if not _settings:
        load_settings()
    
    _settings[key] = value
    save_settings()


def toggle_setting(key: str) -> bool:
    """Переключает булево значение настройки."""
    current = get_setting(key, True)
    new_value = not current
    set_setting(key, new_value)
    return new_value


def display_settings() -> None:
    """Выводит текущие настройки."""
    settings = load_settings()
    
    print("\n" + "=" * 50)
    print("⚙️  ТЕКУЩИЕ НАСТРОЙКИ:")
    print("=" * 50)
    
    # Проверка даты события
    check_date = settings.get("check_event_date", True)
    status = "✅ ВКЛ" if check_date else "❌ ВЫКЛ"
    print(f"  📅 Проверка даты события: {status}")
    
    if check_date:
        min_h = settings.get("min_hours_before_event", 24)
        h_disp = int(min_h) if isinstance(min_h, (int, float)) and min_h == int(min_h) else min_h
        if min_h < 24:
            print(f"     └─ Отменять ордера за {h_disp} ч до конца события")
        else:
            print(f"     └─ Отменять ордера за {h_disp} ч ({int(min_h) // 24} д) до конца события")
    
    # Интервал
    interval = settings.get("check_interval", 10)
    print(f"  ⏱️  Интервал проверки: {interval} сек")
    
    # Диапазон цен
    min_p = settings.get("min_price", 10)
    max_p = settings.get("max_price", 90)
    print(f"  💰 Диапазон цен: 0.{min_p:02d} - 0.{max_p:02d}")
    
    # Позиция в стакане
    pos = settings.get("safe_position", 3)
    print(f"  📊 Безопасная позиция: {pos}-е место от топа")
    
    print("=" * 50)


def ensure_loaded() -> None:
    """Гарантирует что настройки загружены. Вызывайте перед использованием."""
    global _settings
    if not _settings:
        load_settings()

