
import random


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
    1: (53, 207, 227),
    2: (241, 204, 74),
    3: (166, 91, 208),
    4: (71, 181, 103),
    5: (221, 80, 76),
    6: (74, 121, 210),
    7: (229, 145, 65),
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

PIECE_COLORS = {
    kind: ID_TO_COLOR[piece_id]
    for piece_id, kind in TYPE_ID_TO_KIND.items()
}


def generate_piece(queue, times):

    # 定義七種方塊的編碼
    piece_types = [1, 2, 3, 4, 5, 6, 7]

    # 複製佇列，避免直接修改外部傳入的資料
    queue = list(queue)

    # times 編號會持續累加，避免長時間遊玩後因三位數限制中斷。
    if not isinstance(times, int) or isinstance(times, bool) or times < 0:
        raise ValueError("times 必須是非負整數")

    # 確認佇列內的方塊編碼是否合法
    if any(
        not isinstance(piece, int)
        or isinstance(piece, bool)
        or piece not in piece_types
        for piece in queue
    ):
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

def special_block(weights=(2, 1, 1)):
    """依照正常、鉚釘、流沙的權重回傳特殊屬性。

    備註：預設權重為 2:1:1，恢復一般方塊的原始數量比例。
    流沙方塊的速度另外處理，不會藉由增加權重來讓數量加倍。
    """
    if (
        len(weights) != 3
        or any(
            not isinstance(weight, int)
            or isinstance(weight, bool)
            or weight < 0
            for weight in weights
        )
        or sum(weights) == 0
    ):
        raise ValueError("weights 必須是至少一個正數的三個非負整數")
    return random.choices((1, 2, 3), weights=weights, k=1)[0]


def decode_piece_code(code):
    """回傳編碼中的生成序號、方塊種類與特殊屬性。"""
    if not isinstance(code, int) or isinstance(code, bool) or code <= 0:
        raise ValueError("方塊編碼必須是正整數")
    piece_type = (code // 10) % 10
    special_attr = code % 10
    if piece_type not in range(1, 8) or special_attr not in (1, 2, 3):
        raise ValueError("方塊編碼包含無效種類或特殊屬性")
    return code // 10000, piece_type, special_attr


def encode_piece_code(times, piece_type, special_attr, color=None):
    """組合方塊生成序號、種類與特殊屬性；顏色欄位保留為相容參數。"""
    if not isinstance(times, int) or isinstance(times, bool) or times < 0:
        raise ValueError("times 必須是非負整數")
    if piece_type not in TYPE_ID_TO_KIND:
        raise ValueError("方塊種類必須介於 1 到 7")
    if special_attr not in (1, 2, 3):
        raise ValueError("特殊屬性必須為 1、2 或 3")
    if color is not None:
        if not isinstance(color, int) or isinstance(color, bool) or not 0 <= color <= 99:
            raise ValueError("顏色編碼必須介於 0 到 99")
    return times * 10000 + piece_type * 10 + special_attr


def get_piece_color(kind):
    """依方塊種類回傳 RGB 顏色。"""
    if kind not in PIECE_COLORS:
        raise ValueError(f"未知的方塊種類：{kind}")
    return PIECE_COLORS[kind]


def merge_piece(piece_code, board):
    """將編碼寫入形狀矩陣內的方塊格，並回傳編碼與新矩陣。"""
    if not isinstance(board, list) or any(not isinstance(row, list) for row in board):
        raise TypeError("board 必須是二維 list")
    if board and any(len(row) != len(board[0]) for row in board):
        raise ValueError("board 每一列必須有相同欄數")
    if any(
        not isinstance(cell, int)
        or isinstance(cell, bool)
        or cell not in (0, 1)
        for row in board
        for cell in row
    ):
        raise ValueError("形狀矩陣的格子必須是 0 或 1")
    decode_piece_code(piece_code)
    merged_board = [
        [piece_code if cell else 0 for cell in row]
        for row in board
    ]
    return piece_code, merged_board


def split_piece(piece_code, board):
    """從棋盤中移除指定編碼的方塊格。"""
    decode_piece_code(piece_code)
    if not isinstance(board, list):
        raise TypeError("board 必須是二維串列")
    new_board = [row[:] for row in board]
    for row_index, row in enumerate(new_board):
        for col_index, cell in enumerate(row):
            if cell == piece_code:
                new_board[row_index][col_index] = 0
    return piece_code, new_board


def delete_piece(piece_code, board):
    """舊名稱相容入口；切割邏輯集中於 split_piece。"""
    if not isinstance(piece_code, int) or piece_code <= 0:
        return piece_code, board
    return split_piece(piece_code, board)
