# ==========================================
# 全域常數設定（統一為 30x30 十字地圖）
# ==========================================
COLUMNS = 30
ROWS = 30
FPS = 60

# ==========================================
# 1.1 環境處理模組
# ==========================================
def create_cross_board():
    """建立 30x30 十字地圖，-1 為牆壁禁區，0 為可通行空格。"""
    board = [[-1 for _ in range(COLUMNS)] for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLUMNS):
            if (10 <= r < 20) or (10 <= c < 20):
                board[r][c] = 0
    return board


def rotate_board_clockwise(board):
    """將 30x30 二維陣列順時針旋轉 90 度。"""
    return [list(row) for row in zip(*board[::-1])]


def process_environment(board, should_rotate=False):
    """處理每 20 秒的地圖旋轉，以及流沙 (3) 受重力下落的物理效果。"""
    if should_rotate:
        board = rotate_board_clockwise(board)

    # 由下往上掃描，讓流沙往下掉；正常方塊 (1) 與鉚釘 (2) 固定不動
    for r in range(ROWS - 2, -1, -1):
        for c in range(COLUMNS):
            cell = board[r][c]
            if cell <= 0:
                continue

            special_type = cell % 10
            if special_type == 3 and board[r + 1][c] == 0:
                board[r + 1][c] = cell
                board[r][c] = 0

    return board


def fall_one_row(row):
    """回傳方塊下落一列後的列座標。"""
    if not isinstance(row, int):
        raise TypeError("row 必須是整數")
    return row + 1


# ==========================================
# 1.4 方塊消除模組
# ==========================================
def clear_full_rows(board):
    """消除已填滿的列，並在頂端補回相同數量的空列。"""
    if not isinstance(board, list):
        raise TypeError("board 必須是二維串列")
    if not board:
        return [], 0
    if not isinstance(board[0], list):
        raise TypeError("board 必須是二維串列")

    width = len(board[0])
    if width == 0 or any(not isinstance(row, list) or len(row) != width for row in board):
        raise ValueError("棋盤必須是相同欄數的二維串列")

    remaining_rows = []
    uses_none = any(cell is None for row in board for cell in row)
    for row in board:
        playable_cells = [cell for cell in row if cell != -1]
        if uses_none:
            is_full = bool(playable_cells) and all(cell is not None for cell in playable_cells)
        else:
            is_full = bool(playable_cells) and all(
                cell is not None and cell != 0 for cell in playable_cells
            )
        if not is_full:
            remaining_rows.append(row[:])

    cleared = len(board) - len(remaining_rows)
    empty_row = [
        -1 if cell == -1 else (None if cell is None else 0)
        for cell in board[0]
    ]
    return [empty_row[:] for _ in range(cleared)] + remaining_rows, cleared


def clear_lines(board, score=0, queue=None):
    """消除完整列並回傳棋盤、更新後的分數及原佇列。"""
    cleared_board, cleared = clear_full_rows(board)
    return cleared_board, score + calculate_line_score(cleared), queue


POINTS = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}


def calculate_drop_score(distance, hard_drop=False):
    """計算軟降或硬降分數。"""
    if not isinstance(distance, int) or isinstance(distance, bool):
        raise TypeError("下降格數必須是整數")
    if distance < 0:
        raise ValueError("下降格數不能為負數")
    return distance * (2 if hard_drop else 1)


def calculate_line_score(cleared_lines, level=1):
    """計算消行分數，分數乘上消行前的等級。"""
    if not isinstance(cleared_lines, int) or isinstance(cleared_lines, bool):
        raise TypeError("消行數必須是整數")
    if not isinstance(level, int) or isinstance(level, bool):
        raise TypeError("等級必須是整數")
    if not 0 <= cleared_lines <= 4:
        raise ValueError("一次最多只能消除 4 行")
    if level < 1:
        raise ValueError("等級最小為 1")
    return POINTS[cleared_lines] * level


class ScoreTracker:
    """保存並更新分數、消行數與等級。"""

    def __init__(self, lines_per_level=10):
        if not isinstance(lines_per_level, int) or isinstance(lines_per_level, bool):
            raise TypeError("升級所需行數必須是整數")
        if lines_per_level < 1:
            raise ValueError("升級所需行數至少為 1")
        self.lines_per_level = lines_per_level
        self.reset()

    def reset(self):
        self.score = 0
        self.lines = 0
        self.level = 1

    def add_soft_drop(self, distance=1):
        gain = calculate_drop_score(distance)
        self.score += gain
        return gain

    def add_hard_drop(self, distance):
        gain = calculate_drop_score(distance, hard_drop=True)
        self.score += gain
        return gain

    def clear_lines(self, cleared_lines):
        gain = calculate_line_score(cleared_lines, self.level)
        self.score += gain
        self.lines += cleared_lines
        self.level = 1 + self.lines // self.lines_per_level
        return gain

    def lock(self, cleared_lines=0, soft_drop_distance=0, hard_drop_distance=0):
        if not isinstance(cleared_lines, int) or isinstance(cleared_lines, bool):
            raise TypeError("消行數必須是整數")
        if not 0 <= cleared_lines <= 4:
            raise ValueError("一次最多只能消除 4 行")
        gain = calculate_drop_score(soft_drop_distance)
        gain += calculate_drop_score(hard_drop_distance, hard_drop=True)
        gain += calculate_line_score(cleared_lines, self.level)
        self.score += gain
        self.lines += cleared_lines
        self.level = 1 + self.lines // self.lines_per_level
        return gain

    def get_status(self):
        return {
            "score": self.score,
            "lines": self.lines,
            "level": self.level,
        }


# ==========================================
# 1.2 方塊下落模組
# ==========================================
def is_position_valid(shape, piece_x, piece_y):
    """檢查方塊目前的位置是否合法（不超出 30x30 邊界）。"""
    for shape_row in range(len(shape)):
        for shape_column in range(len(shape[shape_row])):
            if shape[shape_row][shape_column] == 0:
                continue

            board_column = piece_x + shape_column
            board_row = piece_y + shape_row

            # 左右邊界檢查
            if board_column < 0 or board_column >= COLUMNS:
                return False

            # 上下邊界檢查
            if board_row < 0 or board_row >= ROWS:
                return False

    return True


def drop(piece_x, piece_y, current_shape):
    """控制方塊往下掉落一格。"""
    new_y = piece_y + 1

    if is_position_valid(current_shape, piece_x, new_y):
        piece_y = new_y
    else:
        print("方塊已經碰到底部")
    return piece_y, 0


# ==========================================
# 1.3 方塊旋轉模組
# ==========================================
def rotate_piece(board, piece_info, direction):
    """控制玩家正在操控的單一方塊順時針 (R) 或逆時針 (L) 旋轉。"""
    piece_matrix = piece_info["matrix"]
    start_row, start_col = piece_info["position"]

    if direction not in ("L", "R"):
        return board

    size = len(piece_matrix)
    if size == 0 or any(len(row) != size for row in piece_matrix):
        return board

    if not board or not board[0]:
        return board

    board_cols = len(board[0])
    if any(len(row) != board_cols for row in board):
        return board

    new_board = [row[:] for row in board]

    # 第一步：暫時移除原本的方塊
    for row in range(size):
        for col in range(size):
            piece_code = piece_matrix[row][col]
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            if not (0 <= board_row < len(board) and 0 <= board_col < board_cols):
                return board

            if new_board[board_row][board_col] != piece_code:
                return board

            new_board[board_row][board_col] = 0

    # 第二步：建立旋轉後的方塊矩陣
    rotated_matrix = [[0 for _ in range(size)] for _ in range(size)]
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
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            if not (0 <= board_row < len(board) and 0 <= board_col < board_cols):
                return board

            if new_board[board_row][board_col] != 0:
                return board

    # 第四步：將旋轉後的方塊寫回地圖
    for row in range(size):
        for col in range(size):
            piece_code = rotated_matrix[row][col]
            if piece_code != 0:
                board_row = start_row + row
                board_col = start_col + col
                new_board[board_row][board_col] = piece_code

    piece_info["matrix"] = rotated_matrix
    return new_board


# ==========================================
# 1.5 方塊移動模組
# ==========================================
def move_piece(board, direction, piece_info):
    """控制方塊往左 (L)、右 (R) 或下 (D) 移動一格。"""
    if direction not in ("R", "L", "D"):
        return board, piece_info

    if not isinstance(board, list) or not board:
        return board, piece_info

    if not isinstance(board[0], list) or not board[0]:
        return board, piece_info

    board_rows = len(board)
    board_cols = len(board[0])

    if any(not isinstance(row, list) or len(row) != board_cols for row in board):
        return board, piece_info

    if not isinstance(piece_info, dict):
        return board, piece_info

    if "matrix" not in piece_info or "position" not in piece_info:
        return board, piece_info

    piece_matrix = piece_info["matrix"]
    start_row, start_col = (
        piece_info["position"][0],
        piece_info["position"][1]
    ) if isinstance(piece_info["position"], (list, tuple)) and len(piece_info["position"]) == 2 else (None, None)

    if not isinstance(piece_matrix, list) or not piece_matrix:
        return board, piece_info

    if not isinstance(piece_matrix[0], list) or not piece_matrix[0]:
        return board, piece_info

    matrix_rows = len(piece_matrix)
    matrix_cols = len(piece_matrix[0])

    if any(not isinstance(row, list) or len(row) != matrix_cols for row in piece_matrix):
        return board, piece_info

    if any(not isinstance(value, int) or value < 0 for row in piece_matrix for value in row):
        return board, piece_info

    if not isinstance(start_row, int) or not isinstance(start_col, int):
        return board, piece_info

    if not any(value != 0 for row in piece_matrix for value in row):
        return board, piece_info

    new_board = [row[:] for row in board]

    # 第一步：確認並暫時移除原本的方塊
    for row in range(matrix_rows):
        for col in range(matrix_cols):
            piece_code = piece_matrix[row][col]
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            if not (0 <= board_row < board_rows and 0 <= board_col < board_cols):
                return board, piece_info

            if new_board[board_row][board_col] != piece_code:
                return board, piece_info

            new_board[board_row][board_col] = 0

    # 第二步：依照方向計算移動距離
    if direction == "R":
        move_row, move_col = 0, 1
    elif direction == "L":
        move_row, move_col = 0, -1
    else:
        move_row, move_col = 1, 0

    new_start_row = start_row + move_row
    new_start_col = start_col + move_col

    # 第三步：檢查移動後的位置是否合法
    for row in range(matrix_rows):
        for col in range(matrix_cols):
            piece_code = piece_matrix[row][col]
            if piece_code == 0:
                continue

            board_row = new_start_row + row
            board_col = new_start_col + col

            if not (0 <= board_row < board_rows and 0 <= board_col < board_cols):
                return board, piece_info

            if new_board[board_row][board_col] != 0:
                return board, piece_info

    # 第四步：將方塊寫入移動後的位置
    for row in range(matrix_rows):
        for col in range(matrix_cols):
            piece_code = piece_matrix[row][col]
            if piece_code != 0:
                board_row = new_start_row + row
                board_col = new_start_col + col
                new_board[board_row][board_col] = piece_code

    # 第五步：更新方塊資訊
    updated_piece_info = piece_info.copy()
    updated_piece_info["position"] = [new_start_row, new_start_col]

    return new_board, updated_piece_info


# ==========================================
# 1.6 方塊存取模組 (Hold 暫存區)
# ==========================================
held_block = None


def hold_block(current_block, is_hold):
    """將目前方塊存入暫存區，或與暫存區方塊交換。"""
    global held_block

    if not is_hold:
        return current_block

    if held_block is None:
        held_block = current_block
        return []
    else:
        temp = held_block
        held_block = current_block
        return temp
