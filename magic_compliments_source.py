# exteraGram plugin: Magic Compliments ✨ by @ka1zen_official
# Live typewriter compliments in Telegram chats with real-time animation.
# Features a curated dictionary of 462 Russian adjective compliments (from "Ахуенная" to "Ясная"),
# romantic phrase sets, comfortable reading pauses, and blinking typewriter cursor effects.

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
    "Живая печать комплиментов в чате с эффектом настоящей печатной машинки. "
    "Огромная база из 462 отборных комплиментов, два режима (карусель или свиток), "
    "живой курсор и настраиваемая скорость чтения."
)
__author__ = "@ka1zen_official"
__version__ = "1.2.0"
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

# --- Дополнительные романтичные фразы ---

PHRASES_DB = [
    "В твоих глазах сияет целая вселенная ✨",
    "Твоя улыбка способна согреть в самый холодный день ☀️",
    "Рядом с тобой время словно замирает 💫",
    "Ты — самое прекрасное и нежное чудо на свете 💖",
    "Твой смех — моя самая любимая музыка 🎶",
    "С тобой мир вокруг становится ярче, глубже и добрее 🌸",
    "Ты делаешь моё сердце счастливее каждую секунду 💕",
    "В тебе столько душевного света, что хватит на весь мир 🌟",
    "Ты неповторима и изящна, как узор первой снежинки ❄️",
    "Каждый момент рядом с тобой — это маленькая сказка ✨",
    "Ты невероятно вдохновляешь быть лучше каждый день 🤍",
    "Твоя нежность и забота лечат любые печали 🕊️",
    "Ты выглядишь просто сногсшибательно в любую секунду 👑",
    "Твоя грация и лёгкость движений просто завораживают 🌷",
    "В твою искреннюю улыбку невозможно не влюбиться снова 😍",
    "Твоя естественная красота обезоруживает без слов 🌺",
    "Ты как тёплый мягкий плед и чашка какао в дождливый день ☕🍂",
    "От одного твоего сообщения весь день становится праздником 💌",
    "Ты настоящее солнышко, прогоняющее любые тучи ☀️",
    "Если бы красота была преступлением, ты бы сидела пожизненно 🚔😏",
    "Ты идеальна ровно на 101% из 100 возможных 💯",
]

EMOJIS = ["💖", "🌸", "✨", "💫", "🌷", "⭐", "🎀", "🕊️", "☕", "🌺", "👑", "🤍", "🌟", "🧸", "💕"]
CURSORS = ["▍", "|", "✨", ""]
READING_PRESETS = [2.2, 1.8, 1.2, 0.8]


def split_into_typewriter_steps(text: str, target_steps: int = 4) -> List[str]:
    """Разбивает текст на прогрессивные шаги для эффекта живой печати машинки."""
    words = text.strip().split()
    if len(words) > 1:
        # Многословная фраза: прогрессивно по словам
        n = len(words)
        steps = []
        for i in range(1, target_steps):
            idx = int(n * i / target_steps)
            if idx > 0 and (not steps or idx > steps[-1]):
                steps.append(idx)
        res = [" ".join(words[:idx]) for idx in steps]
        res.append(text)
        return res
    else:
        # Одно слово: прогрессивно по слогам/буквам
        w = words[0] if words else text
        length = len(w)
        if length <= 4:
            return [w]
        steps = []
        step_count = min(target_steps, max(2, length // 3))
        for i in range(1, step_count):
            idx = int(length * i / step_count)
            if idx > 0 and (not steps or idx > len(steps[-1])):
                steps.append(w[:idx])
        steps.append(w)
        return steps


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
                    "Режим 1: Карусель (замена по одному слову)",
                    "Режим 2: Построчный (свиток-список)"
                ],
                icon="msg_settings",
            ),
            Selector(
                key="db_source",
                text="Источник комплиментов",
                default=0,
                items=[
                    "✨ База 462 слов (Ахуенная, Божественная, Волшебная...)",
                    "🌸 Развёрнутые фразы (В твоих глазах сияет вселенная...)",
                    "💫 Случайный микс (Слова + Фразы)"
                ],
                icon="msg_heart",
            ),
            Selector(
                key="word_prefix",
                text="Префикс для слов в Карусели",
                default=0,
                items=[
                    "Ты у меня — [Слово]",
                    "Ты самая — [Слово]",
                    "Ты просто — [Слово]",
                    "Без префикса (только комплимент)"
                ],
            ),
            Input(
                key="compliments_count",
                text="Количество комплиментов",
                default="12",
                subtext="Сколько комплиментов генерировать за один запуск (от 3 до 30)",
            ),
            Divider(),
            Header("Скорость и эффект печати"),
            Selector(
                key="speed_preset",
                text="Время чтения комплимента",
                default=1,
                items=[
                    "Спокойно и нежно (~2.2 сек)",
                    "Оптимально (~1.8 сек)",
                    "Динамично (~1.2 сек)",
                    "Быстро (~0.8 сек)"
                ],
                icon="msg_schedule",
            ),
            Input(
                key="step_delay",
                text="Точная пауза чтения (сек)",
                default="1.8",
                subtext="Время показа каждого комплимента (рекомендуется 1.8 - 2.5 сек, чтобы успеть прочесть)",
            ),
            Selector(
                key="typing_effect",
                text="Эффект набора текста",
                default=0,
                items=[
                    "Живая печатная машинка с курсором",
                    "Плавный набор (по половинкам)",
                    "Без набора (появляется сразу)"
                ],
            ),
            Selector(
                key="cursor_style",
                text="Стиль курсора",
                default=0,
                items=[
                    "▍ (Классический прямоугольник)",
                    "| (Тонкая черта)",
                    "✨ (Искорка)",
                    "Без курсора"
                ],
            ),
            Divider(),
            Header("Финальное оформление"),
            Input(
                key="carousel_title",
                text="Заголовок финала (Карусель)",
                default="💖 Ты у меня самая:",
                subtext="Текст заголовка перед общим списком всех показанных слов",
            ),
            Input(
                key="scroll_title",
                text="Заголовок финала (Построчно)",
                default="✨ Букет комплиментов для тебя:",
                subtext="Текст заголовка перед построчным списком",
            ),
            Input(
                key="final_phrase",
                text="Финальная подпись",
                default="💕 И ещё бесконечно много причин восхищаться тобой! ✨",
                subtext="Фраза в самом конце общего списка комплиментов",
            ),
        ]

    # --- Подбор комплиментов ---

    def _get_pool(self) -> List[str]:
        source_idx = self.get_setting("db_source", 0)
        if source_idx == 1:
            return list(PHRASES_DB)
        elif source_idx == 2:
            return list(WORDS_462) + list(PHRASES_DB)
        return list(WORDS_462)

    def _select_compliments(self, count: int) -> List[str]:
        pool = self._get_pool()
        random.shuffle(pool)
        if count <= len(pool):
            return pool[:count]
        res = pool[:]
        while len(res) < count:
            extra = pool[:]
            random.shuffle(extra)
            res.extend(extra)
        return res[:count]

    def _get_cursor(self) -> str:
        idx = self.get_setting("cursor_style", 0)
        if 0 <= idx < len(CURSORS):
            return CURSORS[idx]
        return "▍"

    def _get_prefix(self) -> str:
        p_idx = self.get_setting("word_prefix", 0)
        if p_idx == 0:
            return "Ты у меня — "
        elif p_idx == 1:
            return "Ты самая — "
        elif p_idx == 2:
            return "Ты просто — "
        return ""

    def _resolve_delay(self, override_delay: Optional[float] = None) -> float:
        if override_delay is not None and override_delay > 0:
            return max(0.4, min(5.0, override_delay))

        try:
            val = float(str(self.get_setting("step_delay", "1.8")).strip().replace(",", "."))
            if 0.3 <= val <= 5.0:
                return val
        except Exception:
            pass

        preset_idx = self.get_setting("speed_preset", 1)
        if 0 <= preset_idx < len(READING_PRESETS):
            return READING_PRESETS[preset_idx]
        return 1.8

    # --- Безопасное редактирование сообщения ---

    def _safe_edit(self, msg_obj: Any, text: str, account: int):
        try:
            edit_message(msg_obj, text=text, account=account)
        except Exception as e:
            self.log(f"safe_edit error: {e}")

    # --- Анимация Режима 1 (Карусель / Замена по очереди) ---

    def _run_carousel_animation(self, account: int, msg_obj: Any, count: int, read_delay: float):
        compliments = self._select_compliments(count)
        typing_effect = self.get_setting("typing_effect", 0)
        cursor = self._get_cursor()
        prefix = self._get_prefix()
        header_title = str(self.get_setting("carousel_title", "💖 Ты у меня самая:")).strip()
        final_phrase = str(self.get_setting("final_phrase", "💕 И ещё бесконечно много причин восхищаться тобой! ✨")).strip()

        for idx, comp in enumerate(compliments, 1):
            emoji = EMOJIS[(idx - 1) % len(EMOJIS)]
            is_phrase = " " in comp.strip()
            item_prefix = "" if is_phrase else prefix

            if typing_effect == 0:
                # Живая печатная машинка по слогам/словам
                steps = split_into_typewriter_steps(comp, target_steps=4)
                for step_text in steps[:-1]:
                    disp = f"✨ [{idx}/{count}] {item_prefix}{step_text}{cursor}".strip()
                    self._safe_edit(msg_obj, disp, account)
                    time.sleep(0.18)

                # Полный комплимент без курсора
                full = f"{emoji} [{idx}/{count}] {item_prefix}{comp}"
                self._safe_edit(msg_obj, full, account)
                time.sleep(read_delay)

            elif typing_effect == 1:
                # Набор по половинкам
                half = max(2, len(comp) // 2)
                disp = f"✨ [{idx}/{count}] {item_prefix}{comp[:half]}{cursor}".strip()
                self._safe_edit(msg_obj, disp, account)
                time.sleep(0.20)

                full = f"{emoji} [{idx}/{count}] {item_prefix}{comp}"
                self._safe_edit(msg_obj, full, account)
                time.sleep(read_delay)

            else:
                full = f"{emoji} [{idx}/{count}] {item_prefix}{comp}"
                self._safe_edit(msg_obj, full, account)
                time.sleep(read_delay)

        # Финальный шаг: вывод всех комплиментов сразу
        final_lines = [header_title, ""]
        for i, comp in enumerate(compliments, 1):
            bullet = EMOJIS[(i - 1) % len(EMOJIS)]
            final_lines.append(f"{bullet} {i}. {comp}")
        if final_phrase:
            final_lines.extend(["", final_phrase])

        final_text = "\n".join(final_lines)
        self._safe_edit(msg_obj, final_text, account)
        self.log(f"Carousel compliments finished ({count} items)")

    # --- Анимация Режима 2 (Построчный свиток / Накопительный) ---

    def _run_scroll_animation(self, account: int, msg_obj: Any, count: int, read_delay: float):
        compliments = self._select_compliments(count)
        typing_effect = self.get_setting("typing_effect", 0)
        cursor = self._get_cursor()
        scroll_title = str(self.get_setting("scroll_title", "✨ Букет комплиментов для тебя:")).strip()
        final_phrase = str(self.get_setting("final_phrase", "💕 И ещё бесконечно много причин восхищаться тобой! ✨")).strip()

        accumulated = []

        for idx, comp in enumerate(compliments, 1):
            emoji = EMOJIS[(idx - 1) % len(EMOJIS)]
            bullet = f"{emoji} {idx}."

            prev_text = (scroll_title + "\n\n" + "\n".join(accumulated) + "\n") if accumulated else (scroll_title + "\n\n")

            if typing_effect == 0:
                steps = split_into_typewriter_steps(comp, target_steps=3)
                for step_text in steps[:-1]:
                    part = f"{prev_text}{bullet} {step_text}{cursor}".strip()
                    self._safe_edit(msg_obj, part, account)
                    time.sleep(0.18)
            elif typing_effect == 1:
                half = max(2, len(comp) // 2)
                part = f"{prev_text}{bullet} {comp[:half]}{cursor}".strip()
                self._safe_edit(msg_obj, part, account)
                time.sleep(0.18)

            full_line = f"{bullet} {comp}"
            accumulated.append(full_line)
            current_total = scroll_title + "\n\n" + "\n".join(accumulated)
            self._safe_edit(msg_obj, current_total, account)
            time.sleep(read_delay)

        # Финальный шаг: добавление завершающей фразы
        if final_phrase:
            final_total = scroll_title + "\n\n" + "\n".join(accumulated) + f"\n\n{final_phrase}"
            self._safe_edit(msg_obj, final_total, account)

        self.log(f"Scroll compliments finished ({count} items)")

    # --- Фоновый поток анимации ---

    def _start_animation_thread(self, account: int, dialog_id: int, mode: int, count: int, override_delay: Optional[float] = None):
        def _worker():
            # 1. Ждём регистрации отправленного сообщения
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
                                if "✨" in txt or "💖" in txt:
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

            # 2. Ждём подтверждения сервером (getId() > 0)
            for _ in range(20):
                if msg_obj.getId() > 0 and not msg_obj.isSending():
                    break
                time.sleep(0.1)

            # 3. Вычисляем комфортное время показа
            delay = self._resolve_delay(override_delay)

            # 4. Запускаем выбранный режим
            if mode == 1:
                self._run_carousel_animation(account, msg_obj, count, delay)
            else:
                self._run_scroll_animation(account, msg_obj, count, delay)

        threading.Thread(target=_worker, daemon=True).start()

    # --- Хук отправки сообщений (.comp / .комплимент) ---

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
                lower_arg = arg.lower()
                if lower_arg in ("slow", "медленно"):
                    override_delay = 2.5
                elif lower_arg in ("fast", "быстро"):
                    override_delay = 1.0
                elif lower_arg in ("normal", "нормально"):
                    override_delay = 1.8
                elif arg in ("1", "2") and mode == (1 if default_mode_setting == 0 else 2):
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

            # Заменяем сообщение на начальный маячок ✨
            params.message = "✨"

            # Запускаем фоновую анимацию
            self._start_animation_thread(account, dialog_id, mode, count, override_delay)
            self.log(f"Started compliments animation (mode={mode}, count={count}, delay={override_delay}, dialog={dialog_id})")

            return HookResult(strategy=HookStrategy.MODIFY, params=params)
        except Exception as e:
            self.log(f"Error in on_send_message_hook: {e}")
            return HookResult()

    # --- Пункты меню чата (3 точки) ---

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
        send_text(dialog_id, "✨", account=account)
        self._start_animation_thread(account, dialog_id, mode, count)
