# ==========================================
# 全域常數設定（統一為 30x30 十字地圖）
# ==========================================
COLUMNS = 30
ROWS = 30
FPS = 60
WELL_LEFT = 10
WELL_RIGHT = 20
WELL_HEIGHT = 20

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
    if cleared_lines < 0:
        raise ValueError("消行數不能為負數")
    if level < 1:
        raise ValueError("等級最小為 1")
    base_score = POINTS.get(cleared_lines)
    if base_score is None:
        base_score = POINTS[4] + (cleared_lines - 4) * POINTS[1]
    return base_score * level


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
        if cleared_lines < 0:
            raise ValueError("消行數不能為負數")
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
# 1.1 環境處理模組
# ==========================================
def create_cross_board():
    """建立完整十字地圖；-1 為十字外牆壁，0 為空格。"""
    board = [[-1 for _ in range(COLUMNS)] for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLUMNS):
            if (10 <= r < 20) or (10 <= c < 20):
                board[r][c] = 0
    return board


def rotate_board_clockwise(board, direction="R"):
    """將棋盤旋轉 90 度；R 為順時針，L 為逆時針。"""
    if direction not in ("L", "R"):
        raise ValueError("direction 必須是 'L' 或 'R'")
    if not board or any(len(row) != len(board[0]) for row in board):
        raise ValueError("棋盤必須是非空的矩形")
    if direction == "R":
        return [list(row) for row in zip(*board[::-1])]
    return [list(row) for row in zip(*board)][::-1]


def is_playable_cell(row, col):
    """判斷座標是否位於上方臂與中央區組成的落塊井內。"""
    return 0 <= row < WELL_HEIGHT and WELL_LEFT <= col < WELL_RIGHT


def rotate_world(board, active_piece, direction="R"):
    """旋轉已落下的棋盤內容；活動方塊留在原位，必要時向上推開。"""
    if direction not in ("L", "R"):
        raise ValueError("direction 必須是 'L' 或 'R'")
    if not board or not board[0] or any(len(row) != len(board[0]) for row in board):
        return board, active_piece, False

    board_without_active = [row[:] for row in board]
    if active_piece is not None:
        start_row, start_col = active_piece["position"]
        for row, shape_row in enumerate(active_piece["matrix"]):
            for col, cell in enumerate(shape_row):
                if cell != 0:
                    board_row = start_row + row
                    board_col = start_col + col
                    if (
                        not 0 <= board_row < len(board)
                        or not 0 <= board_col < len(board[0])
                        or board_without_active[board_row][board_col] != cell
                    ):
                        return board, active_piece, False
                    board_without_active[board_row][board_col] = 0

    rotated_board = rotate_board_clockwise(board_without_active, direction)
    if active_piece is None:
        return rotated_board, None, True

    start_row, start_col = active_piece["position"]
    matrix = active_piece["matrix"]
    matrix_height = len(matrix)
    matrix_width = len(matrix[0]) if matrix else 0
    if not matrix_height or not matrix_width:
        return board, active_piece, False

    max_horizontal_kick = WELL_RIGHT - WELL_LEFT - matrix_width
    candidates = [(start_row, start_col)]
    for distance in range(1, max(WELL_HEIGHT, max_horizontal_kick + 1)):
        candidates.extend(
            (start_row - distance, start_col + horizontal)
            for horizontal in (0, -distance, distance)
            if abs(horizontal) <= max_horizontal_kick
        )
    center_col = WELL_LEFT + (WELL_RIGHT - WELL_LEFT - matrix_width) // 2
    candidates.extend(
        (row, col)
        for row in range(WELL_HEIGHT)
        for col in sorted(
            range(WELL_LEFT, WELL_RIGHT - matrix_width + 1),
            key=lambda value: abs(value - center_col),
        )
    )

    for candidate_row, candidate_col in candidates:
        if all(
            cell == 0
            or (
                is_playable_cell(candidate_row + row, candidate_col + col)
                and rotated_board[candidate_row + row][candidate_col + col] == 0
            )
            for row, shape_row in enumerate(matrix)
            for col, cell in enumerate(shape_row)
        ):
            updated_piece = active_piece.copy()
            updated_piece["position"] = [candidate_row, candidate_col]
            for row, shape_row in enumerate(matrix):
                for col, cell in enumerate(shape_row):
                    if cell != 0:
                        rotated_board[candidate_row + row][candidate_col + col] = cell
            return rotated_board, updated_piece, True

    return board, active_piece, False



def process_environment(board, active_piece=None, apply_gravity=True):
    """處理落塊井內流沙 (3) 的重力效果。"""

    active_cells = set()
    if active_piece is not None:
        start_row, start_col = active_piece["position"]
        for row, shape_row in enumerate(active_piece["matrix"]):
            for col, cell in enumerate(shape_row):
                if cell != 0:
                    active_cells.add((start_row + row, start_col + col))

    # 由下往上掃描，讓流沙往下掉；正常方塊 (1) 與鉚釘 (2) 固定不動
    for r in range(WELL_HEIGHT - 2, -1, -1):
        for c in range(WELL_LEFT, WELL_RIGHT):
            if (r, c) in active_cells:
                continue
            cell = board[r][c]
            if cell <= 0:
                continue

            special_type = cell % 10
            if (
                apply_gravity
                and special_type == 3
                and board[r + 1][c] == 0
            ):
                board[r + 1][c] = cell
                board[r][c] = 0

    return board


def clear_full_rows(board):
    """清除落塊井內填滿的水平列，並整理該井上方的方塊。"""
    if not board or not board[0]:
        return board, 0

    board_cols = len(board[0])
    if any(len(row) != board_cols for row in board):
        raise ValueError("棋盤每一列必須有相同欄數")

    cleared_board = [row[:] for row in board]
    cleared_lines = 0
    while cleared_lines < WELL_HEIGHT:
        full_row = next(
            (
                row
                for row in range(WELL_HEIGHT - 1, -1, -1)
                if all(
                    cleared_board[row][col] > 0
                    for col in range(WELL_LEFT, WELL_RIGHT)
                )
            ),
            None,
        )
        if full_row is None:
            break

        for col in range(WELL_LEFT, WELL_RIGHT):
            cleared_board[full_row][col] = 0

        for col in range(WELL_LEFT, WELL_RIGHT):
            for row in range(full_row - 1, -1, -1):
                cell = cleared_board[row][col]
                if cell > 0 and cell % 10 != 2 and cleared_board[row + 1][col] == 0:
                    cleared_board[row + 1][col] = cell
                    cleared_board[row][col] = 0

        cleared_lines += 1

    return cleared_board, cleared_lines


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
    if direction not in ("L", "R"):
        raise ValueError("direction 必須是 'L' 或 'R'")
    if not isinstance(piece_info, dict) or "matrix" not in piece_info or "position" not in piece_info:
        raise TypeError("piece_info 必須包含 matrix 與 position")

    piece_matrix = piece_info["matrix"]
    position = piece_info["position"]
    if (
        not isinstance(position, (list, tuple))
        or len(position) != 2
        or any(
            not isinstance(value, int) or isinstance(value, bool)
            for value in position
        )
    ):
        raise ValueError("方塊 position 必須包含兩個整數")
    start_row, start_col = position

    if not isinstance(piece_matrix, list) or any(
        not isinstance(row, list) for row in piece_matrix
    ):
        raise TypeError("方塊 matrix 必須是二維 list")
    size = len(piece_matrix)
    if size == 0 or any(len(row) != size for row in piece_matrix):
        raise ValueError("方塊矩陣必須是非空正方形")
    if any(
        not isinstance(cell, int)
        or isinstance(cell, bool)
        or cell < 0
        for row in piece_matrix
        for cell in row
    ):
        raise ValueError("方塊矩陣的格子必須是非負整數")

    if not isinstance(board, list) or not board or not isinstance(board[0], list) or not board[0]:
        raise ValueError("棋盤不可為空")

    board_cols = len(board[0])
    if any(
        not isinstance(row, list) or len(row) != board_cols
        for row in board
    ):
        raise ValueError("棋盤每一列必須有相同欄數")

    new_board = [row[:] for row in board]

    # 第一步：暫時移除原本的方塊
    for row in range(size):
        for col in range(size):
            piece_code = piece_matrix[row][col]
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            if (
                not (0 <= board_row < len(board) and 0 <= board_col < board_cols)
                or not is_playable_cell(board_row, board_col)
            ):
                raise ValueError("活動方塊位置超出可玩區")

            if new_board[board_row][board_col] != piece_code:
                raise ValueError("棋盤內容與活動方塊資料不一致")

            new_board[board_row][board_col] = 0

    # 第二步：建立旋轉後的方塊矩陣
    rotated_matrix = [[0 for _ in range(size)] for _ in range(size)]
    for row in range(size):
        for col in range(size):
            if direction == "R":
                rotated_matrix[col][size - 1 - row] = piece_matrix[row][col]
            else:
                rotated_matrix[size - 1 - col][row] = piece_matrix[row][col]

    # 依序嘗試原位與有限的牆踢位置。
    max_kick = min(3, WELL_RIGHT - WELL_LEFT)
    kicks = [(0, 0)]
    for distance in range(1, max_kick + 1):
        kicks.extend(((0, -distance), (0, distance), (-distance, 0)))

    for row_kick, col_kick in kicks:
        candidate_row = start_row + row_kick
        candidate_col = start_col + col_kick
        fits = True
        for row in range(size):
            for col in range(size):
                piece_code = rotated_matrix[row][col]
                if piece_code == 0:
                    continue
                board_row = candidate_row + row
                board_col = candidate_col + col
                if (
                    not (0 <= board_row < len(board) and 0 <= board_col < board_cols)
                    or not is_playable_cell(board_row, board_col)
                    or new_board[board_row][board_col] != 0
                ):
                    fits = False
                    break
            if not fits:
                break

        if fits:
            for row in range(size):
                for col in range(size):
                    piece_code = rotated_matrix[row][col]
                    if piece_code != 0:
                        new_board[candidate_row + row][candidate_col + col] = piece_code
            piece_info["matrix"] = rotated_matrix
            piece_info["position"] = [candidate_row, candidate_col]
            return new_board

    return board


# ==========================================
# 1.5 方塊移動模組
# ==========================================
def move_piece(board, direction, piece_info):
    """控制方塊往左 (L)、右 (R) 或下 (D) 移動一格。"""
    if direction not in ("R", "L", "D"):
        raise ValueError("direction 必須是 'R'、'L' 或 'D'")

    if not isinstance(board, list) or not board:
        raise TypeError("board 必須是非空的二維 list")

    if not isinstance(board[0], list) or not board[0]:
        raise TypeError("board 必須是非空的二維 list")

    board_rows = len(board)
    board_cols = len(board[0])

    if any(not isinstance(row, list) or len(row) != board_cols for row in board):
        raise ValueError("棋盤每一列必須有相同欄數")
    if any(
        not isinstance(value, int) or isinstance(value, bool)
        for row in board
        for value in row
    ):
        raise ValueError("棋盤格子必須是整數")

    if not isinstance(piece_info, dict):
        raise TypeError("piece_info 必須是 dict")

    if "matrix" not in piece_info or "position" not in piece_info:
        raise ValueError("piece_info 必須包含 matrix 與 position")

    piece_matrix = piece_info["matrix"]
    start_row, start_col = (
        piece_info["position"][0],
        piece_info["position"][1]
    ) if isinstance(piece_info["position"], (list, tuple)) and len(piece_info["position"]) == 2 else (None, None)

    if not isinstance(piece_matrix, list) or not piece_matrix:
        raise TypeError("方塊 matrix 必須是非空的二維 list")

    if not isinstance(piece_matrix[0], list) or not piece_matrix[0]:
        raise TypeError("方塊 matrix 必須是非空的二維 list")

    matrix_rows = len(piece_matrix)
    matrix_cols = len(piece_matrix[0])

    if any(not isinstance(row, list) or len(row) != matrix_cols for row in piece_matrix):
        raise ValueError("方塊矩陣每一列必須有相同欄數")

    if any(
        not isinstance(value, int) or isinstance(value, bool) or value < 0
        for row in piece_matrix
        for value in row
    ):
        raise ValueError("方塊矩陣的格子必須是非負整數")

    if (
        not isinstance(start_row, int)
        or isinstance(start_row, bool)
        or not isinstance(start_col, int)
        or isinstance(start_col, bool)
    ):
        raise ValueError("方塊 position 必須包含兩個整數")

    if not any(value != 0 for row in piece_matrix for value in row):
        raise ValueError("方塊矩陣至少要有一個實體格")

    new_board = [row[:] for row in board]

    # 第一步：確認並暫時移除原本的方塊
    for row in range(matrix_rows):
        for col in range(matrix_cols):
            piece_code = piece_matrix[row][col]
            if piece_code == 0:
                continue

            board_row = start_row + row
            board_col = start_col + col

            if (
                not (0 <= board_row < board_rows and 0 <= board_col < board_cols)
                or not is_playable_cell(board_row, board_col)
            ):
                raise ValueError("活動方塊位置超出可玩區")

            if new_board[board_row][board_col] != piece_code:
                raise ValueError("棋盤內容與活動方塊資料不一致")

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

            if (
                not (0 <= board_row < board_rows and 0 <= board_col < board_cols)
                or not is_playable_cell(board_row, board_col)
            ):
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
