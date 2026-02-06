#!/usr/bin/env python3
"""
==========================================================
🚀 PREDICT.FUN BOT - ГЛАВНОЕ МЕНЮ
==========================================================

Единая точка входа для всех функций бота:
- Просмотр баланса и позиций
- Просмотр активных ордеров
- Анализ стакана
- Liquidity Farming

Запуск: python main.py

==========================================================
"""
import sys
import os

# Добавляем текущую директорию в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config
from logger import setup_logger
from api_client import APIClient
from auth import authenticate

log = setup_logger("Main")

# Цвета для меню
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_banner():
    """Выводит баннер."""
    print(f"""
{Colors.CYAN}{Colors.BOLD}
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║     🎰  P R E D I C T . F U N   B O T  🎰                ║
    ║                                                           ║
    ║         Liquidity Farming & Market Analysis               ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
{Colors.END}""")


def print_menu():
    """Выводит главное меню."""
    from settings import get_setting
    
    # Статус проверки даты и порог в часах
    check_date = get_setting("check_event_date", True)
    min_hours = get_setting("min_hours_before_event", 24)
    date_status = f"{Colors.GREEN}ВКЛ{Colors.END}" if check_date else f"{Colors.RED}ВЫКЛ{Colors.END}"
    hours_str = f"{int(min_hours)} ч" if min_hours == int(min_hours) else f"{min_hours} ч"
    
    # Позиция в стакане
    safe_pos = get_setting("safe_position", 3)
    
    # Диапазон цен
    min_price = get_setting("min_price", 10)
    max_price = get_setting("max_price", 90)
    
    # Интервал проверки
    check_interval = get_setting("check_interval", 10)
    
    print(f"""
{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}
{Colors.YELLOW}                      📋 ГЛАВНОЕ МЕНЮ{Colors.END}
{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}

  {Colors.GREEN}[1]{Colors.END}  💰 Баланс аккаунта
  {Colors.GREEN}[2]{Colors.END}  📊 Мои позиции
  {Colors.GREEN}[3]{Colors.END}  📋 Мои активные ордера
  {Colors.GREEN}[4]{Colors.END}  📈 Анализ стакана (выбор маркета)
  
{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}
{Colors.CYAN}                    🚜 LIQUIDITY FARMING{Colors.END}
{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}

  {Colors.GREEN}[5]{Colors.END}  🎯 Выбрать маркеты для фарминга
  {Colors.GREEN}[6]{Colors.END}  ▶️  Запустить фарминг
  {Colors.GREEN}[7]{Colors.END}  👁️  Показать текущий выбор
  {Colors.GREEN}[8]{Colors.END}  🗑️  Очистить выбор маркетов

{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}
{Colors.CYAN}                       ⚙️  НАСТРОЙКИ{Colors.END}
{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}

  {Colors.GREEN}[9]{Colors.END}  📅 Проверка до конца события: [{date_status}] за [{Colors.CYAN}{hours_str}{Colors.END}]
  {Colors.GREEN}[D]{Colors.END}  ⏰ Часов до конца события (отмена ордеров): [{Colors.CYAN}{hours_str}{Colors.END}]
  {Colors.GREEN}[I]{Colors.END}  ⏱️  Интервал проверки: [{Colors.CYAN}{check_interval} сек{Colors.END}]
  {Colors.GREEN}[P]{Colors.END}  📊 Позиция в стакане: [{Colors.CYAN}{safe_pos}-е место{Colors.END}]
  {Colors.GREEN}[R]{Colors.END}  💰 Диапазон цен: [{Colors.CYAN}0.{min_price:02d} - 0.{max_price:02d}{Colors.END}]
  {Colors.GREEN}[T]{Colors.END}  📱 Telegram уведомления
  {Colors.GREEN}[S]{Colors.END}  ⚙️  Все настройки

{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}

  {Colors.RED}[0]{Colors.END}  ❌ Выход
  
{Colors.BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.END}
""")


def show_balance(client):
    """Показывает баланс."""
    from get_balance import get_balance
    get_balance(client)  # Вывод встроен в функцию


def show_positions(client):
    """Показывает позиции."""
    from get_positions import get_positions
    positions = get_positions(client)
    
    # Красивый вывод
    print(f"\n{Colors.BOLD}{'=' * 60}{Colors.END}")
    print(f"{Colors.CYAN}📊 МОИ ПОЗИЦИИ ({len(positions)} шт.){Colors.END}")
    print(f"{Colors.BOLD}{'=' * 60}{Colors.END}\n")
    
    for pos in positions:
        market = pos.get("market", {})
        outcome = pos.get("outcome", {})
        shares = int(int(pos.get("amount", 0)) / 1e18)
        value = float(pos.get("valueUsd", 0))
        
        print(f"  {Colors.GREEN}•{Colors.END} {market.get('title', 'N/A')[:45]}")
        print(f"    Исход: {outcome.get('name')} | Shares: {shares:,} | Value: ${value:.2f}")
        print()
    
    return positions


def show_orders(client):
    """Показывает активные ордера."""
    from get_orders import get_orders
    orders = get_orders(client)
    
    print(f"\n{Colors.BOLD}{'=' * 60}{Colors.END}")
    print(f"{Colors.CYAN}📋 МОИ ОРДЕРА ({len(orders)} шт.){Colors.END}")
    print(f"{Colors.BOLD}{'=' * 60}{Colors.END}\n")
    
    if not orders:
        print(f"  {Colors.YELLOW}Нет активных ордеров{Colors.END}")
        return
    
    for order in orders:
        order_id = order.get("id")
        status = order.get("status")
        inner = order.get("order", {})
        maker = int(inner.get("makerAmount", 0)) / 1e18
        taker = int(inner.get("takerAmount", 0)) / 1e18
        price = taker / maker if maker > 0 else 0
        
        print(f"  {Colors.GREEN}•{Colors.END} ID: {order_id}")
        print(f"    Status: {status} | Price: {price:.2f} | Shares: {maker:,.0f}")
        print()


def analyze_orderbook(client, positions):
    """Анализ стакана для выбранного маркета."""
    from market_selector import display_positions as show_pos_list
    from position_monitor import get_orderbook, get_safe_sell_price
    
    if not positions:
        positions = show_positions(client)
    
    indexed = show_pos_list(positions)
    
    print(f"\n{Colors.YELLOW}Введите номер позиции для анализа стакана:{Colors.END}")
    try:
        choice = input("   > ").strip()
        num = int(choice)
        
        if num not in indexed:
            print(f"{Colors.RED}❌ Неверный номер{Colors.END}")
            return
        
        info = indexed[num]
        market = info["market"]
        outcome = info["outcome"]
        market_id = market.get("id")
        
        print(f"\n{Colors.CYAN}📊 Стакан: {market.get('title')} [{outcome.get('name')}]{Colors.END}")
        print("=" * 60)
        
        orderbook = get_orderbook(market_id)
        
        asks = orderbook.get("asks", [])
        bids = orderbook.get("bids", [])
        
        print(f"\n{Colors.RED}ASKS (Продажа):{Colors.END}")
        for i, ask in enumerate(asks[:10], 1):
            print(f"   {i:2d}. {ask[0]:.2f} x {ask[1]:>12,.0f}")
        
        print(f"\n{Colors.GREEN}BIDS (Покупка):{Colors.END}")
        for i, bid in enumerate(bids[:10], 1):
            print(f"   {i:2d}. {bid[0]:.2f} x {bid[1]:>12,.0f}")
        
        if asks:
            safe_price = get_safe_sell_price(orderbook)
            print(f"\n{Colors.YELLOW}🎯 Безопасная цена для SELL: 0.{safe_price:02d}{Colors.END}")
        
    except (ValueError, EOFError):
        print(f"{Colors.RED}❌ Отменено{Colors.END}")


def select_markets_menu(client):
    """Выбор маркетов для фарминга."""
    from get_positions import get_positions
    from market_selector import display_positions, save_selection
    
    positions = get_positions(client)
    indexed = display_positions(positions)
    
    print(f"\n{Colors.YELLOW}📝 ВЫБОР МАРКЕТОВ ДЛЯ ФАРМИНГА:{Colors.END}")
    print("   Введите номера через запятую (1,3,5) или 'all' для всех")
    print("   Введите 'q' для отмены")
    print("-" * 60)
    
    try:
        choice = input("\n   Ваш выбор: ").strip().lower()
        
        if choice == 'q':
            print(f"{Colors.YELLOW}⚠️ Отменено{Colors.END}")
            return
        
        if choice == 'all':
            selected_keys = [info["unique_key"] for info in indexed.values()]
        else:
            numbers = [int(x.strip()) for x in choice.split(",")]
            invalid = [n for n in numbers if n not in indexed]
            if invalid:
                print(f"{Colors.RED}❌ Неверные номера: {invalid}{Colors.END}")
                return
            selected_keys = [indexed[n]["unique_key"] for n in numbers]
        
        # Сохраняем
        details = {}
        for key in selected_keys:
            for info in indexed.values():
                if info["unique_key"] == key:
                    details[key] = {
                        "title": info["market"].get("title"),
                        "outcome": info["outcome"].get("name"),
                        "market_id": info["market"].get("id")
                    }
        
        save_selection(selected_keys, details)
        print(f"\n{Colors.GREEN}✅ Выбрано {len(selected_keys)} маркетов!{Colors.END}")
        
    except (ValueError, EOFError):
        print(f"{Colors.RED}❌ Ошибка ввода{Colors.END}")


def run_farming():
    """Запускает фарминг."""
    from liquidity_farmer import LiquidityFarmer
    
    print(f"\n{Colors.CYAN}🚜 Запуск Liquidity Farmer...{Colors.END}\n")
    
    farmer = LiquidityFarmer()
    farmer.run(auto_confirm=True)


def show_selection():
    """Показывает текущий выбор маркетов."""
    from market_selector import show_current_selection
    show_current_selection()


def clear_selection():
    """Очищает выбор маркетов."""
    from market_selector import clear_selection as clear_sel
    clear_sel()
    print(f"{Colors.GREEN}✅ Выбор очищен{Colors.END}")


def set_safe_position():
    """Настройка позиции в стакане (за каким ордером прятаться)."""
    from settings import get_setting, set_setting
    
    current = get_setting("safe_position", 3)
    
    print(f"\n{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"{Colors.CYAN}📊 НАСТРОЙКА ПОЗИЦИИ В СТАКАНЕ{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"""
   Позиция определяет за каким по счёту ордером
   от лучшей цены будут прятаться ваши ордера.
   
   Чем больше число - тем дальше от исполнения,
   но меньше шанс получить награду за ликвидность.
   
   {Colors.YELLOW}Текущее значение: {current}-е место от топа{Colors.END}
   
   Рекомендуемые значения:
     2 - агрессивно (ближе к исполнению)
     3 - стандартно (баланс)
     4 - консервативно
     5 - очень безопасно (далеко от исполнения)
""")
    
    try:
        choice = input(f"   {Colors.CYAN}Введите позицию (2-10) или Enter для отмены:{Colors.END} ").strip()
        
        if not choice:
            print(f"{Colors.YELLOW}⚠️  Отменено{Colors.END}")
            return
        
        new_pos = int(choice)
        
        if new_pos < 2 or new_pos > 10:
            print(f"{Colors.RED}❌ Позиция должна быть от 2 до 10{Colors.END}")
            return
        
        set_setting("safe_position", new_pos)
        print(f"\n{Colors.GREEN}✅ Позиция изменена: {new_pos}-е место{Colors.END}")
        
        if new_pos <= 2:
            print(f"{Colors.YELLOW}⚠️  Внимание: агрессивная позиция увеличивает риск исполнения!{Colors.END}")
        
    except ValueError:
        print(f"{Colors.RED}❌ Введите число от 2 до 10{Colors.END}")
    except EOFError:
        pass


def setup_telegram():
    """Настройка Telegram уведомлений."""
    from telegram_notifier import (
        test_connection, get_chat_id, set_credentials, notify,
        TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    )
    
    print(f"\n{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"{Colors.CYAN}📱 НАСТРОЙКА TELEGRAM УВЕДОМЛЕНИЙ{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 50}{Colors.END}")
    
    # Текущий статус
    token_status = f"{Colors.GREEN}✅{Colors.END}" if TELEGRAM_BOT_TOKEN else f"{Colors.RED}❌{Colors.END}"
    chat_status = f"{Colors.GREEN}✅{Colors.END}" if TELEGRAM_CHAT_ID else f"{Colors.RED}❌{Colors.END}"
    
    print(f"""
   {Colors.YELLOW}Текущий статус:{Colors.END}
   • Bot Token: {token_status} {'установлен' if TELEGRAM_BOT_TOKEN else 'не установлен'}
   • Chat ID:   {chat_status} {TELEGRAM_CHAT_ID if TELEGRAM_CHAT_ID else 'не установлен'}
    """)
    
    print(f"""
   {Colors.CYAN}Доступные действия:{Colors.END}
   [1] 🧪 Тест соединения
   [2] 🔍 Получить chat_id (напиши боту в Telegram сначала)
   [3] ✉️  Отправить тестовое сообщение
   [4] ⬅️  Назад
    """)
    
    try:
        choice = input(f"   {Colors.CYAN}Выберите действие:{Colors.END} ").strip()
        
        if choice == "1":
            print(f"\n{Colors.YELLOW}🔍 Проверка подключения к боту...{Colors.END}")
            if test_connection():
                print(f"{Colors.GREEN}✅ Бот доступен!{Colors.END}")
            else:
                print(f"{Colors.RED}❌ Бот недоступен. Проверь токен.{Colors.END}")
        
        elif choice == "2":
            print(f"\n{Colors.YELLOW}🔍 Поиск chat_id...{Colors.END}")
            print(f"   Убедись что написал боту в Telegram!")
            chat_id = get_chat_id()
            if chat_id:
                print(f"\n{Colors.GREEN}✅ Найден chat_id: {chat_id}{Colors.END}")
                print(f"   Добавь в .env: TELEGRAM_CHAT_ID={chat_id}")
                set_credentials(TELEGRAM_BOT_TOKEN, chat_id)
            else:
                print(f"\n{Colors.RED}❌ Chat ID не найден.{Colors.END}")
                print(f"   Напиши боту любое сообщение и попробуй снова.")
        
        elif choice == "3":
            if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
                print(f"{Colors.RED}❌ Сначала настрой токен и chat_id{Colors.END}")
                return
            
            print(f"\n{Colors.YELLOW}📤 Отправка тестового сообщения...{Colors.END}")
            if notify("🧪 Тестовое сообщение из меню настроек!"):
                print(f"{Colors.GREEN}✅ Сообщение отправлено! Проверь Telegram.{Colors.END}")
            else:
                print(f"{Colors.RED}❌ Ошибка отправки{Colors.END}")
        
        elif choice == "4":
            return
        
        else:
            print(f"{Colors.RED}❌ Неверный выбор{Colors.END}")
    
    except (ValueError, EOFError):
        pass


def set_min_hours_before_event():
    """Настройка: за сколько часов до конца события отменять ордера."""
    from settings import get_setting, set_setting
    
    current = get_setting("min_hours_before_event", 24)
    current_str = str(int(current)) if current == int(current) else str(current)
    
    print(f"\n{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"{Colors.CYAN}⏰ ЧАСОВ ДО КОНЦА СОБЫТИЯ{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"""
   Ордера отменяются, когда до конца события
   остаётся меньше заданного времени.
   
   {Colors.YELLOW}Текущее значение: {current_str} ч{Colors.END}
   
   Примеры:
     1   - отмена за 1 час до конца
     6   - за 6 часов
     24  - за 1 день (стандарт)
     48  - за 2 дня
   
   Дробные значения можно (например 0.5 = 30 мин).
""")
    
    try:
        inp = input(f"   {Colors.CYAN}Часов (0.5-720, текущее {current_str}) или Enter:{Colors.END} ").strip().replace(",", ".")
        if inp:
            val = float(inp)
            if val < 0.5 or val > 720:
                print(f"{Colors.RED}❌ Введите от 0.5 до 720 часов{Colors.END}")
                return
            set_setting("min_hours_before_event", val)
            disp = str(int(val)) if val == int(val) else str(val)
            print(f"\n{Colors.GREEN}✅ Ордера будут отменяться за {disp} ч до конца события{Colors.END}")
    except ValueError:
        print(f"{Colors.RED}❌ Введите число{Colors.END}")
    except EOFError:
        pass


def set_check_interval():
    """Настройка интервала проверки ордеров."""
    from settings import get_setting, set_setting
    
    current_interval = get_setting("check_interval", 10)
    # Показываем как целое, если целое
    current_str = str(current_interval) if isinstance(current_interval, float) and current_interval != int(current_interval) else str(int(current_interval))
    
    print(f"\n{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"{Colors.CYAN}⏱️  НАСТРОЙКА ИНТЕРВАЛА ПРОВЕРКИ{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"""
   Интервал определяет как часто бот проверяет
   позиции ордеров в стакане и переставляет их.
   
   {Colors.YELLOW}Текущий интервал: {current_str} сек{Colors.END}
   
   Рекомендации (лимит API 240 запросов/мин):
     0.5 сек  - 2 проверки/сек (для 2 ордеров)
     0.75 сек - ~1.3 проверки/сек (для 3 ордеров)
     1-2 сек  - Почти реальное время
     3-5 сек  - Быстрое обновление
     10 сек   - Стандарт (по умолчанию)
     15-30 сек - Медленнее
   
   {Colors.CYAN}⚠️  Минимум: 0.5 сек (2 проверки в секунду){Colors.END}
   {Colors.CYAN}⚠️  При 2-3 ордерах 0.5 сек укладывается в лимит API{Colors.END}
""")
    
    try:
        interval_input = input(f"   {Colors.CYAN}Новый интервал (0.5-60, текущий {current_str}) или Enter:{Colors.END} ").strip().replace(",", ".")
        
        if interval_input:
            new_interval = float(interval_input)
            if new_interval < 0.5 or new_interval > 60:
                print(f"{Colors.RED}❌ Интервал должен быть от 0.5 до 60 секунд{Colors.END}")
                return
            
            set_setting("check_interval", new_interval)
            disp = str(new_interval) if new_interval != int(new_interval) else str(int(new_interval))
            print(f"\n{Colors.GREEN}✅ Интервал изменён: {disp} сек{Colors.END}")
            
            if new_interval < 1:
                print(f"{Colors.YELLOW}💡 При 2 ордерах 0.5 сек = 240 запросов/мин (в лимите). При 3+ ордерах возможны 429.{Colors.END}")
            elif new_interval < 3:
                print(f"{Colors.YELLOW}⚠️  Быстрый интервал — следи за количеством ордеров (лимит 240 RPM).{Colors.END}")
            elif new_interval > 15:
                print(f"{Colors.YELLOW}⚠️  Медленный интервал может пропустить быстрые движения цены!{Colors.END}")
        
    except ValueError:
        print(f"{Colors.RED}❌ Введите число (например 0.5 или 2){Colors.END}")
    except EOFError:
        pass


def set_price_range():
    """Настройка диапазона цен для торговли."""
    from settings import get_setting, set_setting
    
    min_price = get_setting("min_price", 10)
    max_price = get_setting("max_price", 90)
    
    print(f"\n{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"{Colors.CYAN}💰 НАСТРОЙКА ДИАПАЗОНА ЦЕН{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 50}{Colors.END}")
    print(f"""
   Диапазон цен определяет когда ордера будут 
   автоматически отменяться для безопасности.
   
   При достижении границ (min или max) ордера
   закрываются чтобы избежать исполнения.
   
   {Colors.YELLOW}Текущий диапазон: 0.{min_price:02d} - 0.{max_price:02d}{Colors.END}
   
   Примеры:
     0.05 - 0.95  (широкий диапазон, больше риска)
     0.10 - 0.90  (стандартный)
     0.15 - 0.85  (консервативный)
     0.20 - 0.80  (очень безопасный)
""")
    
    try:
        # Минимальная цена
        min_input = input(f"   {Colors.CYAN}Минимальная цена (5-40, текущая {min_price}) или Enter:{Colors.END} ").strip()
        
        if min_input:
            new_min = int(min_input)
            if new_min < 5 or new_min > 40:
                print(f"{Colors.RED}❌ Мин. цена должна быть от 5 до 40{Colors.END}")
                return
            min_price = new_min
        
        # Максимальная цена
        max_input = input(f"   {Colors.CYAN}Максимальная цена (60-95, текущая {max_price}) или Enter:{Colors.END} ").strip()
        
        if max_input:
            new_max = int(max_input)
            if new_max < 60 or new_max > 95:
                print(f"{Colors.RED}❌ Макс. цена должна быть от 60 до 95{Colors.END}")
                return
            max_price = new_max
        
        # Проверяем что min < max
        if min_price >= max_price:
            print(f"{Colors.RED}❌ Мин. цена должна быть меньше макс.{Colors.END}")
            return
        
        set_setting("min_price", min_price)
        set_setting("max_price", max_price)
        
        print(f"\n{Colors.GREEN}✅ Диапазон изменён: 0.{min_price:02d} - 0.{max_price:02d}{Colors.END}")
        
        if min_price < 10 or max_price > 90:
            print(f"{Colors.YELLOW}⚠️  Внимание: широкий диапазон увеличивает риск!{Colors.END}")
        
    except ValueError:
        print(f"{Colors.RED}❌ Введите числа{Colors.END}")
    except EOFError:
        pass


def main():
    """Главная функция."""
    print_banner()
    
    # Проверяем конфигурацию
    if not config.PRIVATE_KEY or not config.API_KEY:
        print(f"{Colors.RED}❌ Ошибка: Не настроены PREDICT_PRIVATE_KEY или PREDICT_API_KEY в .env{Colors.END}")
        return
    
    # Инициализация
    client = APIClient()
    
    print(f"{Colors.YELLOW}🔐 Авторизация...{Colors.END}")
    authenticate(client)
    print(f"{Colors.GREEN}✅ Авторизация успешна!{Colors.END}")
    
    positions = None
    
    while True:
        print_menu()
        
        try:
            choice = input(f"   {Colors.CYAN}Выберите действие:{Colors.END} ").strip()
            
            if choice == "0":
                print(f"\n{Colors.YELLOW}👋 До встречи!{Colors.END}\n")
                break
            
            elif choice == "1":
                show_balance(client)
            
            elif choice == "2":
                positions = show_positions(client)
            
            elif choice == "3":
                show_orders(client)
            
            elif choice == "4":
                analyze_orderbook(client, positions)
            
            elif choice == "5":
                select_markets_menu(client)
            
            elif choice == "6":
                run_farming()
            
            elif choice == "7":
                show_selection()
            
            elif choice == "8":
                clear_selection()
            
            elif choice == "9":
                # Переключение проверки даты
                from settings import toggle_setting, get_setting
                new_value = toggle_setting("check_event_date")
                status = f"{Colors.GREEN}ВКЛЮЧЕНА{Colors.END}" if new_value else f"{Colors.RED}ВЫКЛЮЧЕНА{Colors.END}"
                print(f"\n📅 Проверка до конца события: {status}")
                if not new_value:
                    print(f"{Colors.YELLOW}⚠️  Ордера НЕ будут отменяться перед закрытием события!{Colors.END}")
            
            elif choice.lower() == "d":
                set_min_hours_before_event()
            
            elif choice.lower() == "p":
                # Настройка позиции в стакане
                set_safe_position()
            
            elif choice.lower() == "i":
                # Настройка интервала проверки
                set_check_interval()
            
            elif choice.lower() == "r":
                # Настройка диапазона цен
                set_price_range()
            
            elif choice.lower() == "t":
                # Настройка Telegram
                setup_telegram()
            
            elif choice.lower() == "s":
                # Показать все настройки
                from settings import display_settings
                display_settings()
            
            else:
                print(f"{Colors.RED}❌ Неверный выбор{Colors.END}")
            
            input(f"\n{Colors.CYAN}Нажмите Enter для продолжения...{Colors.END}")
            
        except KeyboardInterrupt:
            print(f"\n\n{Colors.YELLOW}👋 Выход...{Colors.END}\n")
            break
        except EOFError:
            break


# ==========================================================
# CLI режим для неинтерактивного использования
# ==========================================================
if __name__ == "__main__":
    if len(sys.argv) > 1:
        # CLI режим
        cmd = sys.argv[1]
        
        if cmd == "--help" or cmd == "-h":
            print("""
🚀 PREDICT.FUN BOT

Использование:
  python main.py              - Интерактивное меню
  python main.py balance      - Показать баланс
  python main.py positions    - Показать позиции
  python main.py orders       - Показать ордера
  python main.py farm         - Запустить фарминг
  python main.py select       - Показать выбор маркетов
  python main.py set 1,3,5    - Выбрать маркеты
  python main.py clear        - Очистить выбор
""")
        else:
            client = APIClient()
            authenticate(client)
            
            if cmd == "balance":
                show_balance(client)
            elif cmd == "positions":
                show_positions(client)
            elif cmd == "orders":
                show_orders(client)
            elif cmd == "farm":
                run_farming()
            elif cmd == "select":
                show_selection()
            elif cmd == "clear":
                clear_selection()
            elif cmd == "set" and len(sys.argv) > 2:
                # Выбор маркетов
                from get_positions import get_positions
                from market_selector import display_positions, save_selection
                
                positions = get_positions(client)
                indexed = display_positions(positions)
                
                selection = sys.argv[2]
                if selection.lower() == "all":
                    selected_keys = [info["unique_key"] for info in indexed.values()]
                else:
                    numbers = [int(x.strip()) for x in selection.split(",")]
                    selected_keys = [indexed[n]["unique_key"] for n in numbers if n in indexed]
                
                details = {}
                for key in selected_keys:
                    for info in indexed.values():
                        if info["unique_key"] == key:
                            details[key] = {
                                "title": info["market"].get("title"),
                                "outcome": info["outcome"].get("name"),
                                "market_id": info["market"].get("id")
                            }
                
                save_selection(selected_keys, details)
                print(f"\n✅ Выбрано {len(selected_keys)} маркетов")
            else:
                print(f"❌ Неизвестная команда: {cmd}")
                print("   Используйте --help для справки")
    else:
        # Интерактивный режим
        main()
