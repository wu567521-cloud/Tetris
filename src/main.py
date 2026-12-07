import pygame
from game_engine import create_cross_board, process_environment, fall_one_row

ROWS = 30
FALL_INTERVAL_MS = 1000
ROTATE_INTERVAL_MS = 20000
FPS = 60

def main():
    pygame.init()
    clock = pygame.time.Clock()
    board = create_cross_board()
    block_row = 0

    last_fall_time = pygame.time.get_ticks()
    last_rotate_time = pygame.time.get_ticks()

    running = True
    try:
        while running:
            clock.tick(FPS)
            current_time = pygame.time.get_ticks()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            should_rotate = False
            if current_time - last_rotate_time >= ROTATE_INTERVAL_MS:
                should_rotate = True
                last_rotate_time = current_time

            board = process_environment(board, should_rotate)

            if current_time - last_fall_time >= FALL_INTERVAL_MS:
                if block_row < ROWS - 1:
                    block_row = fall_one_row(block_row)
                last_fall_time = current_time

    finally:
        pygame.quit()

if __name__ == "__main__":
    main()
