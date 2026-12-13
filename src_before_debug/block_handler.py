
import random


PIECE_COLORS = {
    "I": (53, 207, 227),
    "O": (241, 204, 74),
    "T": (166, 91, 208),
    "S": (71, 181, 103),
    "Z": (221, 80, 76),
    "J": (74, 121, 210),
    "L": (229, 145, 65),
}

TYPE_ID_TO_KIND = {
    1: "I",
    2: "O",
    3: "T",
    4: "S",
    5: "Z",
    6: "J",
    7: "L",
}

ID_TO_COLOR = {
    piece_id: PIECE_COLORS[kind]
    for piece_id, kind in TYPE_ID_TO_KIND.items()
}

SHAPES_MATRIX = {
    1: [[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]],
    2: [[1, 1], [1, 1]],
    3: [[0, 1, 0], [1, 1, 1], [0, 0, 0]],
    4: [[0, 1, 1], [1, 1, 0], [0, 0, 0]],
    5: [[1, 1, 0], [0, 1, 1], [0, 0, 0]],
    6: [[1, 0, 0], [1, 1, 1], [0, 0, 0]],
    7: [[0, 0, 1], [1, 1, 1], [0, 0, 0]],
}


def generate_piece(queue, times):

    # 定義七種方塊的編碼
    piece_types = [1, 2, 3, 4, 5, 6, 7]

    # 複製佇列，避免直接修改外部傳入的資料
    queue = list(queue)

    # 確認 times 編號是否在三位數範圍
    if not isinstance(times, int) or not 0 <= times <= 999:
        raise ValueError("times 必須介於 0 到 999")

    # 確認佇列內的方塊編碼是否合法
    if any(piece not in piece_types for piece in queue):
        raise ValueError("queue 包含無效的方塊編碼")

    # 如果佇列已經清空，就產生新的一組七種方塊
    if not queue:
        queue = piece_types.copy()
        random.shuffle(queue)

    # 取出佇列中的第一個方塊
    piece_type = queue.pop(0)

    # 組合方塊編碼
    a = piece_type * 10 + times * 10000

    # 下一次使用的 times 編號
    next_times = times + 1

    # 回傳方塊編碼、剩餘佇列及下一個編號
    return a, queue, next_times


def special_block():
    num = random.randint(1, 4)
    if num == 1 or num == 2:
        return 1
    elif num == 3:
        return 2
    elif num == 4:
        return 3


def get_piece_color(kind):
    """依方塊種類回傳 RGB 顏色。"""
    if kind not in PIECE_COLORS:
        raise ValueError(f"未知的方塊種類：{kind}")
    return PIECE_COLORS[kind]


def encode_piece(times, piece_kind, special=1, color=0):
    """依簡介中的資料結構將方塊資料編碼為整數。"""
    if not isinstance(times, int) or not 0 <= times <= 999:
        raise ValueError("times 必須介於 0 到 999")
    if piece_kind not in TYPE_ID_TO_KIND:
        raise ValueError("未知的方塊種類")
    if not isinstance(special, int) or special not in (1, 2, 3):
        raise ValueError("特殊方塊編碼必須為 1、2 或 3")
    if not isinstance(color, int) or not 0 <= color <= 99:
        raise ValueError("方塊顏色必須介於 0 到 99")
    return times * 10000 + color * 100 + piece_kind * 10 + special


def decode_piece(piece_code):
    """將方塊編碼拆解為 times、顏色、種類與特殊屬性。"""
    if not isinstance(piece_code, int):
        raise TypeError("piece_code 必須是整數")
    if piece_code < 0:
        raise ValueError("piece_code 不可為負數")
    return {
        "times": (piece_code // 10000) % 1000,
        "color": (piece_code // 100) % 100,
        "kind": (piece_code // 10) % 10,
        "special": piece_code % 10,
    }


def merge_piece(piece_code, board):
    """將方塊編碼套用到形狀矩陣中的方塊格。"""
    if not isinstance(board, list) or any(not isinstance(row, list) for row in board):
        raise TypeError("board 必須是二維串列")
    if board and any(len(row) != len(board[0]) for row in board):
        raise ValueError("board 每一列必須有相同欄數")
    if any(cell not in (0, 1) for row in board for cell in row):
        raise ValueError("形狀矩陣的格子必須是 0 或 1")
    if not isinstance(piece_code, int) or isinstance(piece_code, bool) or piece_code <= 0:
        raise ValueError("piece_code 必須是正整數")
    return piece_code, [
        [piece_code if cell else 0 for cell in row]
        for row in board
    ]


def split_piece(piece_code, board):
    """從地圖中切割指定編碼的方塊。"""
    if not isinstance(piece_code, int):
        raise TypeError("piece_code 必須是整數")
    if not isinstance(board, list):
        raise TypeError("board 必須是二維串列")
    new_board = [row[:] for row in board]
    for r, row in enumerate(new_board):
        for c, cell in enumerate(row):
            if cell == piece_code:
                new_board[r][c] = 0
    return piece_code, new_board


def delete_piece(piece_code, board):
    """移除指定編碼的所有格子。"""
    if not isinstance(piece_code, int) or piece_code <= 0:
        return piece_code, board
    return split_piece(piece_code, board)
