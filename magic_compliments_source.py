# exteraGram plugin: Compliments (Порт Hikka complimentr.com модуля)
# Author: @ka1zen_official
# Direct port of Hikka userbot compliment module with complimentr.com API,
# Google Translate, fast letter-by-letter typewriter animation, and offline Russian database.

import json
import random
import time
import threading
import urllib.request
import urllib.parse
from typing import Any, List, Optional

from base_plugin import BasePlugin, HookResult, HookStrategy, MenuItemData, MenuItemType
from client_utils import get_selected_account, get_last_fragment, edit_message
from android_utils import run_on_ui_thread
from ui.settings import Switch, Header, Divider, Input, Selector

__id__ = "magic_compliments"
__name__ = "Комплименты (Hikka Port)"
__description__ = (
    "Порт модуля комплиментов из Hikka Userbot для exteraGram. "
    "Генерация через API complimentr.com с переводом на русский, быстрая печать "
    "по буквам и два режима: замена на месте или построчный свиток."
)
__author__ = "@ka1zen_official"
__version__ = "2.0.0"
__icon__ = "exteraPlugins/1"
__app_version__ = ">=13.0.0"
__sdk_version__ = ">=1.4.0"

# Встроенная база 462 комплиментов (на случай отсутствия сети)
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


def fetch_online_compliment() -> Optional[str]:
    """Получает комплимент из complimentr.com API и переводит на русский язык."""
    try:
        req = urllib.request.Request(
            "https://complimentr.com/api",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            eng = data.get("compliment", "").strip()

        if not eng:
            return None

        # Перевод через Google Translate API (клиент gtx)
        tr_url = (
            "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=ru&dt=t&q="
            + urllib.parse.quote(eng)
        )
        req_tr = urllib.request.Request(tr_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req_tr, timeout=3) as tr_resp:
            tr_json = json.loads(tr_resp.read().decode("utf-8"))
            ru_text = "".join(part[0] for part in tr_json[0] if part[0]).strip()
            if ru_text:
                return ru_text.capitalize()
    except Exception:
        pass
    return None


class MagicComplimentsPlugin(BasePlugin):
    """Плагин комплиментов из Hikka Userbot."""

    def on_plugin_load(self):
        try:
            self.add_on_send_message_hook()
            self.log("HikkaCompliments: on_send_message_hook registered")
        except Exception as e:
            self.log(f"Error registering send hook: {e}")

        try:
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="💖 Комплименты (Режим 1)",
                item_id="menu_comp_mode1",
                on_click=self.on_menu_comp_mode1_click,
                icon="msg_heart",
            ))
            self.add_menu_item(MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="✨ Комплименты (Режим 2)",
                item_id="menu_comp_mode2",
                on_click=self.on_menu_comp_mode2_click,
                icon="msg_list",
            ))
        except Exception as e:
            self.log(f"Error adding chat menu items: {e}")

    def create_settings(self):
        return [
            Header("Комплименты (Hikka Port)"),
            Switch(
                key="enabled",
                text="Включить плагин",
                default=True,
                subtext="Реагировать на команду .comp в чате",
            ),
            Selector(
                key="default_mode",
                text="Режим по умолчанию",
                default=0,
                items=[
                    "Режим 1: Карусель (замена сообщения, потом все вместе)",
                    "Режим 2: Построчно (каждый в новую строку, потом все вместе)"
                ],
                icon="msg_settings",
            ),
            Selector(
                key="data_source",
                text="Источник комплиментов",
                default=0,
                items=[
                    "complimentr.com API + Переводчик (как в Хикке)",
                    "Встроенная база (462 слова офлайн)"
                ],
                icon="msg_heart",
            ),
            Input(
                key="compliments_count",
                text="Количество комплиментов",
                default="12",
                subtext="Сколько комплиментов выводить (10–13 по умолчанию)",
            ),
            Divider(),
            Header("Скорость анимации"),
            Input(
                key="step_delay",
                text="Пауза между сменой комплиментов (сек)",
                default="0.5",
                subtext="Пауза перед следующим комплиментом (по умолчанию 0.5 сек)",
            ),
        ]

    def _get_compliments(self, count: int) -> List[str]:
        use_online = self.get_setting("data_source", 0) == 0
        compliments = []

        if use_online:
            for _ in range(count):
                item = fetch_online_compliment()
                if item and item not in compliments:
                    compliments.append(item)

        # Дополняем или заменяем из встроенной базы слов
        pool = list(WORDS_462)
        random.shuffle(pool)
        for w in pool:
            if len(compliments) >= count:
                break
            if w not in compliments:
                compliments.append(w)

        return compliments[:count]

    def _safe_edit(self, msg_obj: Any, text: str, account: int):
        try:
            edit_message(msg_obj, text=text, account=account)
        except Exception as e:
            self.log(f"safe_edit error: {e}")

    # --- Режим 1: Замена одного за другим + финал все вместе ---

    def _run_mode1(self, account: int, msg_obj: Any, count: int, delay: float):
        compliments = self._get_compliments(count)

        for comp in compliments:
            # Печать по буквам (быстрыми шагами по 2-3 символа)
            step_size = 2 if len(comp) <= 15 else 3
            for i in range(1, len(comp) + 1, step_size):
                self._safe_edit(msg_obj, comp[:i], account)
                time.sleep(0.04)

            self._safe_edit(msg_obj, comp, account)
            time.sleep(delay)

        # Выводятся все сразу в конце
        final_text = "\n".join(f"❤️ {c}" for c in compliments)
        self._safe_edit(msg_obj, final_text, account)
        self.log(f"Mode 1 finished ({len(compliments)} compliments)")

    # --- Режим 2: Построчный свиток + финал все вместе ---

    def _run_mode2(self, account: int, msg_obj: Any, count: int, delay: float):
        compliments = self._get_compliments(count)
        lines = []

        for comp in compliments:
            prefix = "\n".join(lines) + ("\n" if lines else "")
            step_size = 2 if len(comp) <= 15 else 3

            # Печать текущей строки по буквам
            for i in range(1, len(comp) + 1, step_size):
                self._safe_edit(msg_obj, prefix + comp[:i], account)
                time.sleep(0.04)

            lines.append(comp)
            self._safe_edit(msg_obj, "\n".join(lines), account)
            time.sleep(delay)

        # Выводятся все сразу с оформлением в конце
        final_text = "\n".join(f"❤️ {c}" for c in lines)
        self._safe_edit(msg_obj, final_text, account)
        self.log(f"Mode 2 finished ({len(lines)} compliments)")

    # --- Фоновый поток ---

    def _start_animation(self, account: int, dialog_id: int, mode: int, count: int, override_delay: Optional[float] = None):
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
                                if txt in ("❤️", "✨") or "..." in txt:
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
                self.log("Could not find start message")
                return

            for _ in range(20):
                if msg_obj.getId() > 0 and not msg_obj.isSending():
                    break
                time.sleep(0.1)

            try:
                delay = float(override_delay if override_delay else str(self.get_setting("step_delay", "0.5")).replace(",", "."))
                delay = max(0.2, min(3.0, delay))
            except Exception:
                delay = 0.5

            if mode == 1:
                self._run_mode1(account, msg_obj, count, delay)
            else:
                self._run_mode2(account, msg_obj, count, delay)

        threading.Thread(target=_worker, daemon=True).start()

    # --- Хук отправки сообщения (.comp) ---

    def on_send_message_hook(self, account: int, params: Any) -> HookResult:
        if not self.get_setting("enabled", True):
            return HookResult()

        try:
            msg = getattr(params, "message", None)
            if not msg:
                return HookResult()

            text = str(msg).strip()
            triggers = (".comp", "/comp", ".комплимент", "/комплимент")
            matched = False
            for t in triggers:
                if text == t or text.startswith(t + " "):
                    matched = True
                    break

            if not matched:
                return HookResult()

            parts = text.split()
            mode = 1 if self.get_setting("default_mode", 0) == 0 else 2
            try:
                count = int(str(self.get_setting("compliments_count", "12")).strip())
            except Exception:
                count = 12

            override_delay = None

            if len(parts) > 1:
                try:
                    p1 = int(parts[1])
                    if p1 in (1, 2):
                        mode = p1
                    else:
                        count = p1
                except ValueError:
                    pass

            if len(parts) > 2:
                try:
                    count = int(parts[2])
                except ValueError:
                    pass

            if len(parts) > 3:
                try:
                    override_delay = float(parts[3].replace(",", "."))
                except ValueError:
                    pass

            count = max(3, min(25, count))
            dialog_id = getattr(params, "peer", 0)

            params.message = "❤️"
            self._start_animation(account, dialog_id, mode, count, override_delay)
            return HookResult(strategy=HookStrategy.MODIFY, params=params)
        except Exception as e:
            self.log(f"Error in on_send_message_hook: {e}")
            return HookResult()

    # --- Меню чата ---

    def on_menu_comp_mode1_click(self, data: dict):
        self._trigger_menu(data, mode=1)

    def on_menu_comp_mode2_click(self, data: dict):
        self._trigger_menu(data, mode=2)

    def _trigger_menu(self, data: dict, mode: int):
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
        self._start_animation(account, dialog_id, mode, count)
