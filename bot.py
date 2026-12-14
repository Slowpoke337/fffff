"""Telegram bot for development task tracking."""

import json
import logging
import os
import re
import sqlite3
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from i18n import TEXT, translate
from task_store import TaskError, TaskStore

LOG = logging.getLogger("task_bot")
TASK_COMMANDS = {"/task", "/depends", "/unlink", "/tasks", "/ready", "/done", "/dev", "/lang"}


class TelegramError(Exception):
    def __init__(self, status=0, retry_after=0):
        self.status = status
        self.retry_after = retry_after
        super().__init__(f"Telegram API error: {status or 'connection'}")


class Telegram:
    def __init__(self, token):
        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
            raise ValueError("Set the @BotFather token in TELEGRAM_BOT_TOKEN.")
        self._url = f"https://api.telegram.org/bot{token}/"

    def call(self, method, **params):
        request = Request(
            self._url + method,
            data=json.dumps({key: value for key, value in params.items() if value is not None}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=40) as response:
                payload = json.load(response)
        except HTTPError as exc:
            with exc:
                try:
                    details = json.load(exc)
                except (ValueError, OSError):
                    details = {}
            retry_after = details.get("parameters", {}).get("retry_after", 0)
            raise TelegramError(exc.code, retry_after) from None
        except (URLError, OSError, ValueError):
            raise TelegramError() from None
        if not payload.get("ok"):
            retry_after = payload.get("parameters", {}).get("retry_after", 0)
            raise TelegramError(payload.get("error_code", 0), retry_after)
        return payload["result"]


def reply_for(text, username, *, store=None, owner=None, source=None):
    """Recognize commands and keep task data in private chats."""
    parts = text.strip().split(maxsplit=1)
    if not parts or not parts[0].startswith("/"):
        return None
    command, sep, target = parts[0].casefold().partition("@")
    if sep and target != username.casefold():
        return None
    if command not in TASK_COMMANDS and command not in {"/start", "/help", "/ping"}:
        return None
    lang = "en"

    def tr(key, **values):
        return translate(lang, key, **values)

    arg = parts[1] if len(parts) == 2 else ""
    try:
        if owner is not None and store is not None:
            lang = store.language(owner)
        if command == "/start":
            return tr("intro") + "\n\n" + tr("help")
        if command == "/help":
            return tr("help")
        if command == "/ping":
            return tr("ping")
        if owner is None:
            return tr("private")
        if command == "/lang":
            if not arg:
                return tr("language") + " " + tr("lang_usage")
            choice = arg.casefold()
            if choice not in {"en", "zh"}:
                return tr("lang_usage")
            store.set_language(owner, choice)
            lang = choice
            return tr("language")
        if command == "/dev":
            args = arg.split(maxsplit=1)
            if len(args) != 2 or args[0].casefold() not in {"bug", "feature"}:
                return tr("dev_example")
            kind, title = args[0].casefold(), " ".join(args[1].split())
            if not 1 <= len(title) <= 120:
                return tr("dev_title_length")
            steps = TEXT[kind + "_steps"][lang == "zh"]
            rows = store.add_plan(owner, [f"{step}: {title}" for step in steps], source)
            return tr("created", count=len(rows), steps="\n".join(f"#{n} {step}" for n, step in rows))
        if command == "/task":
            task = store.add(owner, arg, source)
            return tr("added", task=task)
        if command in {"/ready", "/tasks"}:
            if arg and (not re.fullmatch(r"[1-9][0-9]?", arg) or int(arg) > 50):
                return tr("example", command=command + " 2")
            page = int(arg) if arg else 1
            rows, more = store.current(owner, ready=command == "/ready", page=page)
            if not rows:
                return tr("empty_page" if page > 1 else "empty_ready" if command == "/ready" else "empty_tasks")
            lines = [
                f"#{task} {title}" + (tr("waiting", blocker=blocker) if blocker is not None else "")
                for task, title, blocker in rows
            ]
            if more:
                lines.append(tr("next_page", command=f"{command} {page + 1}"))
            return "\n".join(lines)
        ids = arg.split()
        count = 1 if command == "/done" else 2
        if len(ids) != count or any(not re.fullmatch(r"[1-9][0-9]{0,2}", x) for x in ids):
            return tr("example", command=command + (" 1" if count == 1 else " 2 1"))
        task = int(ids[0])
        if command == "/done":
            store.done(owner, task)
            return tr("done", task=task)
        prerequisite = int(ids[1])
        if command == "/unlink":
            store.unbind(owner, task, prerequisite)
            return tr("unlinked", task=task, pre=prerequisite)
        store.depend(owner, task, prerequisite)
        return tr("linked", task=task, pre=prerequisite)
    except TaskError as exc:
        values = exc.values.copy()
        if exc.key == "blockers":
            remaining = values.pop("remaining")
            values["extra"] = tr("extra", count=remaining) if remaining else ""
        return tr(exc.key, **values)
    except sqlite3.Error:
        LOG.warning("Task storage is unavailable.")
        return tr("store_error")


def poll_once(api, username, store, offset=None):
    updates = api.call(
        "getUpdates", offset=offset, timeout=25, allowed_updates=["message"]
    )
    for update in updates:
        offset = update["update_id"] + 1
        message = update.get("message", {})
        chat = message.get("chat", {})
        owner = chat["id"] if chat.get("type") == "private" else None
        answer = reply_for(message.get("text") or "", username, store=store,
                           owner=owner, source=update["update_id"])
        if answer is not None:
            try:
                api.call("sendMessage", chat_id=message["chat"]["id"], text=answer)
            except TelegramError as exc:
                if exc.status in (401, 409, 429):
                    raise
                # Do not retry ambiguous sends: Telegram may have accepted the reply.
                LOG.warning("Could not confirm reply delivery (%s).", exc)
    return offset


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        api = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN", "").strip())
        username = api.call("getMe")["username"]
    except (ValueError, TelegramError) as exc:
        LOG.error("%s", exc)
        return 1
    try:
        store = TaskStore(os.environ.get("TASK_BOT_DB", "tasks.sqlite3"))
    except sqlite3.Error:
        LOG.error("Cannot open task database. Check its path and write permissions.")
        return 1
    LOG.info("Bot online. Press Ctrl+C to stop.")
    offset = None
    try:
        while True:
            try:
                offset = poll_once(api, username, store, offset)
            except TelegramError as exc:
                if exc.status in (401, 409):
                    LOG.error("%s. Check the token, webhook, and any other running instances.", exc)
                    return 1
                LOG.warning("%s. Retrying polling.", exc)
                sleep(max(2, exc.retry_after))
    except KeyboardInterrupt:
        LOG.info("Bot stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
