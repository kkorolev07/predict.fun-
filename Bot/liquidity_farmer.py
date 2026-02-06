"""
==========================================================
LIQUIDITY FARMER - ФАРМИНГ ЛИКВИДНОСТИ PREDICT.FUN
==========================================================

Стратегия: Держать позиции в стакане как лимитки на продажу,
но так чтобы они никогда не исполнились.

Алгоритм:
1. Получить все позиции
2. Выбрать маркеты для фарминга (сохраняется)
3. Для каждой: выставить SELL на 3-м месте от лучшего ask
4. Каждые 10 сек проверять позицию в стакане
5. Если ордер на 1-2 месте - переставить назад
6. За 1 день до события - отменить все ордера

ИСПРАВЛЕНИЯ:
- Удалены неиспользуемые импорты (datetime, timezone)
- Добавлен метод refresh_builder для обновления после JWT refresh
- Используется is_no_token из utils
- Используется generate_unique_key из utils

==========================================================
"""
import sys
import predict_sdk
from typing import Dict, Any, List

from config import config
from logger import setup_logger
from api_client import APIClient
from auth import authenticate
from get_positions import get_positions
from get_event_dates import get_event_dates
from order_manager import create_sell_order, cancel_orders
from market_selector import select_markets, clear_selection, show_current_selection
from position_monitor import (
    get_orderbook, get_safe_sell_price, is_price_safe
)
from utils import is_no_token, generate_unique_key

log = setup_logger("Farmer")


class LiquidityFarmer:
    """Основной класс для фарминга ликвидности."""
    
    def __init__(self):
        self.client = APIClient()
        self.builder = None
        self.active_orders: Dict[str, Dict] = {}  # unique_key -> order_info
        
    def setup(self):
        """Инициализация и аутентификация."""
        log.info("=" * 60)
        log.info("🚜 LIQUIDITY FARMER v1.1")
        log.info("=" * 60)
        
        authenticate(self.client)
        
        # Создаём OrderBuilder
        self._create_builder()
        log.info("✅ OrderBuilder готов")
    
    def _create_builder(self):
        """Создаёт OrderBuilder с текущими настройками."""
        private_key = config.PRIVATE_KEY
        if not private_key.startswith("0x"):
            private_key = "0x" + private_key
        
        self.builder = predict_sdk.OrderBuilder.make(
            chain_id=config.CHAIN_ID,  # Берём из конфига
            signer=private_key,
            options=predict_sdk.OrderBuilderOptions(
                precision=2,
                predict_account=config.PREDICT_ACCOUNT
            )
        )
    
    def refresh_builder(self):
        """
        Пересоздаёт OrderBuilder после обновления JWT.
        
        Вызывается из farmer_loop после refresh_jwt().
        """
        log.debug("🔄 Обновление OrderBuilder...")
        self._create_builder()
        log.debug("✅ OrderBuilder обновлён")
    
    def run(self, force_reselect: bool = False, auto_confirm: bool = False):
        """
        Запускает фарминг.
        
        Args:
            force_reselect: Принудительный перевыбор маркетов
            auto_confirm: Автоматическое подтверждение без input()
        """
        from farmer_loop import place_initial_orders, run_farmer_loop
        from order_recovery import recover_orders, display_recovered_orders
        
        self.setup()
        
        # Получаем все позиции
        all_positions = get_positions(self.client)
        
        if not all_positions:
            log.warning("⚠️  Нет позиций в кошельке!")
            return
        
        # Загружаем выбранные маркеты или выбираем новые
        selected = select_markets(all_positions, force_reselect, auto_confirm)
        
        if not selected:
            log.warning("⚠️  Маркеты не выбраны!")
            return
        
        # Создаём набор ключей выбранных позиций
        selected_keys = set()
        for pos in selected:
            market = pos.get("market", {})
            outcome = pos.get("outcome", {})
            market_id = market.get("id")
            token_id = outcome.get("onChainId", "")
            unique_key = generate_unique_key(market_id, token_id)
            selected_keys.add(unique_key)
        
        log.info(f"📋 Выбрано позиций: {len(selected_keys)}")
        
        # Проверяем существующие ордера
        all_recovered, _ = recover_orders(
            self.client, 
            all_positions
        )
        
        # Фильтруем: оставляем только ордера для ВЫБРАННЫХ маркетов
        recovered_orders: Dict[str, Dict] = {}
        skipped_orders: List[Dict] = []
        
        for key, order_info in all_recovered.items():
            if key in selected_keys:
                recovered_orders[key] = order_info
            else:
                skipped_orders.append(order_info)
        
        active_orders: Dict[str, Dict] = {}
        
        if recovered_orders:
            log.info(f"✅ Восстановлено ордеров (из выбранных): {len(recovered_orders)}")
            display_recovered_orders(recovered_orders)
            active_orders = dict(recovered_orders)
        
        if skipped_orders:
            log.info(f"⏭️  Пропущено ордеров (не в выбранных): {len(skipped_orders)}")
            for order in skipped_orders:
                title = order.get("market", {}).get("title", "Unknown")[:30]
                outcome_name = order.get("outcome", {}).get("name", "N/A")
                log.debug(f"   - {title} [{outcome_name}]")
        
        # Определяем какие выбранные маркеты НЕ имеют ордеров
        recovered_keys = set(active_orders.keys())
        
        # Фильтруем позиции: только выбранные и без существующих ордеров
        positions_without_orders: List[Dict] = []
        
        for pos in selected:
            market = pos.get("market", {})
            outcome = pos.get("outcome", {})
            market_id = market.get("id")
            token_id = outcome.get("onChainId", "")
            unique_key = generate_unique_key(market_id, token_id)
            
            if unique_key not in recovered_keys:
                positions_without_orders.append(pos)
                log.debug(f"📝 Нужен новый ордер: {market.get('title')[:30]} [{outcome.get('name')}]")
        
        # Создаём ордера для позиций без ордеров
        if positions_without_orders:
            log.info(f"\n📝 Создание ордеров для {len(positions_without_orders)} позиций без ордеров...")
            
            # Фильтруем по критериям
            eligible = self._filter_eligible(positions_without_orders)
            
            if eligible:
                new_orders = place_initial_orders(self, eligible)
                active_orders.update(new_orders)
                log.info(f"✅ Создано новых ордеров: {len(new_orders)}")
            else:
                log.warning("⚠️  Нет подходящих маркетов для новых ордеров")
        else:
            log.info("ℹ️  Все выбранные позиции уже имеют ордера")
        
        if not active_orders:
            log.warning("⚠️  Нет ордеров для управления!")
            return
        
        # Запускаем цикл мониторинга
        run_farmer_loop(self, active_orders)
    
    def _filter_eligible(self, positions: List[Dict]) -> List[Dict]:
        """
        Фильтрует позиции по критериям.
        
        Args:
            positions: Список позиций для фильтрации
            
        Returns:
            Список подходящих позиций с дополнительными данными
        """
        eligible: List[Dict] = []
        
        for pos in positions:
            market = pos.get("market", {})
            outcome = pos.get("outcome", {})
            market_id = market.get("id")
            
            # Определяем тип токена (YES/NO)
            is_no = is_no_token(outcome)
            
            # Получаем даты события
            try:
                dates = get_event_dates(self.client, market)
            except Exception as e:
                log.warning(f"⚠️  Ошибка получения дат: {e}")
                dates = {}
            
            # Получаем orderbook
            orderbook = get_orderbook(market_id)
            
            # Для YES смотрим asks, для NO смотрим bids (инвертированные)
            if is_no:
                bids = orderbook.get("bids", [])
                if not bids:
                    log.warning(f"⏭️  {market.get('title')[:30]} [NO]: пустой стакан bids")
                    continue
                # Для NO: цена = 100 - bid_price
                yes_price = int(bids[0][0] * 100)
                current_price = 100 - yes_price
            else:
                asks = orderbook.get("asks", [])
                if not asks:
                    log.warning(f"⏭️  {market.get('title')[:30]} [YES]: пустой стакан asks")
                    continue
                current_price = int(asks[0][0] * 100)
            
            # Проверяем цену
            if not is_price_safe(current_price):
                log.warning(f"⏭️  {market.get('title')[:30]}: цена {current_price/100:.2f} вне диапазона")
                continue
            
            eligible.append({
                "position": pos,
                "market": market,
                "outcome": outcome,
                "orderbook": orderbook,
                "dates": dates
            })
        
        return eligible


# ==========================================================
# ЗАПУСК
# ==========================================================
if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("🚜 LIQUIDITY FARMER - PREDICT.FUN")
    print("=" * 70)
    print("\nКоманды:")
    print("  python liquidity_farmer.py                   - Запуск (интерактивно)")
    print("  python liquidity_farmer.py --noconfirm       - Запуск без подтверждения")
    print("  python liquidity_farmer.py --select          - Интерактивный перевыбор")
    print("  python liquidity_farmer.py --set 1,3,5       - Выбрать по номерам")
    print("  python liquidity_farmer.py --set all         - Выбрать все")
    print("  python liquidity_farmer.py --clear           - Очистить выбор")
    print("  python liquidity_farmer.py --show            - Показать выбор")
    print("  python liquidity_farmer.py --list            - Список позиций")
    print("=" * 70)
    
    farmer = LiquidityFarmer()
    auto_confirm = "--noconfirm" in sys.argv or "-y" in sys.argv
    
    if "--clear" in sys.argv:
        clear_selection()
        print("✅ Выбор очищен")
    elif "--show" in sys.argv:
        farmer.setup()
        show_current_selection()
    elif "--list" in sys.argv:
        # Показать список позиций без запуска
        farmer.setup()
        from market_selector import display_positions
        positions = get_positions(farmer.client)
        display_positions(positions)
    elif "--set" in sys.argv:
        # Неинтерактивный выбор и запуск
        try:
            idx = sys.argv.index("--set")
            selection = sys.argv[idx + 1]
            
            farmer.setup()
            positions = get_positions(farmer.client)
            
            from market_selector import display_positions, save_selection
            indexed = display_positions(positions)
            
            if selection.lower() == "all":
                selected_keys = [info["unique_key"] for info in indexed.values()]
            else:
                numbers = [int(x.strip()) for x in selection.split(",")]
                selected_keys = [indexed[n]["unique_key"] for n in numbers if n in indexed]
            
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
            print(f"\n✅ Выбрано {len(selected_keys)} маркетов")
            
            # Запускаем с auto_confirm
            farmer.run(auto_confirm=True)
        except (IndexError, ValueError) as e:
            print(f"❌ Ошибка: укажите номера через запятую (--set 1,3,5)")
    elif "--select" in sys.argv:
        farmer.run(force_reselect=True)
    else:
        farmer.run(auto_confirm=auto_confirm)
