import pygame
#需引用方塊類型的檔案來引入方塊到負責下落的函式裡
COLUMNS = 10
ROWS = 20

FPS = 60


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

if __name__ == "__main__":
    main()
