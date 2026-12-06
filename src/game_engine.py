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

