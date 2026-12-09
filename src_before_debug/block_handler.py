
import random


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
    import random
    num = random.randint(1, 4)
    if(num==1 or num==2):
        return 1
    elif(num==3):
        return 2
    elif(num==4):
        return 3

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
