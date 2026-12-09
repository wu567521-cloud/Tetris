"""俄羅斯方塊的配色與方塊繪製功能。"""

import pygame


CELL_SIZE = 30
BLOCK_BORDER_COLOR = (20, 20, 30)

PIECE_COLORS = {
    "I": (0, 220, 220),
    "O": (240, 210, 0),
    "T": (160, 60, 200),
    "S": (60, 190, 80),
    "Z": (220, 60, 60),
    "J": (50, 100, 220),
    "L": (240, 140, 30),
}


def get_piece_color(kind):                                                                   #查詢方塊是否有在顏色表中
    """依方塊種類回傳 RGB 顏色；種類不在配色表時會提出錯誤。"""
    try:
        return PIECE_COLORS[kind]
    except KeyError:
        raise ValueError(f"未知的方塊種類：{kind}") from None


def _draw_colored_block(screen, column, row, color, cell_size):                              #在棋盤座標 (column, row) 畫出一格指定顏色的方塊。
    rectangle = pygame.Rect(
        column * cell_size,
        row * cell_size,
        cell_size,
        cell_size,
    )
    pygame.draw.rect(screen, color, rectangle)
    pygame.draw.rect(screen, BLOCK_BORDER_COLOR, rectangle, 2)


def draw_block(screen, column, row, kind, cell_size=CELL_SIZE):                              #在棋盤座標 (column, row) 畫出一格指定種類的方塊。
    """依方塊種類，在棋盤座標 (column, row) 畫出一格。"""
    if cell_size <= 0:
        raise ValueError("cell_size 必須大於 0")

    color = get_piece_color(kind)
    _draw_colored_block(screen, column, row, color, cell_size)


def draw_piece(screen, shape, piece_x, piece_y, kind, cell_size=CELL_SIZE):                 #根據方塊種類畫出完整一塊方塊
    """依 0/1 形狀矩陣畫出方塊，只繪製值為 1 的格子。"""
    if cell_size <= 0:
        raise ValueError("cell_size 必須大於 0")

    color = get_piece_color(kind)
    for shape_row, row in enumerate(shape):
        for shape_column, cell in enumerate(row):
            if cell:
                _draw_colored_block(
                    screen,
                    piece_x + shape_column,
                    piece_y + shape_row,
                    color,
                    cell_size,
                )
