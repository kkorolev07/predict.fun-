"""
==========================================================
ВЫБОР МАРКЕТОВ ДЛЯ ФАРМИНГА
==========================================================

Модуль для интерактивного выбора маркетов и сохранения
настроек между перезапусками.

Функции:
- Отображение доступных позиций
- Выбор маркетов для фарминга
- Сохранение/загрузка в JSON файл

==========================================================
"""
import json
import os
from typing import Dict, Any, List, Optional
from datetime import datetime

from logger import setup_logger
from utils import generate_unique_key, wei_to_shares

log = setup_logger("Selector")

# Файл для сохранения выбора
SELECTION_FILE = os.path.join(os.path.dirname(__file__), "selected_markets.json")


def load_selection() -> Dict[str, Any]:
    """Загружает сохранённый выбор маркетов."""
    if os.path.exists(SELECTION_FILE):
        try:
            with open(SELECTION_FILE, "r") as f:
                data = json.load(f)
                log.info(f"📂 Загружен выбор: {len(data.get('markets', []))} маркетов")
                return data
        except Exception as e:
            log.warning(f"⚠️  Ошибка загрузки: {e}")
    return {"markets": [], "updated_at": None}


def save_selection(market_keys: List[str], positions_info: Dict) -> None:
    """Сохраняет выбор маркетов."""
    data = {
        "markets": market_keys,
        "details": positions_info,
        "updated_at": datetime.now().isoformat()
    }
    
    with open(SELECTION_FILE, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    log.info(f"💾 Сохранено: {len(market_keys)} маркетов")


def display_positions(positions: List[Dict]) -> Dict[int, Dict]:
    """Отображает позиции для выбора, сгруппированные по событию."""
    print("\n" + "=" * 70)
    print("📋 ДОСТУПНЫЕ ПОЗИЦИИ ДЛЯ ФАРМИНГА")
    print("   💡 Выбор одной позиции автоматически добавит парную!")
    print("=" * 70)
    
    indexed = {}
    
    # Группируем по market_id
    by_market = {}
    for i, pos in enumerate(positions, 1):
        market = pos.get("market", {})
        outcome = pos.get("outcome", {})
        
        shares = wei_to_shares(int(pos.get("amount", 0)))
        market_id = market.get("id")
        token_id = outcome.get("onChainId", "")
        
        unique_key = generate_unique_key(market_id, token_id)
        
        indexed[i] = {
            "position": pos,
            "market": market,
            "outcome": outcome,
            "shares": shares,
            "unique_key": unique_key,
            "market_id": market_id,
            "token_id": token_id
        }
        
        if market_id not in by_market:
            by_market[market_id] = []
        by_market[market_id].append(i)
    
    # Выводим сгруппированно
    for market_id, indices in by_market.items():
        first = indexed[indices[0]]
        title = first["market"].get("title", "N/A")[:50]
        
        # Заголовок события
        if len(indices) > 1:
            print(f"\n  📌 {title} (ID: {market_id})")
            for idx in indices:
                info = indexed[idx]
                outcome_name = info["outcome"].get("name", "N/A")
                shares = info["shares"]
                print(f"      [{idx:2d}] {outcome_name}: {shares:,} shares")
        else:
            # Одиночная позиция
            info = indexed[indices[0]]
            outcome_name = info["outcome"].get("name", "N/A")
            shares = info["shares"]
            print(f"\n  [{indices[0]:2d}] {title}")
            print(f"       Исход: {outcome_name} | Shares: {shares:,}")
    
    print("\n" + "=" * 70)
    return indexed


def expand_selection_by_market(indexed: Dict[int, Dict], numbers: List[int]) -> List[int]:
    """
    Расширяет выбор - добавляет все позиции того же маркета.
    Если выбрал 80K, автоматически добавит 100K и наоборот.
    """
    # Собираем market_id выбранных позиций
    selected_market_ids = set()
    for n in numbers:
        if n in indexed:
            selected_market_ids.add(indexed[n]["market_id"])
    
    # Находим все позиции с этими market_id
    expanded = []
    for n, info in indexed.items():
        if info["market_id"] in selected_market_ids:
            if n not in expanded:
                expanded.append(n)
    
    return sorted(expanded)


def get_user_selection(indexed: Dict[int, Dict]) -> List[str]:
    """Запрашивает выбор у пользователя."""
    print("\n📝 ВЫБОР МАРКЕТОВ:")
    print("   Введите номера через запятую (1,3,5) или 'all' для всех")
    print("   💡 Парные позиции (YES/NO) добавляются автоматически!")
    print("   Введите 'q' для выхода без сохранения")
    print("-" * 70)
    
    while True:
        try:
            choice = input("\n   Ваш выбор: ").strip().lower()
            
            if choice == 'q':
                return []
            
            if choice == 'all':
                return [info["unique_key"] for info in indexed.values()]
            
            # Парсим номера
            numbers = [int(x.strip()) for x in choice.split(",")]
            
            # Проверяем валидность
            invalid = [n for n in numbers if n not in indexed]
            if invalid:
                print(f"   ❌ Неверные номера: {invalid}")
                continue
            
            # Расширяем выбор - добавляем парные позиции
            expanded = expand_selection_by_market(indexed, numbers)
            
            if len(expanded) > len(numbers):
                added = len(expanded) - len(numbers)
                log.info(f"🔗 Добавлено {added} парных позиций")
                print(f"   🔗 Добавлено {added} парных позиций (всего: {len(expanded)})")
            
            selected = [indexed[n]["unique_key"] for n in expanded]
            return selected
            
        except ValueError:
            print("   ❌ Неверный формат. Пример: 1,3,5")


def select_markets(
    positions: List[Dict], 
    force_reselect: bool = False,
    auto_confirm: bool = False
) -> List[Dict]:
    """
    Основная функция выбора маркетов.
    
    Args:
        positions: Список позиций пользователя
        force_reselect: Принудительный перевыбор
        auto_confirm: Автоматическое подтверждение без input()
        
    Returns:
        Список выбранных позиций с полной информацией
    """
    # Проверяем сохранённый выбор
    saved = load_selection()
    saved_keys = saved.get("markets", [])
    
    # Создаём маппинг текущих позиций
    current_map = {}
    for pos in positions:
        market = pos.get("market", {})
        outcome = pos.get("outcome", {})
        market_id = market.get("id")
        token_id = outcome.get("onChainId", "")
        key = generate_unique_key(market_id, token_id)
        current_map[key] = pos
    
    # Если есть сохранённый выбор и не требуется перевыбор
    if saved_keys and not force_reselect:
        # Фильтруем только существующие позиции
        valid_keys = [k for k in saved_keys if k in current_map]
        
        if valid_keys:
            log.info(f"✅ Используем сохранённый выбор: {len(valid_keys)} маркетов")
            
            print("\n" + "=" * 70)
            print("📋 СОХРАНЁННЫЙ ВЫБОР:")
            print("=" * 70)
            
            for key in valid_keys:
                pos = current_map[key]
                market = pos.get("market", {})
                outcome = pos.get("outcome", {})
                print(f"   ✓ {market.get('title', 'N/A')[:45]} [{outcome.get('name')}]")
            
            print("=" * 70)
            
            # Автоматическое подтверждение
            if auto_confirm:
                log.info("🚀 Автоматический запуск (--noconfirm)")
                return [current_map[k] for k in valid_keys]
            
            print("\n   Нажмите Enter для продолжения или 'r' для перевыбора")
            
            try:
                choice = input("   > ").strip().lower()
                if choice != 'r':
                    return [current_map[k] for k in valid_keys]
            except EOFError:
                # В неинтерактивном режиме просто продолжаем
                return [current_map[k] for k in valid_keys]
    
    # Интерактивный выбор
    if auto_confirm and not saved_keys:
        log.warning("⚠️  Нет сохранённого выбора для --noconfirm")
        return []
    
    indexed = display_positions(positions)
    selected_keys = get_user_selection(indexed)
    
    if not selected_keys:
        log.warning("⚠️  Выбор отменён")
        return []
    
    # Сохраняем выбор
    details = {}
    for key in selected_keys:
        if key in current_map:
            pos = current_map[key]
            market = pos.get("market", {})
            outcome = pos.get("outcome", {})
            details[key] = {
                "title": market.get("title"),
                "outcome": outcome.get("name"),
                "market_id": market.get("id")
            }
    
    save_selection(selected_keys, details)
    
    # Возвращаем полные данные позиций
    return [current_map[k] for k in selected_keys if k in current_map]


def clear_selection() -> None:
    """Очищает сохранённый выбор."""
    if os.path.exists(SELECTION_FILE):
        os.remove(SELECTION_FILE)
        log.info("🗑️  Выбор очищен")


def show_current_selection() -> None:
    """Показывает текущий сохранённый выбор."""
    saved = load_selection()
    
    if not saved.get("markets"):
        print("   Нет сохранённого выбора")
        return
    
    print("\n📋 ТЕКУЩИЙ ВЫБОР:")
    print("-" * 50)
    
    details = saved.get("details", {})
    for key in saved.get("markets", []):
        info = details.get(key, {})
        print(f"   • {info.get('title', key)[:40]} [{info.get('outcome', 'N/A')}]")
    
    print(f"\n   Обновлено: {saved.get('updated_at', 'N/A')}")

