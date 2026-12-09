import unittest

from snake_game.session import Session


class SessionTests(unittest.TestCase):
    def test_empty(self):
        s = Session()
        self.assertEqual((s.rounds_played, s.round_number, s.total_score, s.best_score), (0, 1, 0, 0))

    def test_rounds_accumulate(self):
        s = Session()
        self.assertTrue(s.finish_round(30))
        self.assertFalse(s.finish_round(10))
        self.assertTrue(s.finish_round(50))
        self.assertEqual((s.rounds_played, s.round_number), (3, 4))
        self.assertEqual((s.total_score, s.best_score), (90, 50))

    def test_zero_score_is_not_a_best(self):
        self.assertFalse(Session().finish_round(0))
