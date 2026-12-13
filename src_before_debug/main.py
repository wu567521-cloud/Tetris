import pygame
from game_engine import (
    create_cross_board,
    process_environment,
    rotate_piece,
    move_piece,
    hold_block,
    FPS
)
from block_handler import generate_piece, special_block
from ui import draw_cross_board, draw_score
from point計分模組 import ScoreTracker
from game_engine import clear_full_rows

# 遊戲時間參數 (毫秒)
FALL_INTERVAL_MS = 1000      # 方塊每秒自動下落 1 格
ROTATE_INTERVAL_MS = 20000   # 每 20 秒整個十字地圖順時針轉 90 度

# 7 種方塊的基礎形狀矩陣 (1 代表有方塊，0 代表空白)
SHAPES_MATRIX = {
    1: [[0,0,0,0], [1,1,1,1], [0,0,0,0], [0,0,0,0]], # I
    2: [[1,1], [1,1]],                               # O
    3: [[0,1,0], [1,1,1], [0,0,0]],                  # T
    4: [[0,1,1], [1,1,0], [0,0,0]],                  # S
    5: [[1,1,0], [0,1,1], [0,0,0]],                  # Z
    6: [[1,0,0], [1,1,1], [0,0,0]],                  # J
    7: [[0,0,1], [1,1,1], [0,0,0]]                   # L
}

def spawn_new_piece(board, queue, times):
    """橋接函式：呼叫 block_handler 生成編碼，並轉換成 game_engine 需要的格式。"""
    base_code, queue, next_times = generate_piece(queue, times)
    attr = special_block()
    full_code = base_code + attr  # 組合出完整的 7 位數編碼 (含特殊屬性)
    
    piece_type = (full_code // 10) % 10
    raw_matrix = SHAPES_MATRIX[piece_type]
    
    # 將矩陣中的 1 替換成完整的 7 位數編碼
    piece_matrix = [
        [full_code if cell == 1 else 0 for cell in row]
        for row in raw_matrix
    ]
    
    # 設定出生點在正上方通道頂端中央 (Row 0, Col 13)
    start_row, start_col = 0, 13
    piece_info = {
        "code": full_code,
        "matrix": piece_matrix,
        "position": [start_row, start_col]
    }
    
    # 將新方塊寫入地圖
    for r in range(len(piece_matrix)):
        for c in range(len(piece_matrix[r])):
            if piece_matrix[r][c] != 0:
                if board[start_row + r][start_col + c] != 0:
                    return None, queue, next_times, False # 出生點被擋住，遊戲結束
                board[start_row + r][start_col + c] = piece_matrix[r][c]
                
    return piece_info, queue, next_times, True

def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 800))
    pygame.display.set_caption("30x30 十字旋轉俄羅斯方塊")
    clock = pygame.time.Clock()

    # 1. 初始化遊戲狀態與各模組資料
    board = create_cross_board()
    piece_queue = []
    times_counter = 1
    can_hold = True
    tracker = ScoreTracker()

    # 生成第一顆方塊
    active_piece, piece_queue, times_counter, running = spawn_new_piece(
        board, piece_queue, times_counter
    )

    # 2. 初始化計時器
    last_fall_time = pygame.time.get_ticks()
    last_rotate_time = pygame.time.get_ticks()

    # 3. 遊戲主迴圈
    while running:
        clock.tick(FPS)
        current_time = pygame.time.get_ticks()

        # --- A. 處理玩家鍵盤輸入 ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    board, active_piece = move_piece(board, "L", active_piece)
                elif event.key == pygame.K_RIGHT:
                    board, active_piece = move_piece(board, "R", active_piece)
                elif event.key == pygame.K_DOWN:
                    board, active_piece = move_piece(board, "D", active_piece)
                elif event.key == pygame.K_UP or event.key == pygame.K_x:
                    board = rotate_piece(board, active_piece, "R")
                elif event.key == pygame.K_z:
                    board = rotate_piece(board, active_piece, "L")
                elif event.key == pygame.K_c and can_hold:
                    # 呼叫 1.6 方塊存取 (需先從地圖清除目前方塊再交換)
                    can_hold = False

        # --- B. 檢查 20 秒地圖旋轉與環境物理 ---
        should_rotate = False
        if current_time - last_rotate_time >= ROTATE_INTERVAL_MS:
            should_rotate = True
            last_rotate_time = current_time
            
        board = process_environment(board, should_rotate)

        # --- C. 檢查 1 秒自動下落與落地鎖定 ---
        if current_time - last_fall_time >= FALL_INTERVAL_MS:
            old_pos = list(active_piece["position"])
            board, active_piece = move_piece(board, "D", active_piece)
            
            # 如果位置沒變，代表已經碰到底部或別的方塊，觸發鎖定並生成新方塊
            if active_piece["position"] == old_pos:
                can_hold = True
                board, cleared = clear_full_rows(board)
                if cleared:
                    tracker.clear_lines(cleared)
                active_piece, piece_queue, times_counter, running = spawn_new_piece(
                    board, piece_queue, times_counter
                )
            last_fall_time = current_time

        # --- D. 呼叫 UI 模組繪製最新畫面 ---
        draw_cross_board(screen, board)
        draw_score(screen, tracker.score)
        pygame.display.flip()
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or event.type == pygame.KEYDOWN:
                waiting = False
    pygame.quit()

if __name__ == "__main__":
    main()
