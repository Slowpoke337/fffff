"""Telegram-бот для технических задач."""

import json
import logging
import os
import re
import sqlite3
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from task_store import TaskError, TaskStore

LOG = logging.getLogger("task_bot")
HELP = (
    "Технические задачи:\n"
    "/task Настроить CI — добавить задачу\n"
    "/depends 2 1 — задача #2 ждёт выполнения #1\n"
    "/unlink 2 1 — убрать эту зависимость\n"
    "/tasks — показать незавершённые задачи\n"
    "/ready — показать задачи без препятствий\n"
    "/done 1 — завершить задачу #1\n"
    "/ping — проверить связь"
)
TASK_COMMANDS = {"/task", "/depends", "/unlink", "/tasks", "/ready", "/done"}


class TelegramError(Exception):
    def __init__(self, status=0, retry_after=0):
        self.status = status
        self.retry_after = retry_after
        super().__init__(f"Ошибка Telegram API: {status or 'соединение'}")


class Telegram:
    def __init__(self, token):
        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
            raise ValueError("Укажи токен от @BotFather в TELEGRAM_BOT_TOKEN.")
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
    """Распознать команду; задачи обрабатываются только в личке."""
    parts = text.strip().split(maxsplit=1)
    if not parts or not parts[0].startswith("/"):
        return None
    command, sep, target = parts[0].casefold().partition("@")
    if sep and target != username.casefold():
        return None
    if command == "/start":
        return "Помогу разбить техническую работу на задачи и понять, что делать дальше.\n\n" + HELP
    if command == "/help":
        return HELP
    if command == "/ping":
        return "Бот на связи."
    if command not in TASK_COMMANDS:
        return None
    if owner is None:
        return "Для работы с задачами открой личку с ботом."
    arg = parts[1] if len(parts) == 2 else ""
    try:
        if command == "/task":
            task = store.add(owner, arg, source)
            return f"Задача #{task} добавлена."
        if command in {"/ready", "/tasks"}:
            if arg and (not re.fullmatch(r"[1-9][0-9]?", arg) or int(arg) > 50):
                return f"Пример: {command} 2"
            page = int(arg) if arg else 1
            rows, more = store.current(owner, ready=command == "/ready", page=page)
            if not rows and page > 1:
                return "На этой странице задач нет."
            if not rows:
                return "Пока нет задач без препятствий." if command == "/ready" else "Нет незавершённых задач."
            lines = [
                f"#{task} {title}" + (f" (ждёт #{blocker})" if blocker is not None else "")
                for task, title, blocker in rows
            ]
            if more:
                lines.append(f"Следующая страница: {command} {page + 1}")
            return "\n".join(lines)
        ids = arg.split()
        count = 1 if command == "/done" else 2
        if len(ids) != count or any(not re.fullmatch(r"[1-9][0-9]{0,2}", x) for x in ids):
            return f"Пример: {command} " + ("1" if count == 1 else "2 1")
        task = int(ids[0])
        if command == "/done":
            store.done(owner, task)
            return f"Задача #{task} завершена."
        prerequisite = int(ids[1])
        if command == "/unlink":
            store.unbind(owner, task, prerequisite)
            return f"Зависимость #{task} от #{prerequisite} убрана."
        store.depend(owner, task, prerequisite)
        return f"Задача #{task} зависит от #{prerequisite}."
    except TaskError as exc:
        return str(exc)
    except sqlite3.Error:
        LOG.warning("Хранилище задач недоступно.")
        return "Не удалось открыть хранилище задач. Попробуй позже."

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
                # Не повторяем отправку автоматически: запрос мог пройти до обрыва.
                LOG.warning("Не удалось подтвердить отправку ответа (%s).", exc)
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
        LOG.error("Не удалось открыть базу задач. Проверь путь и права записи.")
        return 1
    LOG.info("Бот запущен. Для остановки нажми Ctrl+C.")
    offset = None
    try:
        while True:
            try:
                offset = poll_once(api, username, store, offset)
            except TelegramError as exc:
                if exc.status in (401, 409):
                    LOG.error("%s. Проверь токен, webhook и другие запуски бота.", exc)
                    return 1
                LOG.warning("%s. Повторяю опрос.", exc)
                sleep(max(2, exc.retry_after))
    except KeyboardInterrupt:
        LOG.info("Бот остановлен.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
