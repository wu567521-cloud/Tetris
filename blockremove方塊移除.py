import pygame


COLS = 10
ROWS = 8
CELL_SIZE = 48
BOARD_X = 120
BOARD_Y = 100
WIDTH = BOARD_X * 2 + COLS * CELL_SIZE
HEIGHT = 600

def clear_full_rows(board):
    """移除填滿的列，並在棋盤最上方補回空列。

    board 是二維串列，None 代表空格。回傳新的棋盤和消除列數；
    傳入的 board 不會被修改。
    """
    if not board:
        return [], 0

    width = len(board[0])
    if width == 0 or any(len(row) != width for row in board):
        raise ValueError("棋盤必須有欄位，而且每一列的欄數都要相同")

    # 只留下仍有空格的列；沒有空格的列就是要消除的完整列。
    remaining_rows = [row[:] for row in board if any(cell is None for cell in row)]
    cleared = len(board) - len(remaining_rows)

    # 消除幾列，就在頂端補幾列空列，讓棋盤高度維持不變。
    empty_rows = [[None] * width for _ in range(cleared)]
    return empty_rows + remaining_rows, cleared
