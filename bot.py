"""Минимальный Telegram-бот на стандартной библиотеке Python."""

import json
import logging
import os
import re
import secrets
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

LOG = logging.getLogger("telegram_starter")
HELP = (
    "Команды:\n"
    "/start — приветствие\n"
    "/help — список команд\n"
    "/ping — проверить, что бот на связи\n"
    "/roll — бросить кубик (или /roll 20 для 20 граней)"
)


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


def reply_for(text, username, randbelow=secrets.randbelow):
    """Вернуть ответ на команду или None для остальных сообщений."""
    parts = text.strip().split(maxsplit=1)
    if not parts or not parts[0].startswith("/"):
        return None
    command, sep, target = parts[0].casefold().partition("@")
    if sep and target != username.casefold():
        return None
    if command == "/start":
        return "Привет! Я простой Telegram-бот. Вот что я умею:\n\n" + HELP
    if command == "/help":
        return HELP
    if command == "/ping":
        return "Понг!"
    if command == "/roll":
        arg = parts[1] if len(parts) == 2 else "6"
        if not re.fullmatch(r"[0-9]{1,3}", arg) or not 2 <= int(arg) <= 100:
            return "Укажи число граней от 2 до 100. Например: /roll 20"
        faces = int(arg)
        return f"🎲 d{faces}: {randbelow(faces) + 1}"
    return None


def poll_once(api, username, offset=None):
    updates = api.call(
        "getUpdates", offset=offset, timeout=25, allowed_updates=["message"]
    )
    for update in updates:
        offset = update["update_id"] + 1
        message = update.get("message", {})
        answer = reply_for(message.get("text") or "", username)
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
    LOG.info("Бот запущен. Для остановки нажми Ctrl+C.")
    offset = None
    try:
        while True:
            try:
                offset = poll_once(api, username, offset)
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
