import unittest

from mixingchat.audio import CHAT, GAME, IGNORED, classify
from mixingchat.balance import Balance
from mixingchat.config import DEFAULT_CONFIG


class BalanceTests(unittest.TestCase):
    def test_three_positions(self):
        b = Balance(steps=1)
        self.assertEqual((b.levels().game, b.levels().chat), (1.0, 1.0))
        self.assertEqual(b.label(), "CENTRO")
        b.toward_game()
        self.assertEqual((b.levels().game, b.levels().chat), (1.0, 0.0))
        self.assertEqual(b.label(), "FULL JUEGO")
        b.toward_game()  # no pasa del extremo
        self.assertEqual(b.position, 1)
        b.toward_chat(); b.toward_chat()
        self.assertEqual((b.levels().game, b.levels().chat), (0.0, 1.0))
        self.assertEqual(b.label(), "FULL CHAT")
        b.toward_chat()
        self.assertEqual(b.position, -1)
        b.center()
        self.assertEqual(b.position, 0)

    def test_min_volume_and_steps(self):
        b = Balance(steps=2, min_volume=0.2)
        b.toward_game()
        self.assertAlmostEqual(b.levels().chat, 0.6)
        b.toward_game()
        self.assertAlmostEqual(b.levels().chat, 0.2)
        self.assertEqual(b.levels().game, 1.0)

    def test_set_steps_keeps_extreme(self):
        b = Balance(steps=1, position=-1)
        b.set_steps(3)
        self.assertEqual(b.position, -3)
        b.set_steps(1)
        self.assertEqual(b.position, -1)


class ClassifyTests(unittest.TestCase):
    def test_defaults(self):
        cfg = dict(DEFAULT_CONFIG)
        self.assertEqual(classify("Discord.exe", cfg), CHAT)
        self.assertEqual(classify("discord.EXE", cfg), CHAT)
        self.assertEqual(classify("Spotify.exe", cfg), IGNORED)
        self.assertEqual(classify("VALORANT-Win64-Shipping.exe", cfg), GAME)

    def test_list_mode(self):
        cfg = dict(DEFAULT_CONFIG, game_mode="list", game_apps=["cs2.exe"])
        self.assertEqual(classify("cs2.exe", cfg), GAME)
        self.assertEqual(classify("chrome.exe", cfg), IGNORED)


if __name__ == "__main__":
    unittest.main()
