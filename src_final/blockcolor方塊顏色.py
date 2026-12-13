"""相容匯出；顏色資料位於 block_handler.py，繪製功能位於 ui.py。"""

from block_handler import PIECE_COLORS, get_piece_color
from ui import draw_block, draw_piece

CELL_SIZE = 30
BLOCK_BORDER_COLOR = (20, 20, 30)

__all__ = [
    "BLOCK_BORDER_COLOR",
    "CELL_SIZE",
    "PIECE_COLORS",
    "draw_block",
    "draw_piece",
    "get_piece_color",
]
