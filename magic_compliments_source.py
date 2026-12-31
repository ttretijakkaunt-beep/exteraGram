# exteraGram plugin: Magic Compliments ✨ by @ka1zen_official
# Live typewriter compliments in Telegram chats with real-time animation.
# Supports two modes: Cycling Carousel (replacing compliments with final summary)
# and Accumulating Scroll (line-by-line build-up with grand finale).
# Features realistic word-by-word typewriter effect with blinking cursor and comfortable reading pauses.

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
    "Два режима: карусель с заменой или построчный свиток, комфортная скорость чтения, "
    "живой курсор и богатая русская база."
)
__author__ = "@ka1zen_official"
__version__ = "1.1.0"
__icon__ = "exteraPlugins/1"
__app_version__ = ">=13.0.0"
__sdk_version__ = ">=1.4.0"

# --- Встроенная русская база комплиментов ---

COMPLIMENTS_DB = {
    "romantic": [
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
        "Ты умеешь наполнять любовью даже самое обычное мгновение 🌷",
        "В твоём взгляде столько глубины, что в нём можно раствориться 🌊",
        "Ты словно весеннее солнце, пробуждающее всё живое 🌺",
    ],
    "beauty": [
        "Ты выглядишь просто сногсшибательно в любую секунду 👑",
        "У тебя потрясающее, безупречное чувство стиля и вкуса 👗",
        "Твоя грация и лёгкость движений просто завораживают 🌷",
        "В твою искреннюю улыбку невозможно не влюбиться снова и снова 😍",
        "У тебя удивительно выразительные, бархатные и глубокие глаза 👀✨",
        "Твоя естественная красота обезоруживает без единого слова 🌺",
        "Ты сияешь во много раз ярче любых далёких звёзд на ночном небе 🌌",
        "У тебя невероятно очаровательная и заразительная улыбка 😊",
        "Твоя внешность — это чистое, гармоничное произведение искусства 🎨",
        "От твоей красоты захватывает дух, сколько бы ни смотрел на тебя 💫",
        "Ты прекрасна в любом образе, настроении и ракурсе 💎",
        "Твои волосы пахнут уютом, а руки дарят невероятное тепло 🌸",
    ],
    "personality": [
        "Твоя искренняя доброта делает этот мир мягче и теплее ☕",
        "У тебя потрясающе острый ум и блестящее чувство юмора 😂",
        "С тобой можно говорить часами обо всём на свете без пауз 💬",
        "Твоя честность и искренность — невероятная редкость в наше время 💎",
        "Ты обладаешь редчайшим даром понимать людей без лишних слов 🤍",
        "Твоя внутренняя сила, уверенность и мудрость искренне восхищают 🔥",
        "Ты всегда умеешь найти правильные, исцеляющие слова в нужную минуту 🌿",
        "У тебя удивительно глубокая, богатая и светлая душа 🌊",
        "Ты даришь людям веру в себя и вдохновляешь верить в лучшее 💫",
        "Твой ум и логика восхищают ничуть не меньше твоей красоты 💡",
        "Ты умеешь слушать сердцем — это невероятное качество 💖",
    ],
    "cute": [
        "Ты как тёплый мягкий плед и чашка какао в дождливый осенний день ☕🍂",
        "Ты самый уютный и милый человек на всей этой планете 🧸",
        "От одного твоего сообщения весь день моментально становится праздником 💌",
        "Ты настоящее лучистое солнышко, прогоняющее любые тучи ☀️",
        "С тобой даже обычная прогулка превращается в незабываемое приключение 🚀",
        "Ты даришь ощущение дома и спокойствия, где бы мы ни находились 🏡",
        "Твоя милота и обаяние просто зашкаливают все возможные шкалы 🥰",
        "Ты умеешь радоваться мелочам, и это делает тебя особенной 🎈",
        "С тобой хочется делиться всеми радостями и секретами 🍬",
    ],
    "humor": [
        "Если бы красота была преступлением, ты бы уже сидела пожизненно 🚔😏",
        "Ты случайно не устала? Ты ведь не выходишь из моих мыслей весь день 💭",
        "Тебе срочно нужно носить предупреждающую табличку: 'Осторожно, ослепляет!' ⚠️✨",
        "Ты идеальна ровно на 101% из 100 возможных 💯",
        "Рядом с тобой даже искусственный интеллект начинает завидовать людям 🤖❤️",
        "Учёные до сих пор не могут понять, как столько очарования поместилось в одного человека 🔬✨",
        "Ты — единственная причина, по которой я зависаю в телефоне с глупой улыбкой 📱🥰",
    ]
}

EMOJIS = ["💖", "🌸", "✨", "💫", "🌷", "⭐", "🎀", "🕊️", "☕", "🌺", "👑", "🤍", "🌟", "🧸", "💕"]
CURSORS = ["▍", "|", "✨", ""]
READING_PRESETS = [2.5, 1.8, 1.2, 0.7]


def split_into_typewriter_steps(text: str, target_steps: int = 4) -> List[str]:
    """Разбивает текст на прогрессивные шаги для эффекта живой печати."""
    words = text.strip().split()
    if len(words) <= 2:
        return [text]

    steps = []
    n = len(words)
    step_indices = []
    for i in range(1, target_steps):
        idx = int(n * i / target_steps)
        if idx > 0 and (not step_indices or idx > step_indices[-1]):
            step_indices.append(idx)

    for idx in step_indices:
        steps.append(" ".join(words[:idx]))
    steps.append(text)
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
                    "Режим 1: Карусель (замена по одному)",
                    "Режим 2: Построчный (свиток-список)"
                ],
                icon="msg_settings",
            ),
            Input(
                key="compliments_count",
                text="Количество комплиментов",
                default="12",
                subtext="Сколько комплиментов генерировать за один запуск (от 3 до 25)",
            ),
            Divider(),
            Header("Скорость и эффект печати"),
            Selector(
                key="speed_preset",
                text="Время чтения комплимента",
                default=1,
                items=[
                    "Спокойно и нежно (~2.5 сек)",
                    "Оптимально (~1.8 сек)",
                    "Динамично (~1.2 сек)",
                    "Быстро (~0.7 сек)"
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
                    "Живая печатная машинка по словам с курсором",
                    "Плавный набор (по частям)",
                    "Без анимации набора (сразу фраза)"
                ],
            ),
            Selector(
                key="cursor_style",
                text="Стиль курсора печатной машинки",
                default=0,
                items=[
                    "▍ (Классический прямоугольник)",
                    "| (Тонкая черта)",
                    "✨ (Искорка)",
                    "Без курсора"
                ],
            ),
            Divider(),
            Header("База и оформление"),
            Selector(
                key="category",
                text="Категория комплиментов",
                default=0,
                items=[
                    "Все подряд (Случайный микс)",
                    "Романтичные и нежные",
                    "О внешности и очаровании",
                    "О душе, уме и характере",
                    "Милые и уютные",
                    "С лёгким юмором"
                ],
                icon="msg_heart",
            ),
            Input(
                key="final_phrase",
                text="Финальная подпись",
                default="💕 И ещё миллион причин восхищаться тобой каждый день! ✨",
                subtext="Фраза в самом конце общего списка комплиментов",
            ),
            Input(
                key="carousel_title",
                text="Заголовок финала (Карусель)",
                default="💖 Все эти слова — только для тебя:",
                subtext="Текст заголовка перед списком всех показанных комплиментов",
            ),
            Input(
                key="scroll_title",
                text="Заголовок финала (Построчно)",
                default="✨ Букет комплиментов для тебя:",
                subtext="Текст заголовка перед построчным списком",
            ),
        ]

    # --- Подбор комплиментов ---

    def _get_pool(self) -> List[str]:
        cat_idx = self.get_setting("category", 0)
        cat_keys = ["all", "romantic", "beauty", "personality", "cute", "humor"]
        chosen = cat_keys[cat_idx] if 0 <= cat_idx < len(cat_keys) else "all"

        if chosen == "all":
            pool = []
            for lst in COMPLIMENTS_DB.values():
                pool.extend(lst)
            return pool
        return COMPLIMENTS_DB.get(chosen, COMPLIMENTS_DB["romantic"])

    def _select_compliments(self, count: int) -> List[str]:
        pool = list(self._get_pool())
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

    def _resolve_delay(self, override_delay: Optional[float] = None) -> float:
        """Определяет паузу на чтение: из команды, поля точного ввода или пресета."""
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
        header_title = str(self.get_setting("carousel_title", "💖 Все эти слова — только для тебя:")).strip()
        final_phrase = str(self.get_setting("final_phrase", "💕 И ещё миллион причин восхищаться тобой каждый день! ✨")).strip()

        for idx, comp in enumerate(compliments, 1):
            emoji = EMOJIS[(idx - 1) % len(EMOJIS)]

            if typing_effect == 0:
                # Живая печатная машинка по словам с курсором
                steps = split_into_typewriter_steps(comp, target_steps=4)
                for step_text in steps[:-1]:
                    disp = f"✨ [{idx}/{count}] {step_text} {cursor}".strip()
                    self._safe_edit(msg_obj, disp, account)
                    time.sleep(0.24)

                # Полный комплимент без курсора
                full = f"{emoji} [{idx}/{count}] {comp}"
                self._safe_edit(msg_obj, full, account)
                time.sleep(read_delay)

            elif typing_effect == 1:
                # Плавный набор по половинкам
                half = max(4, len(comp) // 2)
                disp = f"✨ [{idx}/{count}] {comp[:half]} {cursor}".strip()
                self._safe_edit(msg_obj, disp, account)
                time.sleep(0.22)

                full = f"{emoji} [{idx}/{count}] {comp}"
                self._safe_edit(msg_obj, full, account)
                time.sleep(read_delay)

            else:
                # Без анимации набора
                full = f"{emoji} [{idx}/{count}] {comp}"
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
        final_phrase = str(self.get_setting("final_phrase", "💕 И ещё миллион причин восхищаться тобой каждый день! ✨")).strip()

        accumulated = []

        for idx, comp in enumerate(compliments, 1):
            emoji = EMOJIS[(idx - 1) % len(EMOJIS)]
            bullet = f"{emoji} {idx}."

            prev_text = (scroll_title + "\n\n" + "\n".join(accumulated) + "\n") if accumulated else (scroll_title + "\n\n")

            if typing_effect == 0:
                # Печатаем строку по словам с курсором
                steps = split_into_typewriter_steps(comp, target_steps=3)
                for step_text in steps[:-1]:
                    part = f"{prev_text}{bullet} {step_text} {cursor}".strip()
                    self._safe_edit(msg_obj, part, account)
                    time.sleep(0.24)
            elif typing_effect == 1:
                part = f"{prev_text}{bullet} {comp[:max(4, len(comp) // 2)]} {cursor}".strip()
                self._safe_edit(msg_obj, part, account)
                time.sleep(0.22)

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

            # Парсинг аргументов:
            # .comp
            # .comp 1
            # .comp 2
            # .comp 1 12
            # .comp 1 12 2.2
            # .comp slow / .comp fast / .comp 1 slow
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
