import unittest

from game_engine import (
    clear_full_rows,
    create_cross_board,
    move_piece,
    rotate_board_clockwise,
    rotate_world,
)
from block_handler import decode_piece_code, special_block
from main import place_piece_at_top, spawn_new_piece, try_hold_piece
from point計分模組 import ScoreTracker, calculate_line_score
from ui import get_game_over_action, get_game_over_button_rects


class GameLogicTests(unittest.TestCase):
    def test_spawn_centers_shape_using_occupied_cells(self):
        board = create_cross_board()
        piece_info = {
            "code": 21,
            "matrix": [[21, 21], [21, 21]],
        }

        updated_board, piece, success = place_piece_at_top(board, piece_info)

        self.assertTrue(success)
        self.assertEqual(piece["position"], [0, 14])
        self.assertEqual(updated_board[0][14:16], [21, 21])

    def test_failed_spawn_keeps_queue_and_board_unchanged(self):
        board = create_cross_board()
        for col in range(10, 20):
            board[1][col] = 11
        original_board = [row[:] for row in board]

        piece, queue, times, success, result_board = spawn_new_piece(
            board, [1], 12
        )

        self.assertFalse(success)
        self.assertIsNone(piece)
        self.assertEqual(queue, [1])
        self.assertEqual(times, 12)
        self.assertEqual(result_board, original_board)

    def test_world_rotation_accepts_both_directions(self):
        board = create_cross_board()
        board[10][10] = 11

        clockwise, _, cw_success = rotate_world(board, None, "R")
        counterclockwise, _, ccw_success = rotate_world(board, None, "L")

        self.assertTrue(cw_success)
        self.assertTrue(ccw_success)
        self.assertEqual(clockwise[10][19], 11)
        self.assertEqual(counterclockwise[19][10], 11)

    def test_rectangular_board_rotation_and_invalid_direction(self):
        board = [[1, 2, 3], [4, 5, 6]]

        self.assertEqual(
            rotate_board_clockwise(board, "L"),
            [[3, 6], [2, 5], [1, 4]],
        )
        with self.assertRaises(ValueError):
            rotate_board_clockwise(board, "X")

    def test_move_rejects_invalid_direction_explicitly(self):
        board = create_cross_board()
        piece_info = {
            "code": 21,
            "matrix": [[21, 21], [21, 21]],
            "position": [0, 14],
        }
        board[0][14:16] = [21, 21]
        board[1][14:16] = [21, 21]

        with self.assertRaises(ValueError):
            move_piece(board, "UP", piece_info)

    def test_piece_code_fields_remain_decodable_after_many_spawns(self):
        code = 999999 * 10000 + 70 + 3

        self.assertEqual(decode_piece_code(code), (999999, 7, 3))
        with self.assertRaises(ValueError):
            decode_piece_code(14)

    def test_special_block_weights_can_force_an_attribute(self):
        self.assertEqual(special_block((0, 0, 1)), 3)
        with self.assertRaises(ValueError):
            special_block((0, 0, 0))

    def test_failed_hold_swap_preserves_active_and_held_pieces(self):
        board = create_cross_board()
        active_piece = {
            "code": 21,
            "matrix": [[21, 21], [21, 21]],
            "position": [3, 14],
        }
        board[3][14:16] = [21, 21]
        board[4][14:16] = [21, 21]
        for col in range(10, 20):
            board[1][col] = 11
        held_piece = {
            "code": 11,
            "matrix": [
                [0, 0, 0, 0],
                [11, 11, 11, 11],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
            ],
        }
        original_board = [row[:] for row in board]

        result = try_hold_piece(
            board, active_piece, held_piece, [3, 4], 20
        )

        self.assertFalse(result[-1])
        self.assertEqual(result[0], original_board)
        self.assertIs(result[1], active_piece)
        self.assertIs(result[2], held_piece)
        self.assertEqual(result[3:5], ([3, 4], 20))

    def test_multi_row_clear_score_does_not_fail_above_four(self):
        board = create_cross_board()
        for row in range(5):
            for col in range(10, 20):
                board[row][col] = 11

        _, cleared_lines = clear_full_rows(board)
        tracker = ScoreTracker()
        tracker.clear_lines(cleared_lines)

        self.assertEqual(cleared_lines, 5)
        self.assertEqual(calculate_line_score(5), 900)
        self.assertEqual(tracker.get_status()["score"], 900)

    def test_line_score_uses_pre_clear_level(self):
        tracker = ScoreTracker()
        tracker.clear_lines(4)
        tracker.clear_lines(4)
        tracker.clear_lines(1)

        self.assertEqual(tracker.clear_lines(1), 100)
        self.assertEqual(tracker.get_status(), {
            "score": 1800,
            "lines": 10,
            "level": 2,
        })

    def test_game_over_buttons_have_clickable_actions(self):
        screen_size = (800, 800)
        buttons = get_game_over_button_rects(screen_size)

        self.assertEqual(set(buttons), {"restart", "title", "quit"})
        for action, rect in buttons.items():
            self.assertEqual(
                get_game_over_action(rect.center, screen_size),
                action,
            )
        self.assertIsNone(get_game_over_action((0, 0), screen_size))


if __name__ == "__main__":
    unittest.main()
