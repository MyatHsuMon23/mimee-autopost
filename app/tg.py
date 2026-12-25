"""Telegram bot: previews with Approve / Revise / Reject buttons."""
import json
import os

import requests


def _url(method):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"


def chat_id():
    return os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def _post(method, data, files=None):
    """Send to Telegram; retry a few times and never crash the whole run."""
    import time
    for attempt in range(4):
        try:
            if files:
                for f in files.values():
                    f.seek(0)
            return requests.post(_url(method), data=data, files=files, timeout=120).json()
        except Exception as e:
            print("telegram error:", e)
            time.sleep(5 * (attempt + 1))
    return {}


def send(text, cid=None, markup=None):
    data = {"chat_id": cid or chat_id(), "text": text}
    if markup:
        data["reply_markup"] = json.dumps(markup)
    return _post("sendMessage", data)


def send_photo(path, caption, markup=None, cid=None):
    data = {"chat_id": cid or chat_id(), "caption": caption[:1024]}
    if markup:
        data["reply_markup"] = json.dumps(markup)
    with open(path, "rb") as f:
        return _post("sendPhoto", data, files={"photo": f})


def post_buttons(pid):
    return {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": f"ok:{pid}"},
                                 {"text": "✏️ Revise", "callback_data": f"rv:{pid}"},
                                 {"text": "❌ Reject", "callback_data": f"no:{pid}"}]]}


def answer(cb_id, text=""):
    _post("answerCallbackQuery", {"callback_query_id": cb_id, "text": text})


def updates(offset, wait=0):
    """wait > 0 = long polling: Telegram answers as soon as a message or button press arrives."""
    try:
        r = requests.get(_url("getUpdates"), params={"offset": offset, "timeout": wait}, timeout=wait + 30).json()
        return r.get("result", [])
    except Exception as e:
        print("telegram getUpdates error:", e)
        return []


def edit_caption(message_id, caption, markup=None):
    data = {"chat_id": chat_id(), "message_id": message_id, "caption": caption[:1024],
            "reply_markup": json.dumps(markup or {"inline_keyboard": []})}
    return _post("editMessageCaption", data)


def remove_buttons(message_id):
    return _post("editMessageReplyMarkup", {"chat_id": chat_id(), "message_id": message_id,
                                            "reply_markup": json.dumps({"inline_keyboard": []})})


def delete(message_id):
    return _post("deleteMessage", {"chat_id": chat_id(), "message_id": message_id})


def download_file(file_id):
    info = requests.get(_url("getFile"), params={"file_id": file_id}, timeout=60).json()["result"]
    url = f"https://api.telegram.org/file/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{info['file_path']}"
    return requests.get(url, timeout=120).content
