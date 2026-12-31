# exteraGram plugin: Magic Compliments ✨ by @ka1zen_official
# Aesthetic, clean typewriter compliments in Telegram chats.
# Curated 462 Russian adjectives from "Ахуенная" to "Ясная".
# Minimalist design without cluttered debug text, brackets, or glitchy blocks.

import random
import time
import threading
from typing import Any, List, Optional

from base_plugin import BasePlugin, HookResult, HookStrategy, MenuItemData, MenuItemType
from client_utils import get_selected_account, get_last_fragment, edit_message
from android_utils import run_on_ui_thread
from ui.settings import Switch, Header, Divider, Input, Selector

__id__ = "magic_compliments"
__name__ = "Магические комплименты ✨"
__description__ = (
    "Эстетичная живая печать комплиментов по буквам в реальном времени. "
    "Чистый минималистичный дизайн, 462 отборных комплимента, два режима: "
    "быстрая карусель или построчный свиток."
)
__author__ = "@ka1zen_official"
__version__ = "1.3.0"
__icon__ = "exteraPlugins/1"
__app_version__ = ">=13.0.0"
__sdk_version__ = ">=1.4.0"

# --- Словарь из 462 отборных комплиментов-прилагательных ---

WORDS_462 = (
    "Ахуенная", "Беззаботная", "Безукоризненная", "Безупречная", "Белая", "Бескорыстная", "Беспечная", "Бесподобная",
    "Бесценная", "Бесшабашная", "Благодарная", "Благополучная", "Благословенная", "Благоухающая", "Блаженная", "Блестящая",
    "Блистательная", "Богичная", "Богоподобная", "Бодрая", "Божественная", "Бойкая", "Болеутоляющая", "Бомбезная",
    "Бриллиантовая", "Броская", "Будоражащая", "Бурная", "Бывалая", "Ванильная", "Вдохновенная", "Вежливая",
    "Вездесущая", "Великая", "Великодушная", "Великолепная", "Верная", "Весёлая", "Ветреная", "Взрывная",
    "Видная", "Вкусная", "Влюбленная", "Влюбчивая", "Внимательная", "Возбуждающая", "Воздушная", "Волнительная",
    "Волшебная", "Вольная", "Воспламеняющая", "Восприимчивая", "Восторженная", "Восхитительная", "Впечатлительная", "Впечатляющая",
    "Всезнающая", "Всемогущая", "Вспыльчивая", "Выносливая", "Галактическая", "Гармоничная", "Гениальная", "Гибкая",
    "Гипнотическая", "Гладкая", "Гламурная", "Гонористая", "Гордая", "Горячая", "Гостеприимная", "Грандиозная",
    "Грациозная", "Дальновидная", "Девственная", "Деликатная", "Деловая", "Дерзкая", "Дивная", "Диковинная",
    "Дипломатичная", "Добрая", "Добродушная", "Доброжелательная", "Добропорядочная", "Добросердечная", "Доверчивая", "Долгожданная",
    "Дорогая", "Драгоценная", "Дружелюбная", "Дружная", "Дурманящая", "Душевная", "Душистая", "Единственная",
    "Ежевичная", "Естественная", "Жаркая", "Жгучая", "Желанная", "Жемчужная", "Женственная", "Живительная",
    "Живописная", "Животворящая", "Живучая", "Жизненная", "Жизнерадостная", "Забавная", "Заботливая", "Заводная",
    "Завораживающая", "Загадочная", "Заговорчивая", "Загорелая", "Задиристая", "Зажигательная", "Зажиточная", "Заманчивая",
    "Замечательная", "Застенчивая", "Затейная", "Звездная", "Знойная", "Золотая", "Золотистая", "Игривая",
    "Игристая", "Идеальная", "Избирательная", "Изобретательная", "Изумительная", "Изумрудная", "Изысканная", "Изящная",
    "Императорская", "Импульсивная", "Индивидуальная", "Инициативная", "Интригующая", "Ироничная", "Исключительная", "Искренняя",
    "Искромётная", "Искрящаяся", "Искусная", "Искушённая", "Кавайная", "Капризная", "Карамельная", "Карнавальная",
    "Кипучая", "Классная", "Клевая", "Коварная", "Кокетливая", "Кокосовая", "Колдовская", "Колыбельная",
    "Коммуникабельная", "Конфетная", "Королевская", "Космическая", "Красивая", "Красноречивая", "Креативная", "Крышесносная",
    "Кудрявая", "Кустодиевская", "Ласковая", "Легкая", "Либеральная", "Лилейная", "Лиричная", "Лихая",
    "Лунная", "Лучезарная", "Лучистая", "Лучшая", "Любвеобильная", "Любезная", "Любимая", "Любопытная",
    "Магическая", "Манящая", "Мармеладная", "Медовая", "Меланхоличная", "Мелодичная", "Мерцающая", "Мечтательная",
    "Милая", "Милосердная", "Миниатюрная", "Мистическая", "Модная", "Мудрая", "Мужественная", "Музыкальная",
    "Мягонькая", "Мятежная", "Наблюдательная", "Напористая", "Настоящая", "Невероятная", "Невозможная", "Невообразимая",
    "Недоступная", "Нежная", "Незабвенная", "Незабываемая", "Незаменимая", "Незаурядная", "Неземная", "Неизученная",
    "Ненаглядная", "Необходимая", "Необыкновенная", "Необычайная", "Неописуемая", "Неординарная", "Неотразимая", "Неповторимая",
    "Неподдающаяся", "Неподкупная", "Неподражаемая", "Непоколебимая", "Непокорная", "Непосредственная", "Непостижимая", "Непостоянная",
    "Непревзойденная", "Непредсказуемая", "Непринужденная", "Несгибаемая", "Несдающаяся", "Несломленная", "Неуловимая", "Нимфоподобная",
    "Новая", "Нормальная", "Норовливая", "Няшная", "Обалденная", "Обаятельная", "Обворожительная", "Обескураживающая",
    "Обжигающая", "Обожаемая", "Обольстительная", "Оглушительная", "Огненная", "Одаренная", "Одурманивающая", "Озорная",
    "Окрылённая", "Окрыляющая", "Онегинская", "Оптимистичная", "Ослепительная", "Осторожная", "Острая", "Остроумная",
    "Отважная", "Отзывчивая", "Откровенная", "Открытая", "Отличная", "Отменная", "Отпадная", "Отрезвляющая",
    "Отходчивая", "Отчаянная", "Офигительная", "Очаровательная", "Ошеломительная", "Пёстрая", "Платиновая", "Победоносная",
    "Понимающая", "Поразительная", "Порхающая", "Порывистая", "Потрясающая", "Потрясная", "Поэтичная", "Правильная",
    "Прагматичная", "Праздничная", "Практичная", "Представительная", "Прекрасная", "Прелестная", "Премудрая", "Привлекательная",
    "Пригожая", "Прикольная", "Прилежная", "Примерная", "Приоритетная", "Притягательная", "Приятная", "Проницательная",
    "Простая", "Простоволосая", "Профессиональная", "Прянистая", "Пушистая", "Пылкая", "Пышная", "Пьянящая",
    "Радостная", "Радушная", "Разговорчивая", "Разносторонняя", "Разноцветная", "Ранимая", "Раскрепощённая", "Располагающая",
    "Ревнивая", "Редкая", "Решительная", "Рисковая", "Ритмичная", "Розовая", "Роковая", "Романтичная",
    "Роскошная", "Самая-Самая", "Самобытная", "Самоотверженная", "Самоцветная", "Сверкающая", "Светлая", "Светская",
    "Своевольная", "Своенравная", "Сердечная", "Серебристая", "Серебряная", "Серьезная", "Сильная", "Симпатичная",
    "Сияющая", "Сказочная", "Скромная", "Скрупулёзная", "Славная", "Сладенькая", "Сладкая", "Сладкоголосая",
    "Смелая", "Смешливая", "Сногсшибательная", "Соблазнительная", "Совершенная", "Сознательная", "Сокровенная", "Сокрушительная",
    "Солнечная", "Сообразительная", "Спокойная", "Спортивная", "Способная", "Статная", "Стильная", "Стойкая",
    "Страстная", "Стремительная", "Стройная", "Судьбоносная", "Суеверная", "Сумасшедшая", "Суперская", "Таинственная",
    "Тайная", "Тактичная", "Талантливая", "Творческая", "Темпераментная", "Толковая", "Тонизирующая", "Требовательная",
    "Трепетная", "Трогательная", "Тургеневская", "Убедительная", "Уважительная", "Уверенная", "Увлеченная", "Удачливая",
    "Удивительная", "Улыбчивая", "Умелая", "Умиротворённая", "Умиротворяющая", "Умная", "Умненькая", "Умопомрачительная",
    "Уникальная", "Упоительная", "Упорная", "Упрямая", "Ураганная", "Усердная", "Утончённая", "Уютная",
    "Фантастическая", "Фантастичная", "Фатальная", "Феерическая", "Фееричная", "Феноменальная", "Фигуристая", "Фигурная",
    "Фирменная", "Флиртующая", "Фотогеничная", "Хлебосольная", "Хозяйственная", "Холеная", "Хорошая", "Храбрая",
    "Хрупкая", "Царственная", "Цветущая", "Целеустремлённая", "Целительная", "Чарующая", "Человечная", "Честная",
    "Честолюбивая", "Чистая", "Чистосердечная", "Чувственная", "Чудесная", "Чудная", "Чудодейственная", "Чуткая",
    "Шаловливая", "Шальная", "Шикарная", "Шикующая", "Шипучая", "Шокирующая", "Шустрая", "Щекотливая",
    "Щепетильная", "Экстравагантная", "Элегантная", "Эмансипированная", "Эмоциональная", "Энергичная", "Эталонная", "Эффективная",
    "Эффектная", "Юморная", "Юная", "Ягодная", "Яркая", "Ясная"
)

MARKERS = ["❤️", "✨", "•", ""]
HEADERS = ["Ты самая:", "Ты у меня самая:", "Ты:", ""]
FOOTERS = ["Люблю тебя ❤️", "Ты лучшая ✨", ""]


def get_letter_steps(word: str) -> List[str]:
    """Генерирует аккуратные шаги печати по буквам."""
    n = len(word)
    if n <= 4:
        return [word[:2], word]
    elif n <= 7:
        return [word[:2], word[:4], word]
    elif n <= 10:
        return [word[:2], word[:5], word[:8], word]
    else:
        return [word[:3], word[:6], word[:10], word]


class MagicComplimentsPlugin(BasePlugin):
    """Плагин живой анимации комплиментов в чате."""

    def on_plugin_load(self):
        try:
            self.add_on_send_message_hook()
            self.log("MagicCompliments: on_send_message_hook registered")
        except Exception as e:
            self.log(f"Error registering send hook: {e}")

        try:
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="💖 Комплименты (Карусель)",
                item_id="menu_comp_mode1",
                on_click=self.on_menu_comp_mode1_click,
                icon="msg_heart",
            ))
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="✨ Комплименты (Построчно)",
                item_id="menu_comp_mode2",
                on_click=self.on_menu_comp_mode2_click,
                icon="msg_list",
            ))
        except Exception as e:
            self.log(f"Error adding chat menu items: {e}")

    def create_settings(self):
        return [
            Header("Магические комплименты ✨"),
            Switch(
                key="enabled",
                text="Включить плагин",
                default=True,
                subtext="Реагировать на команды .comp и кнопки меню в чатах",
            ),
            Selector(
                key="default_mode",
                text="Режим по умолчанию",
                default=0,
                items=[
                    "Режим 1: Карусель (замена на месте)",
                    "Режим 2: Построчный (свиток-список)"
                ],
                icon="msg_settings",
            ),
            Input(
                key="compliments_count",
                text="Количество комплиментов",
                default="12",
                subtext="Сколько слов выводить (по умолчанию 12)",
            ),
            Divider(),
            Header("Оформление списка"),
            Selector(
                key="marker_style",
                text="Маркер перед словами",
                default=0,
                items=[
                    "❤️ Красное сердечко",
                    "✨ Искорка",
                    "• Минималистичная точка",
                    "Без маркера (чистые слова)"
                ],
                icon="msg_heart",
            ),
            Selector(
                key="header_style",
                text="Заголовок финала",
                default=0,
                items=[
                    "«Ты самая:»",
                    "«Ты у меня самая:»",
                    "«Ты:»",
                    "Без заголовка"
                ],
            ),
            Selector(
                key="footer_style",
                text="Подпись в финале",
                default=0,
                items=[
                    "«Люблю тебя ❤️»",
                    "«Ты лучшая ✨»",
                    "Без подписи"
                ],
            ),
            Divider(),
            Header("Скорость анимации"),
            Input(
                key="word_delay",
                text="Пауза между комплиментами (сек)",
                default="0.55",
                subtext="Время показа каждого слова перед следующим (по умолчанию 0.55 сек)",
            ),
        ]

    def _select_words(self, count: int) -> List[str]:
        pool = list(WORDS_462)
        random.shuffle(pool)
        return pool[:count]

    def _get_marker(self) -> str:
        idx = self.get_setting("marker_style", 0)
        if 0 <= idx < len(MARKERS):
            return MARKERS[idx]
        return "❤️"

    def _get_header(self) -> str:
        idx = self.get_setting("header_style", 0)
        if 0 <= idx < len(HEADERS):
            return HEADERS[idx]
        return "Ты самая:"

    def _get_footer(self) -> str:
        idx = self.get_setting("footer_style", 0)
        if 0 <= idx < len(FOOTERS):
            return FOOTERS[idx]
        return "Люблю тебя ❤️"

    def _get_delay(self, override_delay: Optional[float] = None) -> float:
        if override_delay is not None and override_delay > 0:
            return max(0.3, min(3.0, override_delay))
        try:
            val = float(str(self.get_setting("word_delay", "0.55")).strip().replace(",", "."))
            if 0.2 <= val <= 4.0:
                return val
        except Exception:
            pass
        return 0.55

    def _safe_edit(self, msg_obj: Any, text: str, account: int):
        try:
            edit_message(msg_obj, text=text, account=account)
        except Exception as e:
            self.log(f"safe_edit error: {e}")

    # --- Режим 1: Карусель (замена на месте) ---

    def _run_carousel(self, account: int, msg_obj: Any, count: int, delay: float):
        words = self._select_words(count)
        marker = self._get_marker()
        header = self._get_header()
        footer = self._get_footer()

        for word in words:
            steps = get_letter_steps(word)

            # 1. Быстрая печать по буквам
            for step in steps[:-1]:
                self._safe_edit(msg_obj, step, account)
                time.sleep(0.08)

            # 2. Полное слово
            full_word = f"{word} {marker}".strip() if marker else word
            self._safe_edit(msg_obj, full_word, account)
            time.sleep(delay)

        # 3. Финал: чистый эстетичный список всех слов
        list_lines = [f"{marker} {w}".strip() for w in words]
        final_parts = []
        if header:
            final_parts.append(header)
        final_parts.append("\n".join(list_lines))
        if footer:
            final_parts.append(footer)

        final_text = "\n\n".join(final_parts)
        self._safe_edit(msg_obj, final_text, account)
        self.log(f"Clean carousel finished ({count} words)")

    # --- Режим 2: Построчный свиток (строка за строкой) ---

    def _run_scroll(self, account: int, msg_obj: Any, count: int, delay: float):
        words = self._select_words(count)
        marker = self._get_marker()
        header = self._get_header()
        footer = self._get_footer()

        accumulated = []

        for word in words:
            steps = get_letter_steps(word)
            prefix = "\n".join(accumulated) + "\n" if accumulated else ""

            # 1. Быстрая печать текущей строки
            for step in steps[:-1]:
                line_preview = f"{marker} {step}".strip() if marker else step
                self._safe_edit(msg_obj, prefix + line_preview, account)
                time.sleep(0.08)

            # 2. Фиксация полной строки
            full_line = f"{marker} {word}".strip() if marker else word
            accumulated.append(full_line)
            self._safe_edit(msg_obj, "\n".join(accumulated), account)
            time.sleep(delay)

        # 3. Финал с заголовком и подписью
        final_parts = []
        if header:
            final_parts.append(header)
        final_parts.append("\n".join(accumulated))
        if footer:
            final_parts.append(footer)

        final_text = "\n\n".join(final_parts)
        self._safe_edit(msg_obj, final_text, account)
        self.log(f"Clean scroll finished ({count} words)")

    # --- Фоновый поток ---

    def _start_animation_thread(self, account: int, dialog_id: int, mode: int, count: int, override_delay: Optional[float] = None):
        def _worker():
            time.sleep(0.25)
            msg_obj = None

            for _ in range(25):
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "messages") and frag.messages:
                    try:
                        for i in range(min(6, frag.messages.size())):
                            m = frag.messages.get(i)
                            if m is not None and m.isOut():
                                txt = str(m.messageOwner.message or "")
                                if "❤️" in txt or "✨" in txt:
                                    msg_obj = m
                                    break
                    except Exception:
                        pass
                if msg_obj is not None:
                    break
                time.sleep(0.1)

            if msg_obj is None:
                try:
                    from client_utils import get_messages_controller
                    mc = get_messages_controller(account)
                    msgs = mc.dialogMessage.get(dialog_id)
                    if msgs and not msgs.isEmpty():
                        for i in range(msgs.size()):
                            m = msgs.get(i)
                            if m is not None and m.isOut():
                                msg_obj = m
                                break
                except Exception:
                    pass

            if msg_obj is None:
                self.log("Could not locate outgoing start message for compliments")
                return

            for _ in range(20):
                if msg_obj.getId() > 0 and not msg_obj.isSending():
                    break
                time.sleep(0.1)

            delay = self._get_delay(override_delay)

            if mode == 1:
                self._run_carousel(account, msg_obj, count, delay)
            else:
                self._run_scroll(account, msg_obj, count, delay)

        threading.Thread(target=_worker, daemon=True).start()

    # --- Хук отправки сообщений ---

    def on_send_message_hook(self, account: int, params: Any) -> HookResult:
        if not self.get_setting("enabled", True):
            return HookResult()

        try:
            msg = getattr(params, "message", None)
            if not msg:
                return HookResult()

            text = str(msg).strip()
            triggers = (".comp", "/comp", ".комплимент", "/комплимент", ".love", "/love")
            matched_trigger = None
            for t in triggers:
                if text == t or text.startswith(t + " "):
                    matched_trigger = t
                    break

            if not matched_trigger:
                return HookResult()

            parts = text.split()
            default_mode_setting = self.get_setting("default_mode", 0)
            mode = 1 if default_mode_setting == 0 else 2

            try:
                count = int(str(self.get_setting("compliments_count", "12")).strip())
            except Exception:
                count = 12

            override_delay = None

            for arg in parts[1:]:
                if arg in ("1", "2") and mode == (1 if default_mode_setting == 0 else 2):
                    mode = int(arg)
                else:
                    try:
                        if "." in arg or "," in arg:
                            override_delay = float(arg.replace(",", "."))
                        else:
                            val = int(arg)
                            if val in (1, 2) and parts.index(arg) == 1:
                                mode = val
                            else:
                                count = val
                    except ValueError:
                        pass

            count = max(3, min(30, count))
            dialog_id = getattr(params, "peer", 0)

            # Чистый маячок сердечко
            params.message = "❤️"

            self._start_animation_thread(account, dialog_id, mode, count, override_delay)
            return HookResult(strategy=HookStrategy.MODIFY, params=params)
        except Exception as e:
            self.log(f"Error in on_send_message_hook: {e}")
            return HookResult()

    # --- Пункты меню чата ---

    def on_menu_comp_mode1_click(self, data: dict):
        self._trigger_from_menu(data, mode=1)

    def on_menu_comp_mode2_click(self, data: dict):
        self._trigger_from_menu(data, mode=2)

    def _trigger_from_menu(self, data: dict, mode: int):
        dialog_id = int(data.get("dialog_id", 0) or 0)
        if not dialog_id:
            frag = get_last_fragment()
            if frag is not None and hasattr(frag, "getDialogId"):
                dialog_id = int(frag.getDialogId() or 0)
        if not dialog_id:
            return

        account = get_selected_account()
        try:
            count = int(str(self.get_setting("compliments_count", "12")).strip())
        except Exception:
            count = 12

        from client_utils import send_text
        send_text(dialog_id, "❤️", account=account)
        self._start_animation_thread(account, dialog_id, mode, count)
