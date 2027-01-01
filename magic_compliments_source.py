# exteraGram plugin: Compliments (Hikka Module Port)
# Author: @ka1zen_official
# Direct 1-to-1 port of Hikka userbot compliment module to exteraGram.
# Uses complimentr.com API + Google Translate + letter-by-letter typewriter animation.

import json
import time
import threading
import urllib.request
import urllib.parse
from typing import Any, List

from base_plugin import BasePlugin, HookResult, HookStrategy
from client_utils import get_last_fragment, edit_message

__id__ = "magic_compliments"
__name__ = "Комплименты (Hikka)"
__description__ = "Прямой перенос модуля комплиментов из Hikka Userbot (complimentr.com API + переводчик)."
__author__ = "@ka1zen_official"
__version__ = "2.1.0"
__icon__ = "exteraPlugins/1"
__app_version__ = ">=13.0.0"
__sdk_version__ = ">=1.4.0"


def translate_to_ru(text: str) -> str:
    """Перевод с английского на русский через Google Translate API."""
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=ru&dt=t&q="
            + urllib.parse.quote(text)
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            res = "".join(x[0] for x in data[0] if x[0]).strip()
            return res.capitalize() if res else text
    except Exception:
        return text


def get_compliment() -> str:
    """Получение комплимента из complimentr.com API и перевод на русский."""
    try:
        req = urllib.request.Request(
            "https://complimentr.com/api",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            eng = data.get("compliment", "").strip()
            if eng:
                return translate_to_ru(eng)
    except Exception:
        pass
    return "Ты самое прекрасное чудо"


def typewriter_edit(msg_obj: Any, text: str, account: int, prefix: str = ""):
    """Быстрая печать текста по буквам."""
    step = 2 if len(text) <= 20 else 3
    for i in range(1, len(text) + 1, step):
        try:
            edit_message(msg_obj, text=prefix + text[:i], account=account)
        except Exception:
            pass
        time.sleep(0.04)

    try:
        edit_message(msg_obj, text=prefix + text, account=account)
    except Exception:
        pass


class MagicComplimentsPlugin(BasePlugin):
    """Портированный модуль комплиментов из Hikka."""

    def on_plugin_load(self):
        try:
            self.add_on_send_message_hook()
            self.log("Hikka compliments hook registered")
        except Exception as e:
            self.log(f"Hook error: {e}")

    # --- Режим 1: замена одного на другой, в конце выводятся все сразу ---

    def _run_mode1(self, account: int, msg_obj: Any, count: int = 11):
        compliments = []
        for _ in range(count):
            c = get_compliment()
            compliments.append(c)
            typewriter_edit(msg_obj, c, account)
            time.sleep(0.5)

        # Выводятся все сразу в конце
        try:
            edit_message(msg_obj, text="\n".join(compliments), account=account)
        except Exception as e:
            self.log(f"Edit final error: {e}")

    # --- Режим 2: каждый пишется в следующую строку, в конце все сразу ---

    def _run_mode2(self, account: int, msg_obj: Any, count: int = 11):
        lines = []
        for _ in range(count):
            c = get_compliment()
            prefix = "\n".join(lines) + ("\n" if lines else "")
            typewriter_edit(msg_obj, c, account, prefix=prefix)
            lines.append(c)
            time.sleep(0.5)

        try:
            edit_message(msg_obj, text="\n".join(lines), account=account)
        except Exception as e:
            self.log(f"Edit final error: {e}")

    # --- Фоновый поток анимации ---

    def _start_worker(self, account: int, dialog_id: int, mode: int, count: int):
        def _worker():
            time.sleep(0.25)
            msg_obj = None

            for _ in range(25):
                frag = get_last_fragment()
                if frag is not None and hasattr(frag, "messages") and frag.messages:
                    try:
                        for i in range(min(5, frag.messages.size())):
                            m = frag.messages.get(i)
                            if m is not None and m.isOut():
                                txt = str(m.messageOwner.message or "")
                                if txt == "...":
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

            if mode == 2:
                self._run_mode2(account, msg_obj, count)
            else:
                self._run_mode1(account, msg_obj, count)

        threading.Thread(target=_worker, daemon=True).start()

    # --- Перехват отправки .comp / .комплимент ---

    def on_send_message_hook(self, account: int, params: Any) -> HookResult:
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
            mode = 1
            count = 11

            if len(parts) > 1:
                try:
                    val = int(parts[1])
                    if val in (1, 2):
                        mode = val
                    else:
                        count = val
                except ValueError:
                    pass

            if len(parts) > 2:
                try:
                    count = int(parts[2])
                except ValueError:
                    pass

            count = max(3, min(20, count))
            dialog_id = getattr(params, "peer", 0)

            params.message = "..."
            self._start_worker(account, dialog_id, mode, count)
            return HookResult(strategy=HookStrategy.MODIFY, params=params)
        except Exception as e:
            self.log(f"Error in on_send_message_hook: {e}")
            return HookResult()
