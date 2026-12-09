
import random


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
    """依照正常、鉚釘、流沙的權重回傳特殊屬性。"""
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


def delete_piece(piece_code, board):

    # 確認傳入的是有效的方塊編碼
    if not isinstance(piece_code, int) or piece_code <= 0:
        return piece_code, board

    # 複製原始地圖，避免直接修改原始資料
    new_board = [row[:] for row in board]

    # 搜尋整張地圖
    for row in range(len(new_board)):
        for col in range(len(new_board[row])):

            # 找出與指定完整編碼相同的位置
            if new_board[row][col] == piece_code:

                # 將指定方塊的位置清空
                new_board[row][col] = 0

    # 回傳原始編碼及刪除後的地圖
    return piece_code, new_board
