import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call

from bot import Telegram, poll_once, reply_for
from task_store import TaskStore


class CommandTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "tasks.sqlite3"
        self.store = TaskStore(self.path)

    def send(self, text, owner=123, source=None):
        return reply_for(text, "demo_bot", store=self.store, owner=owner, source=source)

    def test_quick_commands_and_no_entertainment(self):
        self.assertIn("/task", self.send("/start"))
        self.assertIn("/ping", self.send("/help"))
        self.assertEqual(self.send("/ping@DEMO_BOT"), "Бот на связи.")
        for text in ("привет", "/roll", "/ping@other_bot", "/start@"):
            self.assertIsNone(self.send(text))

    def test_dependency_workflow(self):
        self.assertIn("#1", self.send("/task Написать тесты"))
        self.assertIn("#2", self.send("/task Настроить CI"))
        self.assertIn("#3", self.send("/task Выложить релиз"))
        self.send("/depends 2 1")
        self.send("/depends 3 2")
        self.assertEqual(self.send("/ready"), "#1 Написать тесты")
        self.assertIn("ждёт #1", self.send("/tasks"))
        self.assertIn("Сначала завершить: #1", self.send("/done 2"))
        self.send("/done 1")
        self.assertEqual(self.send("/ready"), "#2 Настроить CI")
        self.send("/done 2")
        self.assertEqual(self.send("/ready"), "#3 Выложить релиз")

    def test_rejects_cycles_and_supports_unlink(self):
        for title in ("Один", "Два", "Три"):
            self.send("/task " + title)
        self.send("/depends 2 1")
        self.send("/depends 3 2")
        self.assertIn("замкнутый круг", self.send("/depends 1 3"))
        self.assertIn("замкнутый круг", self.send("/depends 1 1"))
        self.assertIn("убрана", self.send("/unlink 3 2"))
        self.assertIn("#3 Три", self.send("/ready"))

    def test_separates_users_and_groups(self):
        self.send("/task Не показывать другим")
        self.assertEqual(self.send("/tasks", owner=124), "Нет незавершённых задач.")
        self.assertIn("не найдена", self.send("/done 1", owner=124))
        self.assertIn("личку", self.send("/task Не сохранять", owner=None))
        self.assertNotIn("Не сохранять", self.send("/tasks"))

    def test_survives_restart_without_duplicate_on_replayed_update(self):
        self.send("/task Сделать ревью", source=900)
        self.store = TaskStore(self.path)
        self.send("/task Сделать ревью", source=900)
        self.assertEqual(self.send("/tasks"), "#1 Сделать ревью")
        self.assertIn("#2", self.send("/task Собрать релиз", source=901))

    def test_validates_inputs_and_paginates(self):
        self.assertIn("от 1 до 160", self.send("/task " + "а" * 161))
        self.assertIn("Пример", self.send("/depends не число"))
        for n in range(1, 12):
            self.send(f"/task Тест {n}")
        self.assertIn("Следующая страница: /ready 2", self.send("/ready"))
        self.assertEqual(self.send("/ready 2"), "#11 Тест 11")

    def test_empty_token_is_rejected(self):
        with self.assertRaises(ValueError):
            Telegram("")

    def test_poll_reads_updates_and_sends_only_command_reply(self):
        api = Mock()
        api.call.side_effect = [
            [
                {"update_id": 8, "message": {"chat": {"id": 123, "type": "private"}, "text": "привет"}},
                {"update_id": 9, "message": {"chat": {"id": 123, "type": "private"}, "text": "/task Проверить сборку"}},
            ],
            {},
        ]
        self.assertEqual(poll_once(api, "demo_bot", self.store, offset=8), 10)
        self.assertEqual(api.call.call_args_list, [
            call("getUpdates", offset=8, timeout=25, allowed_updates=["message"]),
            call("sendMessage", chat_id=123, text="Задача #1 добавлена."),
        ])
        self.assertEqual(self.send("/tasks"), "#1 Проверить сборку")
