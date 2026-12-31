# exteraGram plugin: Local Gifts & Money (GRAM) by @ka1zen_official
# Allows sending local star gifts, NFT (unique) gifts, Telegram Premium, and GRAM (Money) transfers in any chat,
# plus displaying and configuring the interactive GRAM Wallet Card in profile with custom balance and address.

from typing import Any, Optional, Dict, List
from base_plugin import BasePlugin, HookResult, HookStrategy, MenuItemData, MenuItemType
from hook_utils import find_class
from android_utils import run_on_ui_thread
from client_utils import get_selected_account, get_last_fragment
from ui.settings import Switch, Header, Divider, Input, Selector

try:
    from java.util import ArrayList
except Exception:
    class ArrayList(list):  # type: ignore
        def add(self, item):
            self.append(item)
        def size(self):
            return len(self)
        def isEmpty(self):
            return len(self) == 0
        def get(self, idx):
            return self[idx]

try:
    from java.lang import Long, Integer, Boolean
except Exception:
    Long = int  # type: ignore
    Integer = int  # type: ignore
    Boolean = bool  # type: ignore

def safe_run_on_ui_thread(func: Any, delay: int = 0):
    try:
        run_on_ui_thread(func, delay)
    except Exception:
        try:
            from org.telegram.messenger import AndroidUtilities
            AndroidUtilities.runOnUIThread(func, delay)
        except Exception:
            try:
                func()
            except Exception:
                pass


def extract_long(val: Any, default: int = 0) -> int:
    if val is None:
        return default
    try:
        if hasattr(val, "longValue"):
            return int(val.longValue())
        return int(val)
    except Exception:
        return default


def extract_bool(val: Any, default: bool = False) -> bool:
    if val is None:
        return default
    try:
        if hasattr(val, "booleanValue"):
            return bool(val.booleanValue())
        return bool(val)
    except Exception:
        return default


def get_java_field(obj: Any, field_name: str, default: Any = None) -> Any:
    if obj is None:
        return default
    try:
        cls = obj.getClass()
        while cls is not None and cls.getName() != "java.lang.Object":
            try:
                field = cls.getDeclaredField(field_name)
                field.setAccessible(True)
                val = field.get(obj)
                if val is not None:
                    return val
            except Exception:
                pass
            cls = cls.getSuperclass()
    except Exception:
        pass
    try:
        return getattr(obj, field_name, default)
    except Exception:
        return default


def invoke_java_method(obj: Any, method_name: str, default: Any = None) -> Any:
    if obj is None:
        return default
    try:
        cls = obj.getClass()
        while cls is not None and cls.getName() != "java.lang.Object":
            try:
                method = cls.getDeclaredMethod(method_name)
                method.setAccessible(True)
                return method.invoke(obj)
            except Exception:
                pass
            cls = cls.getSuperclass()
    except Exception:
        pass
    try:
        m = getattr(obj, method_name, None)
        if callable(m):
            return m()
    except Exception:
        pass
    return default



__id__ = "local_gifts"
__name__ = "Локальные подарки и Деньги (GRAM)"
__description__ = (
    "Позволяет отправлять локальные обычные, NFT подарки, Telegram Premium и переводы GRAM (Деньги) в любых чатах: "
    "подарки и переводы отображаются локально, не требуют звёзд/Fragment/блокчейна. "
    "Полная интеграция GRAM: синхронизация баланса везде (Настройки, Профиль, 3D Карточка, Кошелёк), "
    "кастомизация карточки и держателя, перехват переводов через скрепку 📎 и экран Кошелька."
)
__author__ = "@ka1zen_official"
__version__ = "2.0.0"
__icon__ = "exteraPlugins/1"
__app_version__ = ">=13.0.0"
__sdk_version__ = ">=1.4.0"


class LocalGiftsPlugin(BasePlugin):
    _cached_custom_stars: int = 0
    _stars_cache_valid: bool = False
    _cached_custom_gram: float = 0.498
    _gram_cache_valid: bool = False

    def safe_hook_methods(self, cls: Any, method_name: str, before: Optional[Any] = None, after: Optional[Any] = None):
        """Безопасно регистрирует хуки методов с перехватом любых исключений."""
        if cls is None:
            return None
        try:
            return self.hook_all_methods(cls, method_name, before=before, after=after)
        except Exception as e:
            cls_name = getattr(cls, "__name__", str(cls))
            self.log(f"Safe hook error for '{method_name}' on {cls_name}: {e}")
            return None

    def on_plugin_load(self):
        self._stars_cache_valid = False
        self._gram_cache_valid = False
        self._get_custom_stars()
        self._get_custom_gram_balance()

        # Регистрация хука на отправку сообщений для команд .gift, .nft, .premium и .gram
        try:
            self.add_on_send_message_hook()
        except Exception as e:
            self.log(f"Error adding on_send_message_hook: {e}")

        # Предзагрузка каталога подарков
        def _preload_gifts():
            try:
                from org.telegram.ui.Stars import StarsController
                account = get_selected_account()
                sc = StarsController.getInstance(account)
                if not sc.gifts or sc.gifts.isEmpty():
                    sc.loadStarGifts()
            except Exception as e:
                self.log(f"Preload gifts error: {e}")

        safe_run_on_ui_thread(_preload_gifts)

        # 1. Перехват покупки/отправки подарков и баланса в StarsController
        stars_controller_cls = find_class("org.telegram.ui.Stars.StarsController")
        if stars_controller_cls:
            self.safe_hook_methods(stars_controller_cls, "buyStarGift", before=self.before_buy_star_gift)
            self.safe_hook_methods(stars_controller_cls, "buyResellingGift", before=self.before_buy_reselling_gift)
            self.safe_hook_methods(stars_controller_cls, "getResellingGiftForm", before=self.before_get_reselling_gift_form)
            self.safe_hook_methods(stars_controller_cls, "buyPremiumGift", before=self.before_buy_premium_gift)
            self.safe_hook_methods(stars_controller_cls, "getBalance", before=self.before_get_balance)
            self.safe_hook_methods(stars_controller_cls, "balanceAvailable", before=self.before_balance_available)
            self.log("Hooks on StarsController registered")

        # 2. Перехват действий в шторке уникальных/NFT подарков (StarGiftSheet)
        star_gift_sheet_cls = find_class("org.telegram.ui.Stars.StarGiftSheet")
        if star_gift_sheet_cls:
            self.safe_hook_methods(star_gift_sheet_cls, "performBuyPressed", before=self.before_perform_buy_pressed)
            self.safe_hook_methods(star_gift_sheet_cls, "doTransfer", before=self.before_do_transfer)
            self.log("Hooks on StarGiftSheet registered")

        # 3. Перехват в SendGiftSheet (прямая покупка обычного подарка и Premium)
        send_gift_sheet_cls = find_class("org.telegram.ui.Gifts.SendGiftSheet")
        if send_gift_sheet_cls:
            self.safe_hook_methods(send_gift_sheet_cls, "buyStarGift", before=self.before_send_gift_sheet_buy)
            self.safe_hook_methods(send_gift_sheet_cls, "buyPremiumTier", before=self.before_buy_premium_tier)
            self.log("Hooks on SendGiftSheet registered")

        # 4. Хук MessagesController для инъекции карточки Денег (GRAM) в профиль
        messages_controller_cls = find_class("org.telegram.messenger.MessagesController")
        if messages_controller_cls:
            self.safe_hook_methods(messages_controller_cls, "getUserFull", after=self.after_get_user_full)
            self.log("Hook on MessagesController.getUserFull registered")

        # 5. Хуки GramWallet для полной синхронизации кошелька, баланса и переводов
        gram_wallet_cls = find_class("org.telegram.ui.Wallet.GramWallet")
        if gram_wallet_cls:
            self.safe_hook_methods(gram_wallet_cls, "getBalance", before=self.before_gram_wallet_get_balance)
            self.safe_hook_methods(gram_wallet_cls, "getAddress", before=self.before_gram_wallet_get_address)
            self.safe_hook_methods(gram_wallet_cls, "isReady", before=self.before_gram_wallet_is_ready)
            self.safe_hook_methods(gram_wallet_cls, "canSend", before=self.before_gram_wallet_can_send)
            self.safe_hook_methods(gram_wallet_cls, "cantAccessWallet", before=self.before_gram_wallet_cant_access)
            self.safe_hook_methods(gram_wallet_cls, "formatGrams", before=self.before_gram_wallet_format_grams)
            self.safe_hook_methods(gram_wallet_cls, "formatCurrency", before=self.before_gram_wallet_format_currency)
            self.safe_hook_methods(gram_wallet_cls, "makeSureSecretPhraseBackedUpLocally", before=self.before_gram_wallet_make_sure_secret_phrase)
            self.safe_hook_methods(gram_wallet_cls, "resolveWallet", before=self.before_gram_wallet_resolve_wallet)
            self.safe_hook_methods(gram_wallet_cls, "emulateSend", before=self.before_gram_wallet_emulate_send)
            self.safe_hook_methods(gram_wallet_cls, "send", before=self.before_gram_wallet_send)
            self.log("Hooks on GramWallet registered")

        # 6. Хуки WalletCardComponent (кастомизация 3D карточки, имя держателя)
        wallet_card_component_cls = find_class("org.telegram.ui.Wallet.WalletCardComponent")
        if wallet_card_component_cls:
            self.safe_hook_methods(wallet_card_component_cls, "setCardHolder", before=self.before_card_set_holder)
            self.safe_hook_methods(wallet_card_component_cls, "setProfileCard", after=self.after_card_set_profile_card)
            self.log("Hooks on WalletCardComponent registered")

        # 7. Хук ConfigBoolean для включения вкладки 'Деньги' в меню вложений чата (скрепка 📎)
        config_boolean_cls = find_class("org.telegram.messenger.AppGlobalConfig$ConfigBoolean")
        if config_boolean_cls:
            self.safe_hook_methods(config_boolean_cls, "get", after=self.after_config_boolean_get)
            self.log("Hook on ConfigBoolean.get registered")

        # Включение walletAvailable для всех аккаунтов
        def _enable_wallet_available():
            try:
                from org.telegram.messenger import MessagesController
                for acc in range(4):
                    try:
                        mc = MessagesController.getInstance(acc)
                        if mc and hasattr(mc, "config") and hasattr(mc.config, "walletAvailable"):
                            cfg_bool = mc.config.walletAvailable
                            f = cfg_bool.getClass().getDeclaredField("handler")
                            f.setAccessible(True)
                            handler = f.get(cfg_bool)
                            vf = handler.getClass().getDeclaredField("value")
                            vf.setAccessible(True)
                            vf.setBoolean(handler, True)
                    except Exception:
                        pass
            except Exception as e:
                self.log(f"Enable walletAvailable error: {e}")

        safe_run_on_ui_thread(_enable_wallet_available)

        # Синхронизация данных кошелька GRAM
        def _sync_initial_wallet():
            try:
                account = get_selected_account()
                self.notify_wallet_updated(account)
            except Exception as e:
                self.log(f"Sync initial wallet error: {e}")

        safe_run_on_ui_thread(_sync_initial_wallet, 200)

        # Применение начального кастомного баланса звёзд
        def _apply_initial_stars():
            try:
                custom_stars = self._get_custom_stars()
                if custom_stars <= 0:
                    custom_stars = 5000
                    self._cached_custom_stars = 5000
                    self._stars_cache_valid = True
                    self.set_setting("custom_stars", "5000")
                from org.telegram.ui.Stars import StarsController
                from org.telegram.tgnet.tl import TL_stars
                from org.telegram.messenger import NotificationCenter
                account = get_selected_account()
                sc = StarsController.getInstance(account)
                sc.balance = TL_stars.StarsAmount.ofStars(int(custom_stars))
                NotificationCenter.getInstance(account).postNotificationName(
                    NotificationCenter.starBalanceUpdated
                )
            except Exception as e:
                self.log(f"Apply initial stars error: {e}")

        safe_run_on_ui_thread(_apply_initial_stars)

        def _notify_loaded():
            try:
                account = get_selected_account()
                self.show_gift_bulletin(account, "Локальные подарки и GRAM активированы!")
            except Exception:
                pass

        safe_run_on_ui_thread(_notify_loaded, 500)

        # Автоматическая очистка базы данных от повреждённых локальных сообщений
        def _auto_recover():
            self.clean_corrupted_messages()
        safe_run_on_ui_thread(_auto_recover, 150)

        # Добавление пунктов в меню чата (3 точки)
        try:
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="🎁 Локальные подарки (Вкл/Выкл)",
                item_id="toggle_local_gifts",
                on_click=self.on_toggle_gifts_click,
                icon="msg_gift",
            ))
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="🧹 Удалить визуальные подарки",
                item_id="clean_local_gifts",
                on_click=self.on_clean_gifts_click,
                icon="msg_delete",
            ))
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="🎁 Отправить подарок (локально)",
                item_id="send_local_gift",
                on_click=self.on_chat_menu_gift_click,
                icon="msg_gift",
            ))
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="💎 Отправить GRAM (локально)",
                item_id="send_local_gram",
                on_click=self.on_chat_menu_gram_click,
                icon="menu_wallet",
            ))
        except Exception as e:
            self.log(f"Error adding chat menu items: {e}")

        # Добавление пунктов в меню профиля (3 точки)
        try:
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.PROFILE_ACTION_MENU,
                text="🎁 Локальные подарки (Вкл/Выкл)",
                item_id="profile_toggle_local_gifts",
                on_click=self.on_toggle_gifts_click,
                icon="msg_gift",
            ))
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.PROFILE_ACTION_MENU,
                text="🧹 Удалить визуальные подарки",
                item_id="profile_clean_local_gifts",
                on_click=self.on_clean_gifts_click,
                icon="msg_delete",
            ))
        except Exception as e:
            self.log(f"Error adding profile menu items: {e}")

    def create_settings(self):
        return [
            Header("Подарки и Premium"),
            Switch(
                key="intercept_send_gift_sheet",
                text="Перехват стандартного меню подарков",
                default=True,
                subtext="При отправке обычных, NFT подарков и Premium они отправляются локально и бесплатно",
            ),
            Switch(
                key="enable_chat_command",
                text="Команды в чате (.gift, .nft, .premium, .gram)",
                default=True,
                subtext="Отправка: .gift [текст], .nft [текст], .premium [месяцы] [текст] или .gram [кол-во] [коммент]",
            ),
            Selector(
                key="gift_selection_mode",
                text="Выбор подарка для команды .gift",
                default=0,
                items=["Случайный подарок", "Первый подарок в каталоге"],
            ),
            Divider(),
            Header("Баланс и отображение звёзд"),
            Input(
                key="custom_stars",
                text="Кастомное количество звёзд",
                default="0",
                subtext="Локальный визуальный баланс в разделе «Звёзды Telegram» (0 — реальный баланс)",
            ),
            Switch(
                key="deduct_visual_stars",
                text="Списывать визуальные звёзды",
                default=True,
                subtext="Уменьшать баланс звёзд на точную стоимость отправленного подарка",
            ),
            Divider(),
            Header("Деньги / Кошелёк GRAM"),
            Switch(
                key="enable_wallet_card",
                text="Включить GRAM (Деньги)",
                default=True,
                subtext="Отображение карточки в профиле, баланса в Настройках и экрана Кошелька",
            ),
            Input(
                key="custom_gram_balance",
                text="Кастомный баланс GRAM",
                default="0.498",
                subtext="Баланс GRAM (отображается в Настройках, Профиле, Карточке и Кошельке)",
            ),
            Input(
                key="custom_wallet_address",
                text="Адрес кошелька GRAM",
                default="UQCU-XOSZABACNVY2SQ9HBM1UURLUG2ZAPSMDNWB7CYABS2H",
                subtext="TON/GRAM адрес для карточки, QR-кода и переводов",
            ),
            Input(
                key="custom_card_holder",
                text="Имя держателя на карточке",
                default="",
                subtext="Оставьте пустым, чтобы использовать имя в Telegram (например KA1ZEN 07:12)",
            ),
            Input(
                key="custom_usd_rate",
                text="Курс 1 GRAM в USD ($)",
                default="0.7028",
                subtext="Курс для пересчёта баланса в доллары ($0.35 при 0.498 GRAM)",
            ),
            Switch(
                key="enable_wallet_transfers",
                text="Перехват переводов GRAM",
                default=True,
                subtext="Отправка через скрепку 📎, экран Кошелька и команду .gram",
            ),
            Switch(
                key="deduct_visual_gram",
                text="Списывать визуальные GRAM",
                default=True,
                subtext="Уменьшать баланс GRAM при отправке перевода",
            ),
            Divider(),
            Header("Параметры подарка"),
            Input(
                key="gift_message",
                text="Сообщение к подарку",
                default="С днем рождения!",
                subtext="Текст сообщения по умолчанию при отправке подарка",
            ),
            Switch(
                key="anonymous",
                text="Анонимный подарок",
                default=False,
                subtext="Скрывать имя отправителя при отправке подарка",
            ),
            Switch(
                key="allow_upgrade",
                text="Разрешить улучшение",
                default=True,
                subtext="Разрешать улучшение подарка получателем",
            ),
            Switch(
                key="hide_my_name",
                text="Скрыть имя отправителя",
                default=False,
                subtext="Не показывать имя отправителя в деталях подарка",
            ),
            Switch(
                key="show_bulletin",
                text="Уведомление об отправке",
                default=True,
                subtext="Показывать всплывающее уведомление при успешной отправке локального подарка или перевода",
            ),
            Switch(
                key="send_chat_status",
                text="Диагностика в чат при ошибках",
                default=True,
                subtext="При возникновении ошибки выводить причину сообщением прямо в чат",
            ),
        ]

    # --- Баланс звёзд ---

    def _get_custom_stars(self) -> int:
        if self._stars_cache_valid:
            return self._cached_custom_stars
        try:
            val = str(self.get_setting("custom_stars", "0")).strip()
            self._cached_custom_stars = max(0, int(val))
        except Exception:
            self._cached_custom_stars = 0
        self._stars_cache_valid = True
        return self._cached_custom_stars

    def _deduct_custom_stars(self, amount: int) -> int:
        if not self.get_setting("deduct_visual_stars", True):
            return self._get_custom_stars()

        current = self._get_custom_stars()
        if current <= 0:
            return 0

        deduct_amount = max(1, int(amount))
        new_balance = max(0, current - deduct_amount)

        self._cached_custom_stars = new_balance
        self._stars_cache_valid = True
        self.set_setting("custom_stars", str(new_balance))

        def _update_balance():
            try:
                from org.telegram.ui.Stars import StarsController
                from org.telegram.tgnet.tl import TL_stars
                from org.telegram.messenger import NotificationCenter
                account = get_selected_account()
                sc = StarsController.getInstance(account)
                sc.balance = TL_stars.StarsAmount.ofStars(int(new_balance))
                NotificationCenter.getInstance(account).postNotificationName(
                    NotificationCenter.starBalanceUpdated
                )
            except Exception as e:
                self.log(f"Error updating deducted stars: {e}")

        safe_run_on_ui_thread(_update_balance)
        self.log(f"Deducted {deduct_amount} visual stars. New balance: {new_balance}")
        return new_balance

    # --- Баланс GRAM (Деньги) ---

    def _get_custom_gram_balance(self) -> float:
        try:
            val = str(self.get_setting("custom_gram_balance", "0.498")).strip().replace(",", ".")
            self._cached_custom_gram = max(0.0, float(val))
        except Exception:
            self._cached_custom_gram = 0.498
        return self._cached_custom_gram

    def _deduct_custom_gram(self, amount: float) -> float:
        if not self.get_setting("deduct_visual_gram", True):
            return self._get_custom_gram_balance()

        current = self._get_custom_gram_balance()
        if current <= 0.0:
            return 0.0

        new_balance = max(0.0, current - amount)
        new_balance = round(new_balance, 9)
        self._cached_custom_gram = new_balance
        self.set_setting("custom_gram_balance", f"{new_balance:g}")
        self.log(f"Deducted {amount:g} visual GRAM. New balance: {new_balance:g}")
        try:
            self.notify_wallet_updated(get_selected_account())
        except Exception:
            pass
        return new_balance

    # --- Определение цены подарка ---

    def get_gift_price(self, gift: Any, upgraded: bool = False) -> int:
        """Определяет точную цену подарка в звёздах Telegram."""
        if gift is None:
            return 25

        # 1. Если это уникальный (NFT) подарок - проверяем getResellStars()
        try:
            if hasattr(gift, "getResellStars"):
                stars = invoke_java_method(gift, "getResellStars")
                if stars is not None and int(stars) > 0:
                    return int(stars)
        except Exception:
            pass

        # 2. Проверяем getResellAmount(STARS) -> asDecimal()
        try:
            if hasattr(gift, "getResellAmount"):
                from org.telegram.messenger.utils.tlutils import AmountUtils
                res = gift.getResellAmount(AmountUtils.Currency.STARS)
                if res is not None:
                    if hasattr(res, "asDecimal"):
                        val = int(res.asDecimal())
                        if val > 0:
                            return val
                    if hasattr(res, "toTl"):
                        tl = res.toTl()
                        if getattr(tl, "amount", 0) > 0:
                            return int(tl.amount)
        except Exception:
            pass

        # 3. Проверяем коллекцию resell_amount напрямую
        try:
            if hasattr(gift, "resell_amount") and gift.resell_amount:
                for r in gift.resell_amount:
                    try:
                        from org.telegram.messenger.utils.tlutils import AmountUtils
                        if hasattr(r, "getCurrency") and r.getCurrency() == AmountUtils.Currency.STARS:
                            amt = getattr(r, "amount", 0)
                            if amt and int(amt) > 0:
                                return int(amt)
                    except Exception:
                        amt = getattr(r, "amount", 0)
                        if amt and int(amt) > 0:
                            return int(amt)
        except Exception:
            pass

        # 4. Базовая стоимость stars для обычных подарков
        base_stars = 0
        if hasattr(gift, "stars") and getattr(gift, "stars", 0):
            try:
                base_stars = int(gift.stars)
            except Exception:
                pass

        # Стоимость улучшения upgrade_stars
        upgrade_stars = 0
        if hasattr(gift, "upgrade_stars") and getattr(gift, "upgrade_stars", 0):
            try:
                upgrade_stars = int(gift.upgrade_stars)
            except Exception:
                pass

        if upgraded:
            total = base_stars + upgrade_stars
            if total > 0:
                return total

        if base_stars > 0:
            return base_stars

        if upgrade_stars > 0:
            return upgrade_stars

        # 5. Проверяем минимальную цену перепродажи или оффера (Исключая фиатный value_amount!)
        for attr in ("resell_min_stars", "offer_min_stars"):
            val = getattr(gift, attr, 0)
            if val:
                try:
                    v = int(val)
                    if v > 0:
                        return v
                except (ValueError, TypeError):
                    pass

        return 25

    def dismiss_all_gift_sheets(self):
        def _dismiss():
            try:
                fragment = get_last_fragment()
                if fragment is not None:
                    dialog = getattr(fragment, "visibleDialog", None)
                    if dialog is not None and hasattr(dialog, "dismiss"):
                        dialog.dismiss()
                    sheet = getattr(fragment, "currentSheet", None)
                    if sheet is not None and hasattr(sheet, "dismiss"):
                        sheet.dismiss()
            except Exception:
                pass
        safe_run_on_ui_thread(_dismiss)

    # --- Хуки StarsController ---

    def before_get_balance(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            this_obj = param.thisObject
            if this_obj is not None and getattr(this_obj, "ton", False):
                return

            custom_stars = self._get_custom_stars()
            if custom_stars <= 0:
                custom_stars = 5000

            from org.telegram.tgnet.tl import TL_stars
            stars_obj = TL_stars.StarsAmount.ofStars(int(custom_stars))

            if this_obj is not None:
                try:
                    this_obj.balance = stars_obj
                except Exception:
                    pass

            ret_type = param.method.getReturnType()
            ret_type_name = ret_type.getName() if ret_type is not None else ""
            if ret_type_name in ("long", "java.lang.Long"):
                param.setResult(Long(int(custom_stars)))
            elif ret_type_name in ("int", "java.lang.Integer"):
                param.setResult(Integer(int(custom_stars)))
            else:
                param.setResult(stars_obj)
        except Exception:
            pass

    def before_balance_available(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return
        try:
            this_obj = param.thisObject
            if this_obj is not None and getattr(this_obj, "ton", False):
                return
            param.setResult(True)
        except Exception:
            pass

    def before_buy_star_gift(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            args = param.args
            gift = args[0]
            anonymous = bool(args[1]) if len(args) > 1 else False
            upgraded = bool(args[2]) if len(args) > 2 else False
            dialog_id = extract_long(args[3]) if len(args) > 3 else 0
            text = args[4] if len(args) > 4 else None
            when_done = args[5] if len(args) > 5 else None

            if not dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    dialog_id = extract_long(frag.getDialogId())

            price = self.get_gift_price(gift, upgraded=upgraded)
            account = get_selected_account()

            # Проверяем тип подарка: уникальный (NFT) или обычный
            is_unique = (
                getattr(gift, "slug", None) is not None or
                getattr(gift, "num", None) is not None or
                getattr(gift, "availability_issued", None) is not None or
                hasattr(gift, "owner_name")
            )

            success = False
            if dialog_id:
                if is_unique:
                    success = self.send_local_unique_gift(account, dialog_id, gift, text, anonymous, upgrade=upgraded, price=price)
                else:
                    success = self.send_local_gift(account, dialog_id, gift, text, anonymous, upgrade=upgraded, price=price)
                if success:
                    self._deduct_custom_stars(price)
            else:
                self.show_gift_bulletin(account, "dialog_id=0, получатель не найден", is_error=True)
                self.send_local_debug_message(account, 777000, "❌ [LocalGifts]: dialog_id=0 в StarsController.buyStarGift")

            if when_done is not None:
                def _finish():
                    try:
                        when_done.run(True, None)
                    except Exception:
                        try:
                            from java.lang import Boolean
                            when_done.run(Boolean.TRUE, None)
                        except Exception:
                            pass
                safe_run_on_ui_thread(_finish)

            self.dismiss_all_gift_sheets()
            param.setResult(None)
            self.log(f"Local star gift sent to dialog_id={dialog_id} ({price} stars, success={success}) in buyStarGift")
        except Exception as e:
            import traceback
            err_tb = traceback.format_exc()
            self.log(f"Error in before_buy_star_gift: {err_tb}")
            acc = get_selected_account()
            self.show_gift_bulletin(acc, f"Ошибка StarsController: {e}", is_error=True)
            frag = get_last_fragment()
            did = extract_long(getattr(frag, "getDialogId", lambda: 0)())
            if did:
                self.send_local_debug_message(acc, did, f"❌ [LocalGifts Ошибка]: {e}\n{err_tb[:150]}")

    def before_send_gift_sheet_buy(self, param):
        """Прямой перехват нажатия кнопки «Подарить» в SendGiftSheet."""
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            sheet = param.thisObject
            account = get_selected_account()

            # 1. Извлекаем dialogId со всеми возможными способами
            dialog_id = 0
            # Способ 1: прямое поле dialogId
            try:
                dialog_id = extract_long(get_java_field(sheet, "dialogId", 0))
            except Exception:
                pass

            # Способ 2: сканирование всех long-полей sheet (на случай ProGuard)
            if not dialog_id:
                try:
                    cls = sheet.getClass()
                    while cls is not None and cls.getName() != "java.lang.Object":
                        for f in cls.getDeclaredFields():
                            f_type = f.getType().getName()
                            if f_type in ("long", "java.lang.Long"):
                                f.setAccessible(True)
                                v = extract_long(f.get(sheet))
                                if v != 0 and abs(v) > 10:
                                    dialog_id = v
                                    break
                        if dialog_id:
                            break
                        cls = cls.getSuperclass()
                except Exception:
                    pass

            # Способ 3: getBaseFragment
            if not dialog_id:
                try:
                    bf = sheet.getBaseFragment() if hasattr(sheet, "getBaseFragment") else None
                    if bf is not None and hasattr(bf, "getDialogId"):
                        dialog_id = extract_long(bf.getDialogId())
                except Exception:
                    pass

            # Способ 4: get_last_fragment
            if not dialog_id:
                try:
                    last_frag = get_last_fragment()
                    if last_frag is not None and hasattr(last_frag, "getDialogId"):
                        dialog_id = extract_long(last_frag.getDialogId())
                except Exception:
                    pass

            if not dialog_id:
                self.show_gift_bulletin(account, "dialog_id=0, получатель не найден", is_error=True)
                self.send_local_debug_message(account, 777000, "❌ [LocalGifts]: dialog_id=0 в SendGiftSheet.buyStarGift")
                return

            # 2. Извлекаем подарок (приватное поле starGift или поиск по полям)
            gift = get_java_field(sheet, "starGift")
            if gift is None:
                action = get_java_field(sheet, "action")
                if action is not None and hasattr(action, "gift"):
                    gift = action.gift
            if gift is None:
                try:
                    cls = sheet.getClass()
                    while cls is not None and cls.getName() != "java.lang.Object":
                        for f in cls.getDeclaredFields():
                            f.setAccessible(True)
                            val = f.get(sheet)
                            if val is not None and hasattr(val, "stars") and hasattr(val, "id"):
                                gift = val
                                break
                        if gift is not None:
                            break
                        cls = cls.getSuperclass()
                except Exception:
                    pass
            if gift is None:
                gift = self.get_star_gift(account)

            # 3. Извлекаем параметры anonymous и upgrade
            anonymous = extract_bool(get_java_field(sheet, "anonymous", False))
            upgrade = extract_bool(get_java_field(sheet, "upgrade", False))

            # 4. Извлекаем текст прикрепленного сообщения
            text = invoke_java_method(sheet, "getMessage")
            if text is None:
                action = get_java_field(sheet, "action")
                if action is not None and hasattr(action, "message"):
                    text = action.message

            # 5. Определяем стоимость
            price = self.get_gift_price(gift, upgraded=upgrade)

            # 6. Проверяем, уникальный ли это подарок (NFT) или обычный
            is_unique = (
                getattr(gift, "slug", None) is not None or
                getattr(gift, "num", None) is not None or
                getattr(gift, "availability_issued", None) is not None or
                hasattr(gift, "owner_name")
            )

            success = False
            if is_unique:
                success = self.send_local_unique_gift(account, dialog_id, gift, text, anonymous, upgrade=upgrade, price=price)
            else:
                success = self.send_local_gift(account, dialog_id, gift, text, anonymous, upgrade=upgrade, price=price)

            if success:
                self._deduct_custom_stars(price)

            # 7. Закрываем родительскую шторку и SendGiftSheet
            close_parent = get_java_field(sheet, "closeParentSheet")
            def _dismiss():
                try:
                    if close_parent is not None and hasattr(close_parent, "run"):
                        close_parent.run()
                except Exception:
                    pass
                try:
                    sheet.dismiss()
                except Exception:
                    pass
            safe_run_on_ui_thread(_dismiss)

            param.setResult(None)
            self.log(f"Local star gift sent from SendGiftSheet.buyStarGift (dialog_id={dialog_id}, price={price}, success={success})")
        except Exception as e:
            import traceback
            err_tb = traceback.format_exc()
            self.log(f"Error in before_send_gift_sheet_buy: {err_tb}")
            acc = get_selected_account()
            self.show_gift_bulletin(acc, f"Ошибка SendGiftSheet: {e}", is_error=True)
            frag = get_last_fragment()
            did = extract_long(getattr(frag, "getDialogId", lambda: 0)())
            if did:
                self.send_local_debug_message(acc, did, f"❌ [LocalGifts Ошибка]: {e}\n{err_tb[:150]}")

    def before_buy_premium_tier(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            sheet = param.thisObject
            account = get_selected_account()

            dialog_id = extract_long(get_java_field(sheet, "dialogId", 0))
            if not dialog_id:
                try:
                    bf = sheet.getBaseFragment() if hasattr(sheet, "getBaseFragment") else None
                    if bf is not None and hasattr(bf, "getDialogId"):
                        dialog_id = extract_long(bf.getDialogId())
                except Exception:
                    pass
            if not dialog_id:
                try:
                    last_frag = get_last_fragment()
                    if last_frag is not None and hasattr(last_frag, "getDialogId"):
                        dialog_id = extract_long(last_frag.getDialogId())
                except Exception:
                    pass

            premium_tier = get_java_field(sheet, "premiumTier")
            months = 3
            price = 1000
            if premium_tier is not None and hasattr(premium_tier, "getMonths"):
                months = premium_tier.getMonths()
                price = months * 350
                if hasattr(premium_tier, "getStarsPrice"):
                    try:
                        p = premium_tier.getStarsPrice()
                        if p and p > 0:
                            price = p
                    except Exception:
                        pass

            text = invoke_java_method(sheet, "getMessage")

            success = False
            if dialog_id:
                success = self.send_local_premium_gift(account, dialog_id, months, text, price=price)
                if success:
                    self._deduct_custom_stars(price)

            close_parent = get_java_field(sheet, "closeParentSheet")
            def _dismiss():
                try:
                    if close_parent is not None and hasattr(close_parent, "run"):
                        close_parent.run()
                except Exception:
                    pass
                try:
                    sheet.dismiss()
                except Exception:
                    pass
            safe_run_on_ui_thread(_dismiss)
            self.dismiss_all_gift_sheets()

            param.setResult(None)
            self.log(f"Local Premium gift ({months} mo, {price} stars, success={success}) in SendGiftSheet")
        except Exception as e:
            self.log(f"Error in before_buy_premium_tier: {e}")

    def before_buy_premium_gift(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            args = param.args
            dialog_id = extract_long(args[0]) if len(args) > 0 else 0
            if not dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    dialog_id = extract_long(frag.getDialogId())

            option = args[1] if len(args) > 1 else None
            text = args[2] if len(args) > 2 else None
            when_done = args[3] if len(args) > 3 else None

            months = getattr(option, "months", 3) if option else 3
            price = getattr(option, "amount", months * 350) if option else months * 350
            account = get_selected_account()

            success = False
            if dialog_id:
                success = self.send_local_premium_gift(account, dialog_id, months, text, price=price)
                if success:
                    self._deduct_custom_stars(price)

            if when_done is not None:
                def _finish():
                    try:
                        when_done.run(True, None)
                    except Exception:
                        try:
                            from java.lang import Boolean
                            when_done.run(Boolean.TRUE, None)
                        except Exception:
                            pass
                safe_run_on_ui_thread(_finish)

            self.dismiss_all_gift_sheets()
            param.setResult(None)
            self.log(f"Local Premium gift ({months} mo, {price} stars, success={success}) in buyPremiumGift")
        except Exception as e:
            self.log(f"Error in before_buy_premium_gift: {e}")

    def before_perform_buy_pressed(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            args = param.args
            gift = args[0]
            to_dialog_id = extract_long(args[1]) if len(args) > 1 else 0
            if not to_dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    to_dialog_id = extract_long(frag.getDialogId())

            message = args[3] if len(args) > 3 else None
            hide_my_name = bool(args[4]) if len(args) > 4 else False
            sheet = args[5] if len(args) > 5 else None

            price = self.get_gift_price(gift)
            account = get_selected_account()

            success = False
            if to_dialog_id:
                success = self.send_local_unique_gift(account, to_dialog_id, gift, message, hide_my_name, price=price)
                if success:
                    self._deduct_custom_stars(price)

            if sheet is not None:
                def _dismiss_sheet():
                    try:
                        sheet.dismiss()
                    except Exception:
                        pass
                safe_run_on_ui_thread(_dismiss_sheet)

            def _dismiss_parent():
                try:
                    parent = param.thisObject
                    if parent is not None and hasattr(parent, "dismiss"):
                        parent.dismiss()
                except Exception:
                    pass
            safe_run_on_ui_thread(_dismiss_parent)

            self.dismiss_all_gift_sheets()
            param.setResult(None)
            self.log(f"Local NFT gift intercepted in performBuyPressed ({price} stars, success={success})")
        except Exception as e:
            self.log(f"Error in before_perform_buy_pressed: {e}")

    def before_buy_reselling_gift(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            args = param.args
            gift = args[0]
            dialog_id = extract_long(args[2]) if len(args) > 2 else 0
            if not dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    dialog_id = extract_long(frag.getDialogId())

            text = args[3] if len(args) > 3 else None
            hide_name = bool(args[4]) if len(args) > 4 else False
            when_done = args[5] if len(args) > 5 else None

            price = self.get_gift_price(gift)
            account = get_selected_account()

            success = False
            if dialog_id:
                success = self.send_local_unique_gift(account, dialog_id, gift, text, hide_name, price=price)
                if success:
                    self._deduct_custom_stars(price)

            if when_done is not None:
                def _finish():
                    try:
                        when_done.run(True, None)
                    except Exception:
                        try:
                            from java.lang import Boolean
                            when_done.run(Boolean.TRUE, None)
                        except Exception:
                            pass
                safe_run_on_ui_thread(_finish)

            self.dismiss_all_gift_sheets()
            param.setResult(None)
            self.log(f"Local NFT gift sent via buyResellingGift ({price} stars, success={success})")
        except Exception as e:
            self.log(f"Error in before_buy_reselling_gift: {e}")

    def before_get_reselling_gift_form(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            args = param.args
            gift = args[0]
            to_dialog_id = extract_long(args[1]) if len(args) > 1 else 0
            if not to_dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    to_dialog_id = extract_long(frag.getDialogId())

            callback = args[2] if len(args) > 2 else None

            price = self.get_gift_price(gift)
            account = get_selected_account()
            default_msg = str(self.get_setting("gift_message", "С днем рождения!")).strip()

            success = False
            if to_dialog_id:
                success = self.send_local_unique_gift(account, to_dialog_id, gift, default_msg, False, price=price)
                if success:
                    self._deduct_custom_stars(price)

            if callback is not None:
                try:
                    from org.telegram.tgnet import TLRPC
                    dummy_form = TLRPC.TL_payments_paymentFormStarGift()
                    dummy_form.form_id = 1
                    dummy_form.invoice = TLRPC.TL_invoice()
                    callback.run(dummy_form, None)
                except Exception:
                    callback.run(None, None)

            self.dismiss_all_gift_sheets()
            param.setResult(None)
            self.log(f"Intercepted getResellingGiftForm ({price} stars, success={success})")
        except Exception as e:
            self.log(f"Error in before_get_reselling_gift_form: {e}")

    def before_do_transfer(self, param):
        if not self.get_setting("intercept_send_gift_sheet", True):
            return

        try:
            args = param.args
            to_dialog_id = extract_long(args[0]) if len(args) > 0 else 0
            if not to_dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    to_dialog_id = extract_long(frag.getDialogId())

            sheet = param.thisObject
            gift = get_java_field(sheet, "gift")
            if gift is None:
                saved = get_java_field(sheet, "savedStarGift")
                if saved is not None and hasattr(saved, "gift"):
                    gift = saved.gift
            if gift is None:
                msg_obj = get_java_field(sheet, "messageObject")
                if msg_obj is not None and hasattr(msg_obj, "messageOwner"):
                    mo = msg_obj.messageOwner
                    if mo is not None and hasattr(mo, "action") and hasattr(mo.action, "gift"):
                        gift = mo.action.gift

            account = get_selected_account()
            if gift is None:
                gift = self.get_unique_star_gift(account)

            price = self.get_gift_price(gift)

            success = False
            if to_dialog_id:
                success = self.send_local_unique_gift(account, to_dialog_id, gift, None, False, price=price)
                if success:
                    self._deduct_custom_stars(price)

            callback = args[1] if len(args) > 1 else None
            if callback is not None:
                def _done():
                    try:
                        callback.run(None)
                    except Exception:
                        pass
                safe_run_on_ui_thread(_done)

            def _dismiss():
                try:
                    if sheet is not None and hasattr(sheet, "dismiss"):
                        sheet.dismiss()
                except Exception:
                    pass
            safe_run_on_ui_thread(_dismiss)
            self.dismiss_all_gift_sheets()

            param.setResult(None)
            self.log(f"NFT gift transfer intercepted in doTransfer (dialog_id={to_dialog_id}, price={price}, success={success})")
        except Exception as e:
            self.log(f"Error in before_do_transfer: {e}")

    # --- Хуки профиля (Деньги / GRAM) ---

    def after_get_user_full(self, param):
        """Отображает карточку Денег (GRAM) в профиле со стильным 3D дизайном и кастомным балансом."""
        if not self.get_setting("enable_wallet_card", True):
            return

        try:
            user_full = param.getResult()
            if user_full is None:
                return

            from org.telegram.messenger import UserConfig
            account = get_selected_account()
            self_id = UserConfig.getInstance(account).getClientUserId()
            user_id = getattr(user_full, "id", 0)
            args = getattr(param, "args", None)
            arg_uid = args[0] if args and len(args) > 0 else 0

            # Применяем к профилю текущего пользователя
            if user_id == self_id or arg_uid == self_id or user_id == 0 or arg_uid == 0:
                gram_balance = self._get_custom_gram_balance()
                if gram_balance >= 0:
                    from org.telegram.tgnet.tl import TL_wallet

                    card = getattr(user_full, "wallet_card", None)
                    if card is None:
                        card = TL_wallet.card()
                        card.stickers = ArrayList()
                        user_full.wallet_card = card
                        user_full.flags2 |= (1 << 19)

                    card.balance = int(round(gram_balance * 1_000_000_000))
                    card.address = str(self.get_setting("custom_wallet_address", "UQCU-XOSZABACNVY2SQ9HBM1UURLUG2ZAPSMDNWB7CYABS2H")).strip()
        except Exception as e:
            self.log(f"Error in after_get_user_full: {e}")

    # --- Хуки GramWallet и Кошелька (Деньги) ---

    def before_gram_wallet_get_balance(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            from java.lang import Long as JavaLong
            gram = self._get_custom_gram_balance()
            nanos = int(round(gram * 1_000_000_000))
            param.setResult(JavaLong(nanos))
        except Exception as e:
            self.log(f"Error in before_gram_wallet_get_balance: {e}")

    def before_gram_wallet_get_address(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            from java.lang import String as JavaString
            addr = str(self.get_setting("custom_wallet_address", "UQCU-XOSZABACNVY2SQ9HBM1UURLUG2ZAPSMDNWB7CYABS2H")).strip()
            if addr:
                param.setResult(JavaString(addr))
        except Exception as e:
            self.log(f"Error in before_gram_wallet_get_address: {e}")

    def before_gram_wallet_is_ready(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            from java.lang import Boolean as JavaBoolean
            param.setResult(JavaBoolean(True))
        except Exception:
            pass

    def before_gram_wallet_can_send(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            from java.lang import Boolean as JavaBoolean
            param.setResult(JavaBoolean(True))
        except Exception:
            pass

    def before_gram_wallet_cant_access(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            from java.lang import Boolean as JavaBoolean
            param.setResult(JavaBoolean(False))
        except Exception:
            pass

    def before_gram_wallet_format_grams(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            args = param.args
            if args and len(args) > 0:
                amount = int(args[0])
                manyZeros = bool(args[1]) if len(args) > 1 else False
                from org.telegram.ui.Wallet import GramWallet
                from java.lang import String as JavaString
                # Используем formatGramsBalance, чтобы 0.498 не округлялось до 0.5 в Настройках
                res = GramWallet.formatGramsBalance(amount, manyZeros)
                param.setResult(JavaString(str(res)))
        except Exception as e:
            self.log(f"Error in before_gram_wallet_format_grams: {e}")

    def before_gram_wallet_format_currency(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            args = param.args
            if args and len(args) > 0:
                amount = int(args[0])
                rate_str = str(self.get_setting("custom_usd_rate", "0.7028")).strip().replace(",", ".")
                try:
                    rate = float(rate_str)
                except ValueError:
                    rate = 0.7028
                grams = amount / 1_000_000_000.0
                usd = grams * rate
                from java.lang import String as JavaString
                param.setResult(JavaString(f"${usd:,.2f}"))
        except Exception as e:
            self.log(f"Error in before_gram_wallet_format_currency: {e}")

    def before_gram_wallet_make_sure_secret_phrase(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            args = param.args
            cb = None
            if args and len(args) > 0:
                cb = args[-1]
            if cb is not None and hasattr(cb, "run"):
                cb.run(None)
            param.setResult(None)
        except Exception as e:
            self.log(f"Error in before_gram_wallet_make_sure_secret_phrase: {e}")

    def before_gram_wallet_resolve_wallet(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            args = param.args
            if not args or len(args) < 2:
                return
            first_arg = args[0]
            cb = args[-1]
            if cb is None or not hasattr(cb, "run"):
                return

            from org.telegram.tgnet.tl import TL_wallet
            from org.telegram.tgnet import TLRPC
            import hashlib

            resolved = TL_wallet.walletUserAddress()
            if isinstance(first_arg, TLRPC.User):
                user = first_arg
                resolved.user_id = user.id
                seed = f"user_{user.id}"
                addr_hash = hashlib.sha256(seed.encode()).hexdigest().upper()
                resolved.address = "UQ" + addr_hash[:46]
            elif isinstance(first_arg, str):
                resolved.user_id = 0
                resolved.address = first_arg
            else:
                return

            resolved.public_key = bytes(32)
            cb.run(resolved, None)
            param.setResult(None)
        except Exception as e:
            self.log(f"Error in before_gram_wallet_resolve_wallet: {e}")

    def before_gram_wallet_emulate_send(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            args = param.args
            cb = args[-1] if args and len(args) > 0 else None
            if cb is not None and hasattr(cb, "run"):
                from org.telegram.tgnet.tl import TL_wallet
                tx = TL_wallet.walletTransaction()
                tx.fee = 2_000_000 # ~0.002 GRAM
                if len(args) > 1 and isinstance(args[1], (int, float)):
                    tx.amount = int(args[1])
                cb.run(tx, None)

            from java.lang import Runnable
            class DummyCancel(Runnable):
                def run(self):
                    pass
            param.setResult(DummyCancel())
        except Exception as e:
            self.log(f"Error in before_gram_wallet_emulate_send: {e}")

    def before_gram_wallet_send(self, param):
        if not self.get_setting("enable_wallet_transfers", True):
            return

        try:
            args = param.args
            if not args or len(args) == 0:
                return

            user = None
            address = ""
            amount = 0
            comment = None
            when_sent = None
            when_queued = None

            for arg in args:
                if arg is None:
                    continue
                full_name = str(arg.getClass().getName()) if hasattr(arg, "getClass") else ""
                if "User" in full_name:
                    user = arg
                elif isinstance(arg, int):
                    if arg > 0 and amount == 0:
                        amount = arg
                elif isinstance(arg, str):
                    if len(arg) > 30 and ("UQ" in arg or "EQ" in arg or "-" in arg):
                        address = arg
                    elif comment is None:
                        comment = arg
                elif "Callback" in full_name or hasattr(arg, "run"):
                    if when_sent is None:
                        when_sent = arg
                    elif when_queued is None:
                        when_queued = arg

            if len(args) >= 8:
                when_sent = args[-2]
                when_queued = args[-1]
            elif len(args) >= 4 and when_sent is None:
                when_sent = args[-1]

            if not address:
                address = str(self.get_setting("custom_wallet_address", "UQCU-XOSZABACNVY2SQ9HBM1UURLUG2ZAPSMDNWB7CYABS2H")).strip()

            account = get_selected_account()
            grams_float = amount / 1_000_000_000.0

            if self.get_setting("deduct_visual_gram", True) and amount > 0:
                self._deduct_custom_gram(grams_float)

            from org.telegram.tgnet.tl import TL_wallet
            from org.telegram.ui.Wallet import GramWallet
            from java.lang import System

            tx = TL_wallet.walletTransaction()
            tx.id = f"local_tx_{System.currentTimeMillis()}"
            tx.incoming = False
            tx.pending = False
            tx.comment = comment if comment else None
            tx.date = int(System.currentTimeMillis() / 1000)
            tx.amount = amount
            tx.peer = GramWallet.createRecipientPeer(user, address, None)

            try:
                wallet = GramWallet.getInstance(account)
                tx_list = wallet.getTransactions()
                if tx_list is not None:
                    tx_list.allTransactions.add(0, tx)
                    tx_list.transactions.add(0, tx)
                    tx_list.updatedTransactions()
                    tx_list.notifyUpdate()
            except Exception as e:
                self.log(f"Error updating tx_list in before_gram_wallet_send: {e}")

            if when_queued is not None and hasattr(when_queued, "run"):
                try:
                    when_queued.run(tx)
                except Exception as e:
                    self.log(f"when_queued callback error: {e}")

            dialog_id = getattr(user, "id", 0) if user is not None else 0
            if not dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    dialog_id = extract_long(frag.getDialogId())

            if user is not None and dialog_id:
                try:
                    from org.telegram.messenger import SendMessagesHelper, Utilities
                    send_messages = SendMessagesHelper.getInstance(account)
                    rand_id = Utilities.random.nextLong()
                    local_msg = send_messages.createSendingGramTransfer(
                        user, address, amount, comment, False, False, rand_id
                    )
                    if local_msg is not None:
                        local_msg.messageOwner.send_state = 0
                        if hasattr(local_msg.messageOwner, "action") and local_msg.messageOwner.action is not None:
                            local_msg.messageOwner.action.transaction_id = tx.id
                        send_messages.completeSendingGramTransfer(local_msg, None, True)
                except Exception as e:
                    self.log(f"createSendingGramTransfer error: {e}")
                    self.send_local_gram_transfer(account, dialog_id, amount, comment or "")
            elif dialog_id:
                self.send_local_gram_transfer(account, dialog_id, amount, comment or "")

            if when_sent is not None and hasattr(when_sent, "run"):
                try:
                    when_sent.run(None)
                except Exception as e:
                    self.log(f"when_sent callback error: {e}")

            self.notify_wallet_updated(account)

            if self.get_setting("show_bulletin", True):
                self.show_gift_bulletin(account, f"Перевод {grams_float:g} GRAM отправлен!")

            param.setResult(None)
            self.log(f"GramWallet.send intercepted: {grams_float:g} GRAM to {address}")
        except Exception as e:
            self.log(f"Error in before_gram_wallet_send: {e}")

    def before_card_set_holder(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            custom_holder = str(self.get_setting("custom_card_holder", "")).strip()
            if custom_holder:
                from java.lang import String as JavaString
                param.args[0] = JavaString(custom_holder.upper())
        except Exception as e:
            pass

    def after_card_set_profile_card(self, param):
        if not self.get_setting("enable_wallet_card", True):
            return
        try:
            custom_holder = str(self.get_setting("custom_card_holder", "")).strip()
            if custom_holder:
                card_comp = param.thisObject
                card_comp.setCardHolder(custom_holder.upper())
        except Exception as e:
            pass

    def after_config_boolean_get(self, param):
        if not self.get_setting("enable_wallet_transfers", True):
            return
        try:
            obj = param.thisObject
            f = obj.getClass().getDeclaredField("handler")
            f.setAccessible(True)
            handler = f.get(obj)
            nf = handler.getClass().getDeclaredField("name")
            nf.setAccessible(True)
            name = str(nf.get(handler))
            if name == "wallet_available":
                from java.lang import Boolean as JavaBoolean
                param.setResult(JavaBoolean(True))
        except Exception:
            pass

    def notify_wallet_updated(self, account: int):
        def _notify():
            try:
                from org.telegram.messenger import NotificationCenter, MessagesController, UserConfig
                nc = NotificationCenter.getInstance(account)
                nc.postNotificationName(NotificationCenter.walletUpdate)
                nc.postNotificationName(NotificationCenter.dialogsNeedReload)

                mc = MessagesController.getInstance(account)
                self_id = UserConfig.getInstance(account).getClientUserId()
                full = mc.getUserFull(self_id)
                if full is not None and getattr(full, "wallet_card", None) is not None:
                    gram = self._get_custom_gram_balance()
                    full.wallet_card.balance = int(round(gram * 1_000_000_000))
                    full.wallet_card.address = str(self.get_setting("custom_wallet_address", "UQCU-XOSZABACNVY2SQ9HBM1UURLUG2ZAPSMDNWB7CYABS2H")).strip()
                    nc.postNotificationName(NotificationCenter.userInfoDidLoad, self_id, full)
            except Exception as e:
                self.log(f"Error in notify_wallet_updated: {e}")
        safe_run_on_ui_thread(_notify)

    # --- Команды чата ---

    def on_send_message_hook(self, account: int, params: Any) -> HookResult:
        if not self.get_setting("enable_chat_command", True):
            return HookResult()

        try:
            text = getattr(params, "message", "") or ""
            text = text.strip()

            dialog_id = extract_long(getattr(params, "peer", 0))
            if not dialog_id:
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "getDialogId"):
                    dialog_id = extract_long(frag.getDialogId())

            # Команда .gram или /gram
            if text.startswith(".gram") or text.startswith("/gram"):
                parts = text.split(maxsplit=2)
                amount_gram = 0.498
                comment = ""
                if len(parts) > 1:
                    try:
                        amount_gram = float(parts[1].strip().replace(",", "."))
                        comment = parts[2].strip() if len(parts) > 2 else ""
                    except ValueError:
                        comment = " ".join(parts[1:]).strip()

                if dialog_id:
                    nanograms = int(round(amount_gram * 1_000_000_000))
                    success = self.send_local_gram_transfer(account, dialog_id, nanograms, comment)
                    self.log(f"Local GRAM transfer ({amount_gram} GRAM, success={success}) via chat command")

                return HookResult(strategy=HookStrategy.CANCEL)

            # Команда .premium или /premium
            elif text.startswith(".premium") or text.startswith("/premium"):
                parts = text.split(maxsplit=2)
                months = 3
                gift_message = ""
                if len(parts) > 1:
                    try:
                        months = int(parts[1].strip())
                        if months not in (1, 3, 6, 12, 24):
                            months = 3
                        gift_message = parts[2].strip() if len(parts) > 2 else ""
                    except ValueError:
                        gift_message = " ".join(parts[1:]).strip()

                if not gift_message:
                    gift_message = str(self.get_setting("gift_message", "Дарю подписку Telegram Premium!")).strip()

                if dialog_id:
                    price = months * 350
                    success = self.send_local_premium_gift(account, dialog_id, months, gift_message, price=price)
                    if success:
                        self._deduct_custom_stars(price)
                    self.log(f"Local Premium gift ({months} mo, {price} stars, success={success}) via chat command")

                return HookResult(strategy=HookStrategy.CANCEL)

            # Команда .nft или /nft
            elif text.startswith(".nft") or text.startswith("/nft"):
                prefix_len = 4
                gift_message = text[prefix_len:].strip()
                if not gift_message:
                    gift_message = str(self.get_setting("gift_message", "С днем рождения!")).strip()

                if dialog_id:
                    gift = self.get_unique_star_gift(account)
                    anonymous = self.get_setting("anonymous", False) or self.get_setting("hide_my_name", False)
                    price = self.get_gift_price(gift)
                    success = False
                    if gift is not None:
                        success = self.send_local_unique_gift(account, dialog_id, gift, gift_message, anonymous, price=price)
                    else:
                        fallback = self.get_star_gift(account)
                        success = self.send_local_gift(account, dialog_id, fallback, gift_message, anonymous, price=price)
                    if success:
                        self._deduct_custom_stars(price)
                    self.log(f"Local NFT gift ({price} stars, success={success}) via chat command")

                return HookResult(strategy=HookStrategy.CANCEL)

            # Команда .gift или /gift
            elif text.startswith(".gift") or text.startswith("/gift"):
                parts = text.split(maxsplit=1)
                gift_message = parts[1].strip() if len(parts) > 1 else ""
                if not gift_message:
                    gift_message = str(self.get_setting("gift_message", "С днем рождения!")).strip()

                if dialog_id:
                    gift = self.get_star_gift(account)
                    price = self.get_gift_price(gift)
                    anonymous = self.get_setting("anonymous", False) or self.get_setting("hide_my_name", False)
                    success = self.send_local_gift(account, dialog_id, gift, gift_message, anonymous, price=price)
                    if success:
                        self._deduct_custom_stars(price)
                    self.log(f"Local star gift ({price} stars, success={success}) via chat command")

                return HookResult(strategy=HookStrategy.CANCEL)
        except Exception as e:
            self.log(f"Error in on_send_message_hook: {e}")

        return HookResult()

    # --- Очистка и управление визуальными подарками ---

    def clean_corrupted_messages(self, dialog_id: int = 0):
        """Очищает SQLite базу данных от повреждённых локальных сообщений с отрицательными id."""
        try:
            from org.telegram.messenger import MessagesStorage
            for acc in range(4):
                try:
                    storage = MessagesStorage.getInstance(acc)
                    if storage is None:
                        continue
                    db = storage.getDatabase()
                    if db is None:
                        continue

                    def _run_sql(database=db):
                        try:
                            database.executeFast("DELETE FROM messages_v2 WHERE mid < 0").stepThis().dispose()
                        except Exception:
                            pass
                        try:
                            database.executeFast("DELETE FROM randoms_v2 WHERE mid < 0").stepThis().dispose()
                        except Exception:
                            pass
                        try:
                            database.executeFast("DELETE FROM messages_topics WHERE mid < 0").stepThis().dispose()
                        except Exception:
                            pass
                        try:
                            database.executeFast("UPDATE dialogs SET last_mid = (SELECT max(mid) FROM messages_v2 WHERE uid = dialogs.did AND mid > 0) WHERE last_mid < 0").stepThis().dispose()
                        except Exception:
                            pass

                    q = storage.getStorageQueue()
                    if q is not None:
                        q.postRunnable(_run_sql)
                    else:
                        _run_sql()
                except Exception:
                    pass
        except Exception as e:
            self.log(f"Error in clean_corrupted_messages: {e}")

    def on_clean_gifts_click(self, data: dict):
        """Обработчик нажатия «Удалить визуальные подарки» в меню чата / профиля."""
        dialog_id = extract_long(data.get("dialog_id", 0))
        if not dialog_id:
            frag = get_last_fragment()
            if frag is not None and hasattr(frag, "getDialogId"):
                dialog_id = extract_long(frag.getDialogId())

        account = get_selected_account()

        # 1. Очистка базы данных SQLite
        self.clean_corrupted_messages(dialog_id)

        # 2. Очистка UI и перезагрузка чата
        def _clear_ui():
            try:
                from org.telegram.messenger import NotificationCenter, MessagesController
                nc = NotificationCenter.getInstance(account)

                frag = get_last_fragment()
                if frag is not None:
                    # Удаляем сообщения из ChatActivity
                    if hasattr(frag, "messages") and frag.messages is not None:
                        try:
                            i = 0
                            while i < frag.messages.size():
                                m = frag.messages.get(i)
                                is_local = False
                                if m is not None:
                                    if hasattr(m, "getId") and m.getId() < 0:
                                        is_local = True
                                    elif hasattr(m, "messageOwner") and m.messageOwner is not None and hasattr(m.messageOwner, "action") and m.messageOwner.action is not None:
                                        act_name = m.messageOwner.action.__class__.__name__
                                        if "StarGift" in act_name or "GramTransfer" in act_name or "GiftPremium" in act_name:
                                            is_local = True
                                if is_local:
                                    frag.messages.remove(i)
                                else:
                                    i += 1

                            if hasattr(frag, "messagesDict") and frag.messagesDict:
                                for dict_idx in range(len(frag.messagesDict)):
                                    d = frag.messagesDict[dict_idx]
                                    if d is not None:
                                        keys_to_remove = []
                                        for k_i in range(d.size()):
                                            key = d.keyAt(k_i)
                                            if key < 0:
                                                keys_to_remove.append(key)
                                        for k in keys_to_remove:
                                            d.remove(k)

                            if hasattr(frag, "chatAdapter") and frag.chatAdapter is not None:
                                frag.chatAdapter.notifyDataSetChanged(True)
                        except Exception as e:
                            self.log(f"Error clearing frag.messages: {e}")

                    # Перезагружаем чат
                    if hasattr(frag, "loadMessages"):
                        try:
                            frag.loadMessages(True)
                        except Exception:
                            pass

                nc.postNotificationName(NotificationCenter.dialogsNeedReload)
                nc.postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_ALL)

                self.show_gift_bulletin(account, "Визуальные подарки удалены! Чат восстановлен.")
            except Exception as e:
                self.log(f"Error in on_clean_gifts_click: {e}")
                self.show_gift_bulletin(account, f"Ошибка очистки: {e}", is_error=True)

        safe_run_on_ui_thread(_clear_ui, 250)

    def on_toggle_gifts_click(self, data: dict):
        """Переключение включения / выключения локальных подарков прямо из 3 точек."""
        current = bool(self.get_setting("intercept_send_gift_sheet", True))
        new_val = not current
        self.set_setting("intercept_send_gift_sheet", new_val)
        account = get_selected_account()
        if new_val:
            self.show_gift_bulletin(account, "🎁 Локальные подарки ВКЛЮЧЕНЫ")
        else:
            self.show_gift_bulletin(account, "❌ Локальные подарки ВЫКЛЮЧЕНЫ")

    # --- Меню чата ---

    def on_chat_menu_gift_click(self, data: dict):
        dialog_id = extract_long(data.get("dialog_id", 0))
        if not dialog_id:
            frag = get_last_fragment()
            if frag is not None and hasattr(frag, "getDialogId"):
                dialog_id = extract_long(frag.getDialogId())
        if not dialog_id:
            return

        def _open_sheet():
            try:
                from org.telegram.ui.Gifts import GiftSheet
                fragment = get_last_fragment()
                if fragment is None:
                    return

                context = fragment.getContext()
                account = fragment.getCurrentAccount()

                sheet = GiftSheet(context, account, dialog_id, None)
                fragment.showDialog(sheet)
            except Exception as e:
                self.log(f"Error opening GiftSheet: {e}")
                acc = get_selected_account()
                self.show_gift_bulletin(acc, f"Ошибка открытия меню: {e}", is_error=True)
                self.send_local_debug_message(acc, dialog_id, f"❌ [LocalGifts]: Ошибка открытия каталога: {e}")

        safe_run_on_ui_thread(_open_sheet)

    def on_chat_menu_gram_click(self, data: dict):
        dialog_id = extract_long(data.get("dialog_id", 0))
        if not dialog_id:
            frag = get_last_fragment()
            if frag is not None and hasattr(frag, "getDialogId"):
                dialog_id = extract_long(frag.getDialogId())
        if not dialog_id:
            return

        account = get_selected_account()
        def _open_or_send():
            try:
                from org.telegram.messenger import MessagesController
                from org.telegram.ui.Wallet import WalletSendEnterAmount
                frag = get_last_fragment()
                user = MessagesController.getInstance(account).getUser(dialog_id)
                if user is not None and frag is not None and hasattr(frag, "presentFragment"):
                    frag.presentFragment(WalletSendEnterAmount(user))
                    return
            except Exception as e:
                self.log(f"Error presenting WalletSendEnterAmount: {e}")

            gram_amount = self._get_custom_gram_balance()
            if gram_amount <= 0:
                gram_amount = 0.498
            nanograms = int(round(min(gram_amount, 10.0) * 1_000_000_000))
            self.send_local_gram_transfer(account, dialog_id, nanograms, "Перевод GRAM")

        safe_run_on_ui_thread(_open_or_send)

    # --- Получение объектов подарков ---

    def get_star_gift(self, account: int) -> Optional[Any]:
        try:
            from org.telegram.ui.Stars import StarsController
            sc = StarsController.getInstance(account)
            if sc.gifts and not sc.gifts.isEmpty():
                mode = self.get_setting("gift_selection_mode", 0)
                if mode == 1:
                    return sc.gifts.get(0)
                else:
                    import random
                    size = sc.gifts.size()
                    idx = random.randint(0, size - 1)
                    return sc.gifts.get(idx)
        except Exception as e:
            self.log(f"Error getting star gift from catalogue: {e}")

        try:
            from org.telegram.tgnet.tl import TL_stars
            from org.telegram.tgnet import TLRPC

            fallback = TL_stars.TL_starGift()
            fallback.id = 1
            fallback.stars = 25
            fallback.title = "Подарок"
            fallback.sticker = TLRPC.TL_document()
            fallback.sticker.id = 1
            fallback.sticker.file_reference = b""
            fallback.sticker.mime_type = "application/x-tgsticker"
            fallback.sticker.attributes = ArrayList()
            fallback.sticker.thumbs = ArrayList()
            fallback.sticker.video_thumbs = ArrayList()
            return fallback
        except Exception as e:
            self.log(f"Error creating fallback gift: {e}")
            return None

    def get_unique_star_gift(self, account: int) -> Optional[Any]:
        try:
            from org.telegram.ui.Stars import StarsController
            sc = StarsController.getInstance(account)
            if hasattr(sc, "uniqueGifts") and sc.uniqueGifts and not sc.uniqueGifts.isEmpty():
                import random
                idx = random.randint(0, sc.uniqueGifts.size() - 1)
                return sc.uniqueGifts.get(idx)
        except Exception:
            pass

        try:
            from org.telegram.tgnet.tl import TL_stars
            from org.telegram.tgnet import TLRPC

            unique_gift = TL_stars.TL_starGiftUnique()
            unique_gift.id = 999999
            unique_gift.title = "Extera Limited"
            unique_gift.slug = "extera-limited"
            unique_gift.num = 1
            unique_gift.availability_total = 100
            unique_gift.availability_issued = 1
            unique_gift.owner_name = "@ka1zen_official"
            unique_gift.attributes = ArrayList()
            unique_gift.model = TLRPC.TL_document()
            unique_gift.model.id = 54321
            unique_gift.model.file_reference = b""
            unique_gift.model.mime_type = "application/x-tgsticker"
            unique_gift.model.attributes = ArrayList()
            unique_gift.model.thumbs = ArrayList()
            unique_gift.model.video_thumbs = ArrayList()
            return unique_gift
        except Exception as e:
            self.log(f"Error creating unique gift: {e}")
            return None

    # --- Создание локальных сообщений в чате ---

    def send_local_debug_message(self, account: int, dialog_id: int, text: str):
        """Отправляет локальное служебное сообщение в чат для информирования пользователя."""
        if not self.get_setting("send_chat_status", True):
            return
        try:
            from org.telegram.tgnet import TLRPC
            from org.telegram.messenger import (
                MessagesController,
                UserConfig,
                MessageObject,
                NotificationCenter
            )
            dialog_id = extract_long(dialog_id)
            if not dialog_id:
                return

            user_config = UserConfig.getInstance(account)
            messages_controller = MessagesController.getInstance(account)
            self_id = user_config.getClientUserId()

            try:
                from org.telegram.tgnet import ConnectionsManager
                current_time = ConnectionsManager.getInstance(account).getCurrentTime()
            except Exception:
                import time
                current_time = int(time.time())
            peer = messages_controller.getPeer(dialog_id)

            message = TLRPC.TL_message()
            message.id = message.local_id = user_config.getNewMessageId()
            message.dialog_id = dialog_id
            message.peer_id = peer
            message.from_id = messages_controller.getPeer(self_id)
            message.date = current_time
            message.message = text
            message.flags = 256
            message.out = True
            message.unread = False
            message.send_state = 0
            message.media = TLRPC.TL_messageMediaEmpty()

            msg_object = MessageObject(account, message, True, False)
            msg_object.wasJustSent = False

            def _push():
                try:
                    frag = get_last_fragment()
                    if frag is not None and hasattr(frag, "messages") and hasattr(frag, "messagesDict"):
                        if frag.messagesDict[0].indexOfKey(message.id) < 0:
                            frag.messagesDict[0].put(message.id, msg_object)
                            frag.messages.add(0, msg_object)
                            if hasattr(frag, "chatAdapter") and frag.chatAdapter is not None:
                                frag.chatAdapter.notifyDataSetChanged(False)
                            if hasattr(frag, "scrollToLastMessage"):
                                frag.scrollToLastMessage(True, False)
                except Exception:
                    pass
            safe_run_on_ui_thread(_push)
        except Exception as e:
            self.log(f"Debug message send error: {e}")

    def send_local_gift(self, account: int, dialog_id: int, gift: Any = None, text_obj: Any = None, anonymous: bool = False, upgrade: Optional[bool] = None, price: int = 0) -> bool:
        """Создаёт и добавляет локальное сервисное сообщение с обычным подарком."""
        try:
            from org.telegram.tgnet import TLRPC
            from org.telegram.messenger import (
                MessagesController,
                UserConfig,
                MessageObject,
                NotificationCenter
            )

            dialog_id = extract_long(dialog_id)
            if not dialog_id:
                self.log("send_local_gift: dialog_id is 0, aborting")
                self.show_gift_bulletin(account, "dialog_id=0, получатель не найден", is_error=True)
                return False

            user_config = UserConfig.getInstance(account)
            messages_controller = MessagesController.getInstance(account)
            notification_center = NotificationCenter.getInstance(account)
            self_id = user_config.getClientUserId()

            if upgrade is None:
                upgrade = bool(self.get_setting("allow_upgrade", True))

            display_stars = price if price > 0 else getattr(gift, "stars", 25)

            final_gift = gift
            if final_gift is None:
                final_gift = self.get_star_gift(account)

            if final_gift is not None and hasattr(final_gift, "stars") and display_stars > 0:
                try:
                    final_gift.stars = display_stars
                except Exception:
                    pass

            try:
                from org.telegram.tgnet import ConnectionsManager
                current_time = ConnectionsManager.getInstance(account).getCurrentTime()
            except Exception:
                import time
                current_time = int(time.time())
            peer = messages_controller.getPeer(dialog_id)
            self_user = messages_controller.getUser(self_id)

            msg_obj = None
            if text_obj is not None:
                if isinstance(text_obj, str):
                    if text_obj.strip():
                        msg_obj = TLRPC.TL_textWithEntities()
                        msg_obj.text = text_obj.strip()
                        msg_obj.entities = ArrayList()
                elif hasattr(text_obj, "text"):
                    msg_obj = text_obj

            action = TLRPC.TL_messageActionStarGift()
            action.gift = final_gift
            action.refunded = False
            action.flags = 0

            if anonymous:
                action.flags |= 1  # FLAG_0 = name_hidden
                action.name_hidden = True

            if not anonymous and self_user is not None:
                action.flags |= (1 << 11)  # FLAG_11 = from_id
                action.from_id = messages_controller.getPeer(self_id)

            # Корректная настройка peer / to_id
            if dialog_id < 0:
                # Канал / супергруппа
                if peer is not None:
                    action.flags |= (1 << 12)  # FLAG_12 = peer
                    action.peer = peer
                    action.saved_id = 0
            else:
                # Личный чат с пользователем: peer НЕ устанавливается чтобы isForChannel был False
                if peer is not None:
                    try:
                        action.to_id = peer
                        action.flags |= (1 << 18)
                    except Exception:
                        pass

            if msg_obj is not None:
                action.flags |= (1 << 1)  # FLAG_1 = message
                action.message = msg_obj

            if upgrade:
                action.flags |= (1 << 10)  # FLAG_10 = can_upgrade
                action.can_upgrade = True

            import random
            message = TLRPC.TL_messageService()
            message.local_id = message.id = user_config.getNewMessageId()
            message.random_id = random.randint(1, 0x7FFFFFFFFFFFFFFF)
            message.dialog_id = dialog_id
            message.peer_id = peer
            message.from_id = messages_controller.getPeer(self_id)
            message.date = current_time
            message.action = action
            message.flags = 256  # MESSAGE_FLAG_HAS_FROM_ID
            message.out = True
            message.unread = False
            message.send_state = 0

            user_config.saveConfig(False)

            try:
                msg_object = MessageObject(account, message, False, True)
            except Exception:
                try:
                    users_map = messages_controller.getUsers()
                    chats_map = messages_controller.getChats()
                    msg_object = MessageObject(account, message, users_map, chats_map, True, False)
                except Exception:
                    msg_object = MessageObject(account, message, True, False)
            msg_object.setType()
            msg_object.wasJustSent = False

            message_objects = ArrayList()
            message_objects.add(msg_object)

            def _update_ui():
                try:
                    frag = get_last_fragment()
                    in_chat = False
                    if frag is not None:
                        if hasattr(frag, "messages") and hasattr(frag, "messagesDict"):
                            try:
                                if frag.messagesDict[0].indexOfKey(message.id) < 0:
                                    frag.messagesDict[0].put(message.id, msg_object)
                                    frag.messages.add(0, msg_object)
                                    if hasattr(frag, "chatAdapter") and frag.chatAdapter is not None:
                                        frag.chatAdapter.notifyDataSetChanged(False)
                                    if hasattr(frag, "scrollToLastMessage"):
                                        frag.scrollToLastMessage(True, False)
                                in_chat = True
                            except Exception as direct_err:
                                self.log(f"Direct UI insert error: {direct_err}")
                        elif frag.__class__.__name__ == "ProfileActivity":
                            try:
                                from android.os import Bundle
                                from org.telegram.ui import ChatActivity
                                layout = frag.getParentLayout()
                                if layout is not None:
                                    args = Bundle()
                                    if dialog_id > 0:
                                        args.putLong("user_id", int(dialog_id))
                                    else:
                                        args.putLong("chat_id", int(-dialog_id))
                                    layout.presentFragment(ChatActivity(args), True)
                                    in_chat = True
                            except Exception as e:
                                self.log(f"Navigation to chat error: {e}")

                    if not in_chat:
                        from java.lang import Long as JavaLong, Boolean as JavaBoolean, Integer as JavaInteger
                        j_did = JavaLong(dialog_id)
                        messages_controller.updateInterfaceWithMessages(dialog_id, message_objects, 0)
                        notification_center.postNotificationName(
                            NotificationCenter.didReceiveNewMessages,
                            j_did,
                            message_objects,
                            JavaBoolean(False),
                            JavaInteger(0)
                        )

                    notification_center.postNotificationName(NotificationCenter.dialogsNeedReload)

                    if self.get_setting("show_bulletin", True):
                        self.show_gift_bulletin(account, f"Локальный подарок отправлен! (-{display_stars} ⭐)")
                except Exception as e:
                    self.log(f"UI update error: {e}")
                    self.show_gift_bulletin(account, f"Ошибка UI: {e}", is_error=True)

            safe_run_on_ui_thread(_update_ui)
            self.log(f"Local star gift successfully created id={message.id} for dialog={dialog_id}")
            return True
        except Exception as e:
            import traceback
            err_tb = traceback.format_exc()
            self.log(f"Error creating local star gift message: {err_tb}")
            self.show_gift_bulletin(account, f"Ошибка отправки подарка: {e}", is_error=True)
            self.send_local_debug_message(account, dialog_id, f"❌ [LocalGifts]: Ошибка отправки подарка: {e}")
            return False

    def send_local_unique_gift(self, account: int, dialog_id: int, gift: Any, message_obj: Any, hide_my_name: bool = False, upgrade: Optional[bool] = None, price: int = 100) -> bool:
        """Создаёт и добавляет локальное сервисное сообщение с уникальным (NFT) подарком."""
        try:
            from org.telegram.tgnet import TLRPC
            from org.telegram.messenger import (
                MessagesController,
                UserConfig,
                MessageObject,
                NotificationCenter
            )

            dialog_id = extract_long(dialog_id)
            if not dialog_id:
                self.log("send_local_unique_gift: dialog_id is 0, aborting")
                self.show_gift_bulletin(account, "dialog_id=0, получатель не найден", is_error=True)
                return False

            user_config = UserConfig.getInstance(account)
            messages_controller = MessagesController.getInstance(account)
            notification_center = NotificationCenter.getInstance(account)
            self_id = user_config.getClientUserId()

            if upgrade is None:
                upgrade = bool(self.get_setting("allow_upgrade", True))
            if not hide_my_name:
                hide_my_name = bool(self.get_setting("hide_my_name", False))

            try:
                from org.telegram.tgnet import ConnectionsManager
                current_time = ConnectionsManager.getInstance(account).getCurrentTime()
            except Exception:
                import time
                current_time = int(time.time())
            peer = messages_controller.getPeer(dialog_id)
            self_user = messages_controller.getUser(self_id)

            msg_obj = None
            if message_obj is not None:
                if isinstance(message_obj, str):
                    if message_obj.strip():
                        msg_obj = TLRPC.TL_textWithEntities()
                        msg_obj.text = message_obj.strip()
                        msg_obj.entities = ArrayList()
                elif hasattr(message_obj, "text"):
                    msg_obj = message_obj

            action = TLRPC.TL_messageActionStarGiftUnique()
            action.gift = gift
            action.refunded = False
            action.flags = 0
            action.upgrade = bool(upgrade)
            action.name_hidden = bool(hide_my_name)

            if upgrade:
                action.flags |= (1 << 0)

            if hide_my_name:
                action.flags |= (1 << 17)

            if not hide_my_name and self_user is not None:
                action.flags |= (1 << 6)
                action.from_id = messages_controller.getPeer(self_id)

            if dialog_id < 0:
                if peer is not None:
                    action.flags |= (1 << 7)
                    action.peer = peer
                    action.saved_id = 0
            else:
                if peer is not None:
                    try:
                        action.to_id = peer
                        action.flags |= (1 << 18)
                    except Exception:
                        pass

            if msg_obj is not None:
                action.flags |= (1 << 18)
                action.message = msg_obj

            import random
            message = TLRPC.TL_messageService()
            message.local_id = message.id = user_config.getNewMessageId()
            message.random_id = random.randint(1, 0x7FFFFFFFFFFFFFFF)
            message.dialog_id = dialog_id
            message.peer_id = peer
            message.from_id = messages_controller.getPeer(self_id)
            message.date = current_time
            message.action = action
            message.flags = 256
            message.out = True
            message.unread = False
            message.send_state = 0

            user_config.saveConfig(False)

            try:
                msg_object = MessageObject(account, message, False, True)
            except Exception:
                try:
                    users_map = messages_controller.getUsers()
                    chats_map = messages_controller.getChats()
                    msg_object = MessageObject(account, message, users_map, chats_map, True, False)
                except Exception:
                    msg_object = MessageObject(account, message, True, False)
            msg_object.setType()
            msg_object.wasJustSent = False

            message_objects = ArrayList()
            message_objects.add(msg_object)

            def _update_ui():
                try:
                    frag = get_last_fragment()
                    in_chat = False
                    if frag is not None:
                        if hasattr(frag, "messages") and hasattr(frag, "messagesDict"):
                            try:
                                if frag.messagesDict[0].indexOfKey(message.id) < 0:
                                    frag.messagesDict[0].put(message.id, msg_object)
                                    frag.messages.add(0, msg_object)
                                    if hasattr(frag, "chatAdapter") and frag.chatAdapter is not None:
                                        frag.chatAdapter.notifyDataSetChanged(False)
                                    if hasattr(frag, "scrollToLastMessage"):
                                        frag.scrollToLastMessage(True, False)
                                in_chat = True
                            except Exception as direct_err:
                                self.log(f"Direct UI insert error: {direct_err}")
                        elif frag.__class__.__name__ == "ProfileActivity":
                            try:
                                from android.os import Bundle
                                from org.telegram.ui import ChatActivity
                                layout = frag.getParentLayout()
                                if layout is not None:
                                    args = Bundle()
                                    if dialog_id > 0:
                                        args.putLong("user_id", int(dialog_id))
                                    else:
                                        args.putLong("chat_id", int(-dialog_id))
                                    layout.presentFragment(ChatActivity(args), True)
                                    in_chat = True
                            except Exception as e:
                                self.log(f"Navigation to chat error: {e}")

                    if not in_chat:
                        from java.lang import Long as JavaLong, Boolean as JavaBoolean, Integer as JavaInteger
                        j_did = JavaLong(dialog_id)
                        messages_controller.updateInterfaceWithMessages(dialog_id, message_objects, 0)
                        notification_center.postNotificationName(
                            NotificationCenter.didReceiveNewMessages,
                            j_did,
                            message_objects,
                            JavaBoolean(False),
                            JavaInteger(0)
                        )

                    notification_center.postNotificationName(NotificationCenter.dialogsNeedReload)

                    if self.get_setting("show_bulletin", True):
                        self.show_gift_bulletin(account, f"Локальный NFT подарок отправлен! (-{price} ⭐)")
                except Exception as e:
                    self.log(f"UI update error (NFT): {e}")
                    self.show_gift_bulletin(account, f"Ошибка UI: {e}", is_error=True)

            safe_run_on_ui_thread(_update_ui)
            self.log(f"Local NFT gift successfully created id={message.id} for dialog={dialog_id}")
            return True
        except Exception as e:
            import traceback
            err_tb = traceback.format_exc()
            self.log(f"Error creating local NFT gift message: {err_tb}")
            self.show_gift_bulletin(account, f"Ошибка отправки NFT подарка: {e}", is_error=True)
            self.send_local_debug_message(account, dialog_id, f"❌ [LocalGifts]: Ошибка NFT: {e}")
            return False

    def send_local_premium_gift(self, account: int, dialog_id: int, months: int = 3, text_obj: Any = None, price: int = 1000) -> bool:
        """Создаёт и добавляет локальное сервисное сообщение с подарком Telegram Premium."""
        try:
            from org.telegram.tgnet import TLRPC
            from org.telegram.messenger import (
                MessagesController,
                UserConfig,
                MessageObject,
                NotificationCenter
            )

            dialog_id = extract_long(dialog_id)
            if not dialog_id:
                self.log("send_local_premium_gift: dialog_id is 0, aborting")
                self.show_gift_bulletin(account, "dialog_id=0, получатель не найден", is_error=True)
                return False

            user_config = UserConfig.getInstance(account)
            messages_controller = MessagesController.getInstance(account)
            notification_center = NotificationCenter.getInstance(account)
            self_id = user_config.getClientUserId()

            try:
                from org.telegram.tgnet import ConnectionsManager
                current_time = ConnectionsManager.getInstance(account).getCurrentTime()
            except Exception:
                import time
                current_time = int(time.time())
            peer = messages_controller.getPeer(dialog_id)

            msg_obj = None
            if text_obj is not None:
                if isinstance(text_obj, str):
                    if text_obj.strip():
                        msg_obj = TLRPC.TL_textWithEntities()
                        msg_obj.text = text_obj.strip()
                        msg_obj.entities = ArrayList()
                elif hasattr(text_obj, "text"):
                    msg_obj = text_obj

            action = TLRPC.TL_messageActionGiftPremium()
            action.currency = "XTR"
            action.amount = price
            action.months = months
            action.days = months * 30
            action.flags = 0

            if msg_obj is not None:
                action.flags |= 2  # FLAG_1 = message
                action.message = msg_obj

            import random
            message = TLRPC.TL_messageService()
            message.local_id = message.id = user_config.getNewMessageId()
            message.random_id = random.randint(1, 0x7FFFFFFFFFFFFFFF)
            message.dialog_id = dialog_id
            message.peer_id = peer
            message.from_id = messages_controller.getPeer(self_id)
            message.date = current_time
            message.action = action
            message.flags = 256
            message.out = True
            message.unread = False
            message.send_state = 0

            user_config.saveConfig(False)

            try:
                msg_object = MessageObject(account, message, False, True)
            except Exception:
                try:
                    users_map = messages_controller.getUsers()
                    chats_map = messages_controller.getChats()
                    msg_object = MessageObject(account, message, users_map, chats_map, True, False)
                except Exception:
                    msg_object = MessageObject(account, message, True, False)
            msg_object.setType()
            msg_object.wasJustSent = False

            message_objects = ArrayList()
            message_objects.add(msg_object)

            def _update_ui():
                try:
                    frag = get_last_fragment()
                    in_chat = False
                    if frag is not None:
                        if hasattr(frag, "messages") and hasattr(frag, "messagesDict"):
                            try:
                                if frag.messagesDict[0].indexOfKey(message.id) < 0:
                                    frag.messagesDict[0].put(message.id, msg_object)
                                    frag.messages.add(0, msg_object)
                                    if hasattr(frag, "chatAdapter") and frag.chatAdapter is not None:
                                        frag.chatAdapter.notifyDataSetChanged(False)
                                    if hasattr(frag, "scrollToLastMessage"):
                                        frag.scrollToLastMessage(True, False)
                                in_chat = True
                            except Exception as direct_err:
                                self.log(f"Direct UI insert error: {direct_err}")
                        elif frag.__class__.__name__ == "ProfileActivity":
                            try:
                                from android.os import Bundle
                                from org.telegram.ui import ChatActivity
                                layout = frag.getParentLayout()
                                if layout is not None:
                                    args = Bundle()
                                    if dialog_id > 0:
                                        args.putLong("user_id", int(dialog_id))
                                    else:
                                        args.putLong("chat_id", int(-dialog_id))
                                    layout.presentFragment(ChatActivity(args), True)
                                    in_chat = True
                            except Exception as e:
                                self.log(f"Navigation to chat error: {e}")

                    if not in_chat:
                        from java.lang import Long as JavaLong, Boolean as JavaBoolean, Integer as JavaInteger
                        j_did = JavaLong(dialog_id)
                        messages_controller.updateInterfaceWithMessages(dialog_id, message_objects, 0)
                        notification_center.postNotificationName(
                            NotificationCenter.didReceiveNewMessages,
                            j_did,
                            message_objects,
                            JavaBoolean(False),
                            JavaInteger(0)
                        )

                    notification_center.postNotificationName(NotificationCenter.dialogsNeedReload)

                    if self.get_setting("show_bulletin", True):
                        self.show_gift_bulletin(account, f"Локальная подписка Premium ({months} мес.) подарена! (-{price} ⭐)")
                except Exception as e:
                    self.log(f"UI update error (Premium): {e}")
                    self.show_gift_bulletin(account, f"Ошибка UI: {e}", is_error=True)

            safe_run_on_ui_thread(_update_ui)
            self.log(f"Local Premium gift successfully created id={message.id} for dialog={dialog_id}")
            return True
        except Exception as e:
            import traceback
            err_tb = traceback.format_exc()
            self.log(f"Error creating local Premium gift message: {err_tb}")
            self.show_gift_bulletin(account, f"Ошибка отправки Premium: {e}", is_error=True)
            self.send_local_debug_message(account, dialog_id, f"❌ [LocalGifts]: Ошибка Premium: {e}")
            return False

    def send_local_gram_transfer(self, account: int, dialog_id: int, amount_nanograms: int, comment: str = "") -> bool:
        """Создаёт и добавляет локальное сервисное сообщение с переводом GRAM (Деньги)."""
        try:
            from org.telegram.tgnet import TLRPC
            from org.telegram.messenger import (
                MessagesController,
                UserConfig,
                MessageObject,
                NotificationCenter
            )

            dialog_id = extract_long(dialog_id)
            if not dialog_id:
                self.log("send_local_gram_transfer: dialog_id is 0, aborting")
                self.show_gift_bulletin(account, "dialog_id=0, получатель не найден", is_error=True)
                return False

            user_config = UserConfig.getInstance(account)
            messages_controller = MessagesController.getInstance(account)
            notification_center = NotificationCenter.getInstance(account)
            self_id = user_config.getClientUserId()

            try:
                from org.telegram.tgnet import ConnectionsManager
                current_time = ConnectionsManager.getInstance(account).getCurrentTime()
            except Exception:
                import time
                current_time = int(time.time())
            peer = messages_controller.getPeer(dialog_id)

            action = TLRPC.TL_messageActionGramTransfer()
            action.amount = amount_nanograms
            action.peer_address = str(self.get_setting("custom_wallet_address", "UQCU-XOSZABACNVY2SQ9HBM1UURLUG2ZAPSMDNWB7CYABS2H")).strip()
            action.comment = comment.strip() if comment else None
            action.comment_encrypted = False
            action.comment_encrypted_preparing = False

            import random
            message = TLRPC.TL_messageService()
            message.local_id = message.id = user_config.getNewMessageId()
            message.random_id = random.randint(1, 0x7FFFFFFFFFFFFFFF)
            action.transaction_id = f"local_tx_{message.id}"
            message.dialog_id = dialog_id
            message.peer_id = peer
            message.from_id = messages_controller.getPeer(self_id)
            message.date = current_time
            message.action = action
            message.flags = 256
            message.out = True
            message.unread = False
            message.send_state = 0

            user_config.saveConfig(False)

            # Добавляем транзакцию в историю GramWallet
            try:
                from org.telegram.ui.Wallet import GramWallet
                from org.telegram.tgnet.tl import TL_wallet
                wallet = GramWallet.getInstance(account)
                tx = TL_wallet.walletTransaction()
                tx.id = action.transaction_id
                tx.incoming = False
                tx.pending = False
                tx.comment = action.comment
                tx.date = current_time
                tx.amount = amount_nanograms
                user_obj = messages_controller.getUser(dialog_id)
                tx.peer = GramWallet.createRecipientPeer(user_obj, action.peer_address, None)
                tx_list = wallet.getTransactions()
                if tx_list is not None:
                    tx_list.allTransactions.add(0, tx)
                    tx_list.transactions.add(0, tx)
                    tx_list.updatedTransactions()
                    tx_list.notifyUpdate()
            except Exception as tx_err:
                self.log(f"Error adding tx to GramWallet history: {tx_err}")

            try:
                msg_object = MessageObject(account, message, False, True)
            except Exception:
                try:
                    users_map = messages_controller.getUsers()
                    chats_map = messages_controller.getChats()
                    msg_object = MessageObject(account, message, users_map, chats_map, True, False)
                except Exception:
                    msg_object = MessageObject(account, message, True, False)
            msg_object.setType()
            msg_object.wasJustSent = False

            message_objects = ArrayList()
            message_objects.add(msg_object)

            def _update_ui():
                try:
                    frag = get_last_fragment()
                    in_chat = False
                    if frag is not None:
                        if hasattr(frag, "messages") and hasattr(frag, "messagesDict"):
                            try:
                                if frag.messagesDict[0].indexOfKey(message.id) < 0:
                                    frag.messagesDict[0].put(message.id, msg_object)
                                    frag.messages.add(0, msg_object)
                                    if hasattr(frag, "chatAdapter") and frag.chatAdapter is not None:
                                        frag.chatAdapter.notifyDataSetChanged(False)
                                    if hasattr(frag, "scrollToLastMessage"):
                                        frag.scrollToLastMessage(True, False)
                                in_chat = True
                            except Exception as direct_err:
                                self.log(f"Direct UI insert error: {direct_err}")
                        elif frag.__class__.__name__ == "ProfileActivity":
                            try:
                                from android.os import Bundle
                                from org.telegram.ui import ChatActivity
                                layout = frag.getParentLayout()
                                if layout is not None:
                                    args = Bundle()
                                    if dialog_id > 0:
                                        args.putLong("user_id", int(dialog_id))
                                    else:
                                        args.putLong("chat_id", int(-dialog_id))
                                    layout.presentFragment(ChatActivity(args), True)
                                    in_chat = True
                            except Exception as e:
                                self.log(f"Navigation to chat error: {e}")

                    if not in_chat:
                        from java.lang import Long as JavaLong, Boolean as JavaBoolean, Integer as JavaInteger
                        j_did = JavaLong(dialog_id)
                        messages_controller.updateInterfaceWithMessages(dialog_id, message_objects, 0)
                        notification_center.postNotificationName(
                            NotificationCenter.didReceiveNewMessages,
                            j_did,
                            message_objects,
                            JavaBoolean(False),
                            JavaInteger(0)
                        )

                    notification_center.postNotificationName(NotificationCenter.dialogsNeedReload)

                    self.notify_wallet_updated(account)

                    grams_display = amount_nanograms / 1_000_000_000.0
                    if self.get_setting("show_bulletin", True):
                        self.show_gift_bulletin(account, f"Перевод {grams_display:g} GRAM отправлен!")
                except Exception as e:
                    self.log(f"UI update error (GRAM): {e}")
                    self.show_gift_bulletin(account, f"Ошибка UI: {e}", is_error=True)

            safe_run_on_ui_thread(_update_ui)

            if self.get_setting("deduct_visual_gram", True):
                grams_float = amount_nanograms / 1_000_000_000.0
                self._deduct_custom_gram(grams_float)

            self.log(f"Local GRAM transfer created id={message.id} for dialog={dialog_id}")
            return True
        except Exception as e:
            import traceback
            err_tb = traceback.format_exc()
            self.log(f"Error creating local GRAM transfer message: {err_tb}")
            self.show_gift_bulletin(account, f"Ошибка перевода GRAM: {e}", is_error=True)
            self.send_local_debug_message(account, dialog_id, f"❌ [LocalGifts]: Ошибка GRAM: {e}")
            return False

    def show_gift_bulletin(self, account: int, text: str, is_error: bool = False):
        def _show():
            title = "⚠️ Ошибка LocalGifts" if is_error else "🎁 LocalGifts"
            try:
                from org.telegram.ui.Components import BulletinFactory
                fragment = get_last_fragment()
                if fragment is not None:
                    bf = BulletinFactory.of(fragment)
                else:
                    bf = BulletinFactory.global_()
                bf.createSimpleBulletin(title, text).show()
            except Exception:
                try:
                    from android.widget import Toast
                    from org.telegram.messenger import ApplicationLoader
                    Toast.makeText(ApplicationLoader.applicationContext, f"{title}: {text}", Toast.LENGTH_LONG).show()
                except Exception:
                    pass
        safe_run_on_ui_thread(_show)
