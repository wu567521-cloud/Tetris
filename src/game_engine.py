import pygame
#需引用方塊類型的檔案來引入方塊到負責下落的函式裡
COLUMNS = 10
ROWS = 20

FPS = 60
def create_cross_board():
    board = [[-1 for _ in range(30)] for _ in range(30)]
    for r in range(30):
        for c in range(30):
            if (10 <= r < 20) or (10 <= c < 20):
                board[r][c] = 0
    return board

def rotate_board_clockwise(board):
    return [list(row) for row in zip(*board[::-1])]
 

def process_environment(board, should_rotate=False):
    if should_rotate:
        board = rotate_board_clockwise(board)

    for r in range(28, -1, -1):
        for c in range(30):
            cell = board[r][c]
            if cell <= 0:
                continue
                
            special_type = cell % 10
            if special_type == 3 and board[r + 1][c] == 0:
                board[r + 1][c] = cell
                board[r][c] = 0
                
    return board

def is_position_valid(shape, piece_x, piece_y):
    """
    檢查方塊目前的位置是否合法。
    只有形狀陣列中數字為 1 的格子需要檢查。
    """

    for shape_row in range(len(shape)):
        for shape_column in range(len(shape[shape_row])):
            if shape[shape_row][shape_column] == 0:
                continue

            board_column = piece_x + shape_column
            board_row = piece_y + shape_row

            # 檔案左、右邊界
            if board_column < 0 or board_column >= COLUMNS:
                return False

            # 檔案上、下邊界
            if board_row < 0 or board_row >= ROWS:
                return False

    return True

def drop(piece_x, piece_y, current_shape):
    new_y = piece_y + 1

    if is_position_valid(
        current_shape,
        piece_x,
        new_y
    ):
        piece_y = new_y
    else:
        print("方塊已經碰到底部")
    return piece_y, 0

def main():
    pygame.init()

    fall_interval = 1000
    fall_time = 0

    current_shape = SHAPES["T"] #SHAPES=方塊 
    piece_x = 3
    piece_y = 2

    clock = pygame.time.Clock()
    running = True


    while running:
        # 讀取事件      
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        if fall_time >= fall_interval:
            piece_y, fall_time = drop(
                piece_x,
                piece_y,
                current_shape
            )
        # 每秒最多更新 60 次
        elapsed_time = clock.tick(FPS)
        fall_time += elapsed_time
        
    pygame.quit()
def fall_one_row(row):
    return row + 1
# 用來記錄暫存區方塊的全域狀態（預設為 None，代表暫存區目前是空的）
held_block = None

def hold_block(current_block, is_hold):
    global held_block
    
    # 如果玩家沒有按下暫存鍵 (is_hold 為 False)，直接把原本的方塊原封不動還給他
    if not is_hold:
        return current_block
        
    # 情況 1：暫存區目前是空的
    if held_block is None:
        held_block = current_block
        # 回傳空陣列 [] 或 None，通知主程式「這個方塊已被收進倉庫，請生成下一個新方塊」
        return []  
        
    # 情況 2：暫存區已經有方塊了，兩者進行交換
    else:
        temp = held_block
        held_block = current_block
        return temp  # 回傳原本存在倉庫裡的方塊，讓它回到畫面上方開始掉落


def rotate_piece(board, piece_info, direction):

    # 取得方塊矩陣與它在地圖上的起始位置
    piece_matrix = piece_info["matrix"]
    start_row, start_col = piece_info["position"]

    # 確認旋轉方向是否正確
    if direction not in ("L", "R"):
        return board

    # 確認方塊矩陣是否為正方形
    size = len(piece_matrix)

    if size == 0 or any(len(row) != size for row in piece_matrix):
        return board

    # 確認遊戲地圖是否為有效的矩形
    if not board or not board[0]:
        return board

    board_cols = len(board[0])

    if any(len(row) != board_cols for row in board):
        return board

    # 複製原始地圖，避免直接修改原始資料
    new_board = [row[:] for row in board]

    # 第一步：暫時移除原本的方塊
    for row in range(size):
        for col in range(size):

            piece_code = piece_matrix[row][col]

            # 如果是空白位置，就跳過
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            # 確認原本的位置沒有超出地圖範圍
            if not (0 <= board_row < len(board) and
                    0 <= board_col < board_cols):
                return board

            # 確認地圖上的編碼與方塊資訊一致
            if new_board[board_row][board_col] != piece_code:
                return board

            # 將原本方塊佔據的位置暫時清空
            new_board[board_row][board_col] = 0

    # 第二步：建立旋轉後的方塊矩陣
    rotated_matrix = [
        [0 for _ in range(size)]
        for _ in range(size)
    ]

    # 根據旋轉方向重新排列矩陣
    for row in range(size):
        for col in range(size):

            if direction == "R":
                rotated_matrix[col][size - 1 - row] = piece_matrix[row][col]

            else:
                rotated_matrix[size - 1 - col][row] = piece_matrix[row][col]

    # 第三步：檢查旋轉後的位置是否合法
    for row in range(size):
        for col in range(size):

            piece_code = rotated_matrix[row][col]

            # 如果是空白位置，就不需要檢查
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            # 確認旋轉後的位置沒有超出地圖範圍
            if not (0 <= board_row < len(board) and
                    0 <= board_col < board_cols):
                return board

            # 旋轉後只能放置在空白位置
            # 不能覆蓋 -1 或其他方塊
            if new_board[board_row][board_col] != 0:
                return board

    # 第四步：將旋轉後的方塊寫回地圖
    for row in range(size):
        for col in range(size):

            piece_code = rotated_matrix[row][col]

            # 只有非空白位置才需要寫入地圖
            if piece_code != 0:
                board_row = start_row + row
                board_col = start_col + col

                new_board[board_row][board_col] = piece_code

    # 更新方塊資訊，讓下一次旋轉使用最新矩陣
    piece_info["matrix"] = rotated_matrix

    # 回傳更新後的完整地圖
    return new_board

def move_piece(board, direction, piece_info):

    # 確認移動方向是否合法
    if direction not in ("R", "L", "D"):
        return board, piece_info

    # 確認地圖格式是否正確
    if not isinstance(board, list) or not board:
        return board, piece_info

    if not isinstance(board[0], list) or not board[0]:
        return board, piece_info

    board_rows = len(board)
    board_cols = len(board[0])

    # 確認地圖每一列的長度一致
    if any(not isinstance(row, list) or len(row) != board_cols
           for row in board):
        return board, piece_info

    # 確認方塊資訊是否正確
    if not isinstance(piece_info, dict):
        return board, piece_info

    if "matrix" not in piece_info or "position" not in piece_info:
        return board, piece_info

    # 取得方塊矩陣與目前位置
    piece_matrix = piece_info["matrix"]
    start_row, start_col = (
        piece_info["position"][0],
        piece_info["position"][1]
    ) if isinstance(piece_info["position"], (list, tuple)) and \
         len(piece_info["position"]) == 2 else (None, None)

    # 確認方塊矩陣格式
    if not isinstance(piece_matrix, list) or not piece_matrix:
        return board, piece_info

    if not isinstance(piece_matrix[0], list) or not piece_matrix[0]:
        return board, piece_info

    matrix_rows = len(piece_matrix)
    matrix_cols = len(piece_matrix[0])

    # 確認矩陣每一列的長度一致
    if any(not isinstance(row, list) or len(row) != matrix_cols
           for row in piece_matrix):
        return board, piece_info

    # 確認矩陣只包含非負整數
    if any(not isinstance(value, int) or value < 0
           for row in piece_matrix for value in row):
        return board, piece_info

    # 確認方塊位置是否合法
    if not isinstance(start_row, int) or not isinstance(start_col, int):
        return board, piece_info

    # 確認方塊矩陣至少有一個有效格子
    if not any(value != 0 for row in piece_matrix for value in row):
        return board, piece_info

    # 複製原始地圖，避免直接修改原始資料
    new_board = [row[:] for row in board]

    # 第一步：確認並暫時移除原本的方塊
    for row in range(matrix_rows):
        for col in range(matrix_cols):

            piece_code = piece_matrix[row][col]

            # 零代表空白，不需要處理
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            # 確認原本的位置沒有超出地圖
            if not (0 <= board_row < board_rows and
                    0 <= board_col < board_cols):
                return board, piece_info

            # 確認地圖上的編碼與方塊資訊一致
            if new_board[board_row][board_col] != piece_code:
                return board, piece_info

            # 暫時清除方塊原本的位置
            new_board[board_row][board_col] = 0

    # 第二步：依照方向計算移動距離
    if direction == "R":
        move_row, move_col = 0, 1

    elif direction == "L":
        move_row, move_col = 0, -1

    else:
        move_row, move_col = 1, 0

    # 計算移動後的起始位置
    new_start_row = start_row + move_row
    new_start_col = start_col + move_col

    # 第三步：檢查移動後的位置是否合法
    for row in range(matrix_rows):
        for col in range(matrix_cols):

            piece_code = piece_matrix[row][col]

            # 空白位置不需要檢查
            if piece_code == 0:
                continue

            board_row = new_start_row + row
            board_col = new_start_col + col

            # 確認沒有超出地圖範圍
            if not (0 <= board_row < board_rows and
                    0 <= board_col < board_cols):
                return board, piece_info

            # 確認新位置為空白
            # -1 及其他方塊編碼都不能覆蓋
            if new_board[board_row][board_col] != 0:
                return board, piece_info

    # 第四步：將方塊寫入移動後的位置
    for row in range(matrix_rows):
        for col in range(matrix_cols):

            piece_code = piece_matrix[row][col]

            # 只寫入非空白位置
            if piece_code != 0:

                board_row = new_start_row + row
                board_col = new_start_col + col

                new_board[board_row][board_col] = piece_code

    # 第五步：更新方塊資訊
    updated_piece_info = piece_info.copy()

    # 保留原本的矩陣，僅更新位置
    updated_piece_info["position"] = [
        new_start_row,
        new_start_col
    ]

    # 回傳更新後的地圖與方塊資訊
    return new_board, updated_piece_info

