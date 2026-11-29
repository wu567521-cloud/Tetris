import pygame

ROWS = 20
FALL_INTERVAL_MS = 1000    
FPS = 60


def fall_one_row(row):
    # 讓方塊往下移一列。
    return row + 1


def main():
    pygame.init()
    clock = pygame.time.Clock()

    block_row = 0    #初始方塊行數
    last_fall_time = pygame.time.get_ticks()    #紀錄時間

    try:
        while block_row < ROWS - 1:    #當方塊行數還不到最底時
            clock.tick(FPS)
            current_time = pygame.time.get_ticks()    

            if current_time - last_fall_time >= FALL_INTERVAL_MS:    #每一秒下落一次20秒後結束下落，若20秒-紀錄下落時間>=1秒則繼續執行下落
                block_row = fall_one_row(block_row)
                last_fall_time = current_time

    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
