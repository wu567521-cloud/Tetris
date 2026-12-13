import sys

import pygame
from point計分模組 import ScoreTracker, calculate_drop_score, calculate_line_score


BACKGROUND = (14, 18, 27)  # 全螢幕深色背景
PANEL = (24, 32, 46)  # 標題與按鈕的面板底色
PANEL_BORDER = (51, 70, 94)  # 面板外框顏色
TEXT = (238, 242, 247)  # 主要文字顏色
MUTED_TEXT = (154, 171, 191)  # 次要提示文字顏色
BUTTON = (45, 118, 180)  # 一般按鈕顏色
BUTTON_HOVER = (62, 143, 210)  # 滑鼠移到按鈕上時的顏色
BUTTON_PRESSED = (35, 94, 148)  # 滑鼠點擊按鈕時的顏色


def draw_centered_text(surface, text, font, color, center):
    label = font.render(text, True, color)  # 產生 pygame 文字圖像
    surface.blit(label, label.get_rect(center=center))  # 將文字置中繪製


def main():
    pygame.init()  # 初始化 pygame
    pygame.display.set_caption("俄羅斯方塊變異版")  # 設定視窗標題
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)  # 建立全螢幕畫面
    width, height = screen.get_size()  # 讀取使用者螢幕尺寸
    clock = pygame.time.Clock()  # 控制畫面更新頻率

    title_font = pygame.font.SysFont("Microsoft JhengHei", 64, bold=True)  # 主標題字型
    button_font = pygame.font.SysFont("Microsoft JhengHei", 32, bold=True)  # 按鈕字型
    hint_font = pygame.font.SysFont("Microsoft JhengHei", 20)  # 提示文字字型

    button_rect = pygame.Rect(0, 0, 260, 74)  # 建立「開始遊戲」按鈕範圍
    button_rect.center = (width // 2, height // 2 + 76)  # 將按鈕置中偏下
    running = True  # 控制程式是否持續執行
    started = False  # 記錄玩家是否點擊開始遊戲

    while running:
        mouse_pos = pygame.mouse.get_pos()  # 取得滑鼠目前位置
        button_hovered = button_rect.collidepoint(mouse_pos)  # 判斷滑鼠是否停在按鈕上
        button_down = False  # 記錄本幀是否正在按下按鈕

        for event in pygame.event.get():  # 讀取鍵盤、滑鼠與視窗事件
            if event.type == pygame.QUIT:
                running = False  # 按右上角關閉遊戲
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False  # 按 Esc 離開遊戲
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if button_hovered:
                    button_down = True  # 滑鼠左鍵按下按鈕
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if button_hovered:
                    started = True  # 滑鼠左鍵放開後開始遊戲

        screen.fill(BACKGROUND)  # 清除上一幀並填入深色背景

        panel_rect = pygame.Rect(0, 0, min(680, width - 64), 330)  # 建立中央選單面板
        panel_rect.center = (width // 2, height // 2)  # 將面板置於畫面中央
        pygame.draw.rect(screen, PANEL, panel_rect, border_radius=12)  # 繪製面板底色
        pygame.draw.rect(screen, PANEL_BORDER, panel_rect, width=2, border_radius=12)  # 繪製面板外框

        draw_centered_text(
            screen,
            "俄羅斯方塊變異版",
            title_font,
            TEXT,
            (width // 2, height // 2 - 64),
        )

        if started:  # 玩家已按下開始遊戲按鈕
            draw_centered_text(
                screen,
                "遊戲即將開始",
                hint_font,
                MUTED_TEXT,
                (width // 2, height // 2 + 4),
            )
        else:  # 尚未開始遊戲時顯示準備提示
            draw_centered_text(
                screen,
                "準備好接受變異方塊的挑戰",
                hint_font,
                MUTED_TEXT,
                (width // 2, height // 2 + 4),
            )

        button_color = BUTTON_PRESSED if button_down else BUTTON_HOVER if button_hovered else BUTTON  # 依滑鼠狀態選擇按鈕顏色
        pygame.draw.rect(screen, button_color, button_rect, border_radius=8)  # 繪製滑鼠可操作的開始按鈕
        draw_centered_text(screen, "開始遊戲", button_font, TEXT, button_rect.center)  # 繪製按鈕文字

        draw_centered_text(
            screen,
            "按 Esc 離開遊戲",
            hint_font,
            MUTED_TEXT,
            (width // 2, height - 42),
        )

        pygame.display.flip()  # 顯示本幀畫面
        clock.tick(60)  # 將畫面更新限制在每秒 60 幀

    pygame.quit()  # 關閉 pygame
    sys.exit()  # 結束 Python 程式


if __name__ == "__main__":
    main()  # 直接執行此檔案時啟動遊戲

"""Standard tetromino shape data for pygame."""

# Each coordinate is (column, row) inside a 4x4 shape area.
TETROMINO_SHAPES = {
    "I": [(0, 1), (1, 1), (2, 1), (3, 1)],  # I: 長條方塊
    "O": [(1, 0), (2, 0), (1, 1), (2, 1)],  # O: 正方形方塊
    "T": [(1, 0), (0, 1), (1, 1), (2, 1)],  # T: T 形方塊
    "S": [(1, 0), (2, 0), (0, 1), (1, 1)],  # S: S 形方塊
    "Z": [(0, 0), (1, 0), (1, 1), (2, 1)],  # Z: Z 形方塊
    "J": [(0, 0), (0, 1), (1, 1), (2, 1)],  # J: J 形方塊
    "L": [(2, 0), (0, 1), (1, 1), (2, 1)],  # L: L 形方塊
}

TETROMINO_COLORS = {
    "I": (53, 207, 227),  # I: 青藍色
    "O": (241, 204, 74),  # O: 黃色
    "T": (166, 91, 208),  # T: 紫色
    "S": (71, 181, 103),  # S: 綠色
    "Z": (221, 80, 76),  # Z: 紅色
    "J": (74, 121, 210),  # J: 藍色
    "L": (229, 145, 65),  # L: 橘色
}

SPECIAL_TETROMINO_SHAPES = {
    name: cells for name, cells in TETROMINO_SHAPES.items()
}  # 特殊方塊沿用相同形狀；畫面上再加流沙特效
# 編碼數字對應到 PIECE_COLORS 的名稱
TYPE_ID_TO_KIND = {
    1: "I",
    2: "O",
    3: "T",
    4: "S",
    5: "Z",
    6: "J",
    7: "L",
}

# 編碼數字 (1~7) 直接對應 RGB 顏色
ID_TO_COLOR = {
    1: (53, 207, 227),   # I: 青藍色
    2: (241, 204, 74),   # O: 黃色
    3: (166, 91, 208),   # T: 紫色
    4: (71, 181, 103),   # S: 綠色
    5: (221, 80, 76),    # Z: 紅色
    6: (74, 121, 210),   # J: 藍色
    7: (229, 145, 65),   # L: 橘色
}

def draw_cross_board(screen, board):
    """繪製 30x30 十字地圖與特殊方塊屬性。"""
    screen.fill((14, 18, 27))  # 填入深色背景

    # 800x800 視窗放 30x30 格子，每格設定為 24 像素並置中
    cell_size = 24
    offset_x = (screen.get_width() - 30 * cell_size) // 2
    offset_y = (screen.get_height() - 30 * cell_size) // 2

    for r, row in enumerate(board):
        for c, cell in enumerate(row):
            rect = pygame.Rect(
                offset_x + c * cell_size,
                offset_y + r * cell_size,
                cell_size,
                cell_size,
            )

            if cell == -1:
                continue
            elif cell == 0:
                pygame.draw.rect(screen, (28, 36, 50), rect)
                pygame.draw.rect(screen, (40, 50, 68), rect, 1)
            else:
                # 解析 7 位數編碼：十位數為方塊種類 (1~7)，個位數為特殊屬性 (1~3)
                piece_type = (cell // 10) % 10
                special_attr = cell % 10

                color = ID_TO_COLOR.get(piece_type, (200, 200, 200))

                # 繪製方塊主體與外框
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, (20, 20, 30), rect, 2)

                # 繪製特殊方塊標記 (2: 鉚釘畫白點, 3: 流沙畫淺黃內框)
                if special_attr == 2:
                    pygame.draw.circle(screen, (255, 255, 255), rect.center, 4)
                elif special_attr == 3:
                    inner_rect = rect.inflate(-10, -10)
                    pygame.draw.rect(screen, (255, 240, 180), inner_rect, 2)


def draw_score(screen, score):
    """在畫面右上角顯示目前分數。"""
    font = pygame.font.SysFont("Microsoft JhengHei", 28)
    label = font.render(f"分數：{score}", True, TEXT)
    screen.blit(label, (20, 20))

