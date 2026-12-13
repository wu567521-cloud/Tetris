"""相容入口；方塊顏色已合併至 block_handler.py 與 ui.py。"""

import pygame

from block_handler import PIECE_COLORS, get_piece_color

CELL_SIZE = 30
BLOCK_BORDER_COLOR = (20, 20, 30)


def _draw_colored_block(screen, column, row, color, cell_size):
    rectangle = pygame.Rect(column * cell_size, row * cell_size, cell_size, cell_size)
    pygame.draw.rect(screen, color, rectangle)
    pygame.draw.rect(screen, BLOCK_BORDER_COLOR, rectangle, 2)


def draw_block(screen, column, row, kind, cell_size=CELL_SIZE):
    if cell_size <= 0:
        raise ValueError("cell_size 必須大於 0")
    _draw_colored_block(screen, column, row, get_piece_color(kind), cell_size)


def draw_piece(screen, shape, piece_x, piece_y, kind, cell_size=CELL_SIZE):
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
