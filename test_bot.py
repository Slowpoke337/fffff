import unittest
from unittest.mock import Mock, call

from bot import Telegram, poll_once, reply_for


class CommandTests(unittest.TestCase):
    def test_quick_commands(self):
        self.assertIn("/roll", reply_for("/start", "demo_bot"))
        self.assertIn("/ping", reply_for("/help", "demo_bot"))
        self.assertEqual(reply_for("/ping@DEMO_BOT", "demo_bot"), "Понг!")

    def test_ignores_other_messages_and_bots(self):
        for text in ("привет", "/unknown", "/ping@other_bot", "/start@"):
            with self.subTest(text=text):
                self.assertIsNone(reply_for(text, "demo_bot"))

    def test_dice_default_and_upper_bound(self):
        self.assertEqual(reply_for("/roll", "demo_bot", lambda n: 0), "🎲 d6: 1")
        self.assertEqual(reply_for("/roll 100", "demo_bot", lambda n: n - 1), "🎲 d100: 100")

    def test_rejects_bad_dice_arguments(self):
        for arg in ("1", "101", "-2", "6 7", "a", "9" * 5000):
            with self.subTest(arg=arg[:12]):
                self.assertIn("от 2 до 100", reply_for("/roll " + arg, "demo_bot"))

    def test_empty_token_is_rejected(self):
        with self.assertRaises(ValueError):
            Telegram("")

    def test_poll_reads_updates_and_sends_only_command_reply(self):
        api = Mock()
        api.call.side_effect = [
            [
                {"update_id": 8, "message": {"chat": {"id": 123}, "text": "привет"}},
                {"update_id": 9, "message": {"chat": {"id": 123}, "text": "/ping"}},
            ],
            {},
        ]
        self.assertEqual(poll_once(api, "demo_bot", offset=8), 10)
        self.assertEqual(api.call.call_args_list, [
            call("getUpdates", offset=8, timeout=25, allowed_updates=["message"]),
            call("sendMessage", chat_id=123, text="Понг!"),
        ])


if __name__ == "__main__":
    unittest.main()
