import random
import unittest

from snake_game.config import BoardConfig
from snake_game.model import Direction, GameState, Status, StepResult


def make_state(width=10, height=10, obstacles=(), seed=1):
    return GameState(BoardConfig(width, height, frozenset(obstacles)), random.Random(seed))


class InitTests(unittest.TestCase):
    def test_initial_snake_and_food(self):
        s = make_state(obstacles={(1, 1), (2, 2)})
        self.assertEqual(s.snake, [(5, 5), (4, 5), (3, 5)])
        self.assertEqual(s.direction, Direction.RIGHT)
        self.assertEqual(s.status, Status.RUNNING)
        self.assertNotIn(s.food, s.snake)
        self.assertNotIn(s.food, s.config.obstacles)

    def test_food_never_on_snake_or_obstacle(self):
        obstacles = {(x, y) for x in range(10) for y in range(0, 10, 2)} - {(5, 5), (4, 5), (3, 5)}
        for seed in range(100):
            s = make_state(obstacles=obstacles, seed=seed)
            self.assertNotIn(s.food, s.snake)
            self.assertNotIn(s.food, obstacles)


class MovementTests(unittest.TestCase):
    def test_moves_forward(self):
        s = make_state()
        s.food = (0, 0)
        self.assertEqual(s.step(), StepResult.MOVED)
        self.assertEqual(s.snake, [(6, 5), (5, 5), (4, 5)])

    def test_cannot_reverse(self):
        s = make_state()
        s.food = (0, 0)
        self.assertFalse(s.turn(Direction.LEFT))
        s.step()
        self.assertEqual(s.snake[0], (6, 5))

    def test_turn_and_no_reverse_within_one_tick(self):
        s = make_state()
        s.food = (0, 0)
        self.assertTrue(s.turn(Direction.UP))
        self.assertFalse(s.turn(Direction.DOWN))  # would reverse the queued UP
        s.step()
        self.assertEqual(s.snake[0], (5, 4))

    def test_wall_collision(self):
        s = make_state(8, 8)
        s.food = (0, 0)
        result = None
        for _ in range(10):
            result = s.step()
            if result == StepResult.DIED:
                break
        self.assertEqual(s.status, Status.HIT_WALL)
        self.assertEqual(s.collision, (8, 4))
        self.assertTrue(s.is_over)

    def test_obstacle_collision(self):
        s = make_state(obstacles={(7, 5)})
        s.food = (0, 0)
        s.step()
        before = list(s.snake)
        self.assertEqual(s.step(), StepResult.DIED)
        self.assertEqual(s.status, Status.HIT_OBSTACLE)
        self.assertEqual(s.collision, (7, 5))
        self.assertEqual(s.snake, before)

    def test_self_collision(self):
        s = make_state()
        s.snake = [(5, 5), (6, 5), (6, 6), (5, 6), (4, 6)]
        s.direction = Direction.DOWN
        s.food = (0, 0)
        self.assertEqual(s.step(), StepResult.DIED)
        self.assertEqual(s.status, Status.HIT_SELF)

    def test_moving_into_vacated_tail_is_legal(self):
        s = make_state()
        s.snake = [(5, 5), (6, 5), (6, 6), (5, 6)]
        s.direction = Direction.DOWN
        s.food = (0, 0)
        self.assertEqual(s.step(), StepResult.MOVED)

    def test_step_after_game_over_changes_nothing(self):
        s = make_state(8, 8)
        s.food = (0, 0)
        while s.step() != StepResult.DIED:
            pass
        snap = list(s.snake)
        self.assertEqual(s.step(), StepResult.DIED)
        self.assertEqual(s.snake, snap)


class FoodTests(unittest.TestCase):
    def test_eating_grows_and_respawns(self):
        s = make_state()
        s.food = (6, 5)
        self.assertEqual(s.step(), StepResult.ATE)
        self.assertEqual(len(s.snake), 4)
        self.assertNotIn(s.food, s.snake)

    def test_eating_scores(self):
        s = make_state()
        s.food = (6, 5)
        s.step()
        self.assertEqual(s.score, 10)
        self.assertEqual(s.foods_eaten, 1)
        s.food = (0, 0)
        s.step()
        self.assertEqual(s.score, 10)

    def test_win_when_board_is_full(self):
        s = GameState(BoardConfig(4, 1), random.Random(0))  # a single free cell left
        self.assertEqual(s.food, (3, 0))
        self.assertEqual(s.step(), StepResult.WON)
        self.assertEqual(s.status, Status.WON)
        self.assertIsNone(s.food)


class UndoTests(unittest.TestCase):
    def test_undo_restores_position(self):
        s = make_state()
        s.food = (0, 0)
        s.step()
        s.step()
        self.assertTrue(s.undo())
        self.assertEqual(s.snake[0], (6, 5))

    def test_undo_restores_eaten_food_and_score(self):
        s = make_state()
        s.food = (6, 5)
        s.step()
        self.assertEqual(s.score, 10)
        self.assertTrue(s.undo())
        self.assertEqual((s.score, len(s.snake), s.food), (0, 3, (6, 5)))

    def test_undo_reverts_fatal_move(self):
        s = make_state(8, 8)
        s.food = (0, 0)
        while s.step() != StepResult.DIED:
            pass
        self.assertTrue(s.undo())
        self.assertEqual(s.status, Status.RUNNING)
        self.assertIsNone(s.collision)

    def test_undo_without_history(self):
        self.assertFalse(make_state().undo())


if __name__ == "__main__":
    unittest.main()
