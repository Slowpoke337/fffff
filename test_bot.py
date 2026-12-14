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
        self.assertEqual(self.send("/ping@DEMO_BOT"), "Bot is online.")
        for text in ("hello", "/roll", "/ping@other_bot", "/start@"):
            self.assertIsNone(self.send(text))

    def test_dependency_workflow(self):
        self.assertIn("#1", self.send("/task Write tests"))
        self.assertIn("#2", self.send("/task Set up CI"))
        self.assertIn("#3", self.send("/task Ship the release"))
        self.send("/depends 2 1")
        self.send("/depends 3 2")
        self.assertEqual(self.send("/ready"), "#1 Write tests")
        self.assertIn("waiting for #1", self.send("/tasks"))
        self.assertIn("Complete these first: #1", self.send("/done 2"))
        self.send("/done 1")
        self.assertEqual(self.send("/ready"), "#2 Set up CI")
        self.send("/done 2")
        self.assertEqual(self.send("/ready"), "#3 Ship the release")

    def test_rejects_cycles_and_supports_unlink(self):
        for title in ("One", "Two", "Three"):
            self.send("/task " + title)
        self.send("/depends 2 1")
        self.send("/depends 3 2")
        self.assertIn("dependency cycle", self.send("/depends 1 3"))
        self.assertIn("dependency cycle", self.send("/depends 1 1"))
        self.assertIn("Removed", self.send("/unlink 3 2"))
        self.assertIn("#3 Three", self.send("/ready"))

    def test_separates_users_and_groups(self):
        self.send("/task Private task")
        self.assertEqual(self.send("/tasks", owner=124), "No open tasks.")
        self.assertIn("was not found", self.send("/done 1", owner=124))
        self.assertIn("private chat", self.send("/task Do not save", owner=None))
        self.assertNotIn("Do not save", self.send("/tasks"))

    def test_survives_restart_without_duplicate_on_replayed_update(self):
        self.send("/task Review code", source=900)
        self.store = TaskStore(self.path)
        self.send("/task Review code", source=900)
        self.assertEqual(self.send("/tasks"), "#1 Review code")
        self.assertIn("#2", self.send("/task Build release", source=901))

    def test_validates_inputs_and_paginates(self):
        self.assertIn("1–160", self.send("/task " + "a" * 161))
        self.assertIn("Example", self.send("/depends not a number"))
        for n in range(1, 12):
            self.send(f"/task Check {n}")
        self.assertIn("Next page: /ready 2", self.send("/ready"))
        self.assertEqual(self.send("/ready 2"), "#11 Check 11")

    def test_empty_token_is_rejected(self):
        with self.assertRaises(ValueError):
            Telegram("")

    def test_poll_reads_updates_and_sends_only_command_reply(self):
        api = Mock()
        api.call.side_effect = [
            [
                {"update_id": 8, "message": {"chat": {"id": 123, "type": "private"}, "text": "hello"}},
                {"update_id": 9, "message": {"chat": {"id": 123, "type": "private"}, "text": "/task Check the build"}},
            ],
            {},
        ]
        self.assertEqual(poll_once(api, "demo_bot", self.store, offset=8), 10)
        self.assertEqual(api.call.call_args_list, [
            call("getUpdates", offset=8, timeout=25, allowed_updates=["message"]),
            call("sendMessage", chat_id=123, text="Task #1 added."),
        ])
        self.assertEqual(self.send("/tasks"), "#1 Check the build")

    def test_language_preference_is_per_user_and_persists(self):
        self.assertEqual(self.send("/lang zh"), "语言：简体中文。")
        self.store = TaskStore(self.path)
        self.assertEqual(self.send("/ping"), "机器人在线。")
        self.assertEqual(self.send("/ping", owner=124), "Bot is online.")
        self.assertEqual(self.send("/lang en"), "Language: English.")
        self.assertEqual(self.send("/ping"), "Bot is online.")

    def test_bug_plan_creates_four_ordered_tasks_without_duplicates(self):
        first = self.send("/dev bug Login fails", source=901)
        self.assertEqual(first, self.send("/dev bug Login fails", source=901))
        self.assertIn("#4 Deploy and verify the fix", first)
        self.assertEqual(self.send("/ready"), "#1 Reproduce the bug: Login fails")
        self.assertIn("Complete these first: #1", self.send("/done 2"))
        self.send("/done 1")
        self.assertEqual(self.send("/ready"), "#2 Fix the cause: Login fails")
        self.assertIn("#5", self.send("/task Next item"))

    def test_feature_plan_generates_chinese_steps(self):
        self.send("/lang zh")
        self.assertIn("确定验收标准", self.send("/dev feature 导出 CSV"))
        self.assertEqual(self.send("/ready"), "#1 确定验收标准: 导出 CSV")

    def test_workflow_at_capacity_is_atomic(self):
        with self.store.session(write=True) as db:
            db.execute("INSERT INTO tasks(owner,id,title) VALUES (123, 498, 'Prior task')")
        self.assertIn("500", self.send("/dev bug Login fails"))
        self.assertEqual(self.send("/tasks"), "#498 Prior task")
