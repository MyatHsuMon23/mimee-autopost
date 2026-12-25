"""Telegram bot: previews with Approve / Revise / Reject buttons."""
import json
import os

import requests


def _url(method):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"


def chat_id():
    return os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def send(text, cid=None, markup=None):
    data = {"chat_id": cid or chat_id(), "text": text}
    if markup:
        data["reply_markup"] = json.dumps(markup)
    return requests.post(_url("sendMessage"), data=data, timeout=60).json()


def send_photo(path, caption, markup=None, cid=None):
    data = {"chat_id": cid or chat_id(), "caption": caption[:1024]}
    if markup:
        data["reply_markup"] = json.dumps(markup)
    with open(path, "rb") as f:
        return requests.post(_url("sendPhoto"), data=data, files={"photo": f}, timeout=120).json()


def post_buttons(pid):
    return {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": f"ok:{pid}"},
                                 {"text": "✏️ Revise", "callback_data": f"rv:{pid}"},
                                 {"text": "❌ Reject", "callback_data": f"no:{pid}"}]]}


def answer(cb_id, text=""):
    requests.post(_url("answerCallbackQuery"), data={"callback_query_id": cb_id, "text": text}, timeout=30)


def updates(offset):
    r = requests.get(_url("getUpdates"), params={"offset": offset, "timeout": 0}, timeout=60).json()
    return r.get("result", [])
