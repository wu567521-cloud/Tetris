from functools import lru_cache
from pathlib import Path

import pygame
from block_handler import (
    ID_TO_COLOR,
    decode_piece_code,
    get_piece_color,
)
from game_engine import WELL_HEIGHT, WELL_LEFT, WELL_RIGHT


CELL_SIZE = 30
BLOCK_IMAGE_FILES = {
    1: "一般方塊.png",
    2: "固定方塊.png",
    3: "流沙方塊.png",
}
BLOCK_IMAGE_DIR = Path(__file__).resolve().parent.parent / "assets" / "圖檔"
BACKGROUND = (14, 18, 27)  # 深色背景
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


@lru_cache(maxsize=3)
def _load_block_image(special_attr):
    image_path = BLOCK_IMAGE_DIR / BLOCK_IMAGE_FILES[special_attr]
    return pygame.image.load(str(image_path))


@lru_cache(maxsize=64)
def _get_block_image(special_attr, cell_size):
    return pygame.transform.smoothscale(
        _load_block_image(special_attr),
        (cell_size, cell_size),
    )


def _draw_asset_block(screen, rect, special_attr, color):
    if special_attr == 1:
        inset = round(rect.width * 0.21)
        color_window = rect.inflate(-inset * 2, -inset * 2)
        if color_window.width > 0 and color_window.height > 0:
            # 只填一般方塊圖片中央的透明窗；整格填色會染到半透明外框。
            pygame.draw.rect(screen, color, color_window)
    screen.blit(
        _get_block_image(special_attr, rect.width),
        rect,
    )


def _draw_colored_block(screen, column, row, color, cell_size):
    rectangle = pygame.Rect(column * cell_size, row * cell_size, cell_size, cell_size)
    _draw_asset_block(screen, rectangle, 1, color)


def draw_block(screen, column, row, kind, cell_size=CELL_SIZE):
    """依方塊種類繪製單一格。"""
    if cell_size <= 0:
        raise ValueError("cell_size 必須大於 0")
    _draw_colored_block(screen, column, row, get_piece_color(kind), cell_size)


def draw_piece(screen, shape, piece_x, piece_y, kind, cell_size=CELL_SIZE):
    """依 0/1 形狀矩陣繪製方塊。"""
    if cell_size <= 0:
        raise ValueError("cell_size 必須大於 0")
    color = get_piece_color(kind)
    for shape_row, row in enumerate(shape):
        for shape_column, cell in enumerate(row):
            if cell:
                _draw_colored_block(
                    screen,
                    piece_x + shape_column,
                    piece_y + shape_row,
                    color,
                    cell_size,
                )


def show_start_screen():
    pygame.init()  # 初始化 pygame
    pygame.display.set_caption("俄羅斯方塊變異版")  # 設定視窗標題
    screen = pygame.display.get_surface()
    if screen is None:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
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
                    running = False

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

    return started


def main():
    from main import main as run_game

    run_game()


if __name__ == "__main__":
    main()  # 直接執行此檔案時啟動遊戲

def _draw_encoded_cell(screen, rect, cell):
    _, piece_type, special_attr = decode_piece_code(cell)
    color = ID_TO_COLOR.get(piece_type, (200, 200, 200))
    _draw_asset_block(screen, rect, special_attr, color)


def _draw_piece_preview(screen, piece, x, y, cell_size):
    if not piece:
        return
    matrix = piece.get("matrix", [])
    for row, values in enumerate(matrix):
        for col, cell in enumerate(values):
            if cell:
                rect = pygame.Rect(
                    x + col * cell_size,
                    y + row * cell_size,
                    cell_size,
                    cell_size,
                )
                _draw_encoded_cell(screen, rect, cell)


GAME_OVER_ACTIONS = (
    ("restart", "再玩一次"),
    ("title", "回主畫面"),
    ("quit", "離開"),
)


def get_game_over_button_rects(screen_size):
    width, height = screen_size
    card_width = min(560, width - 32)
    card_height = min(540, height - 32)
    margin = 24
    gap = 12
    button_width = min(
        150,
        max(1, (card_width - 2 * margin - 2 * gap) // len(GAME_OVER_ACTIONS)),
    )
    total_width = button_width * len(GAME_OVER_ACTIONS) + gap * (
        len(GAME_OVER_ACTIONS) - 1
    )
    first_x = (width - total_width) // 2
    button_y = (height - card_height) // 2 + card_height - 90
    return {
        action: pygame.Rect(
            first_x + index * (button_width + gap),
            button_y,
            button_width,
            52,
        )
        for index, (action, _) in enumerate(GAME_OVER_ACTIONS)
    }


def get_game_over_action(position, screen_size):
    for action, rect in get_game_over_button_rects(screen_size).items():
        if rect.collidepoint(position):
            return action
    return None


def draw_cross_board(
    screen,
    board,
    active_piece=None,
    ghost_piece=None,
    score_status=None,
    held_piece=None,
    next_piece=None,
    paused=False,
    game_over=False,
    game_over_reason="",
):
    """繪製棋盤與目前遊戲狀態；格子依視窗尺寸自動縮放。"""
    screen.fill((14, 18, 27))  # 填入深色背景

    if not board or not board[0]:
        return
    width, height = screen.get_size()
    board_rows = len(board)
    board_cols = len(board[0])
    sidebar_width = max(150, min(250, width // 4))
    board_area_width = max(1, width - sidebar_width - 30)
    cell_size = max(
        1,
        min(
            board_area_width // board_cols,
            max(1, (height - 32) // board_rows),
        ),
    )
    board_width = board_cols * cell_size
    board_height = board_rows * cell_size
    offset_x = max(8, (board_area_width - board_width) // 2 + 8)
    offset_y = max(8, (height - board_height) // 2)
    active_cells = set()
    if active_piece:
        start_row, start_col = active_piece["position"]
        active_cells = {
            (start_row + row, start_col + col)
            for row, values in enumerate(active_piece["matrix"])
            for col, cell in enumerate(values)
            if cell
        }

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
                if 0 <= r < WELL_HEIGHT and WELL_LEFT <= c < WELL_RIGHT:
                    fill = (28, 36, 50)
                    border = (40, 50, 68)
                else:
                    fill = (17, 24, 35)
                    border = (27, 35, 48)
                pygame.draw.rect(screen, fill, rect)
                pygame.draw.rect(screen, border, rect, 1)
            else:
                _draw_encoded_cell(screen, rect, cell)

    if ghost_piece:
        start_row, start_col = ghost_piece["position"]
        for row, values in enumerate(ghost_piece["matrix"]):
            for col, cell in enumerate(values):
                board_row, board_col = start_row + row, start_col + col
                if not cell or (board_row, board_col) in active_cells:
                    continue
                rect = pygame.Rect(
                    offset_x + board_col * cell_size,
                    offset_y + board_row * cell_size,
                    cell_size,
                    cell_size,
                )
                pygame.draw.rect(screen, (188, 201, 218), rect, max(1, cell_size // 10))

    panel_x = offset_x + board_width + 16
    panel_width = max(1, width - panel_x - 8)
    panel = pygame.Rect(panel_x, 16, panel_width, max(1, height - 32))
    pygame.draw.rect(screen, PANEL, panel, border_radius=8)
    pygame.draw.rect(screen, PANEL_BORDER, panel, width=1, border_radius=8)
    title_font = pygame.font.SysFont("Microsoft JhengHei", max(16, min(24, cell_size)))
    body_font = pygame.font.SysFont("Microsoft JhengHei", max(12, min(17, cell_size - 3)))
    small_font = pygame.font.SysFont("Microsoft JhengHei", max(11, min(14, cell_size - 5)))

    def draw_label(text, y, font=body_font, color=TEXT):
        rendered = font.render(text, True, color)
        screen.blit(rendered, (panel_x + 10, y))

    draw_label("十字方塊", 28, title_font)
    status = score_status or {"score": 0, "lines": 0, "level": 1}
    draw_label(f"分數  {status['score']}", 68)
    draw_label(f"消行  {status['lines']}", 94)
    draw_label(f"等級  {status['level']}", 120)
    draw_label("暫存 (C)", 160, small_font, MUTED_TEXT)
    mini_cell = max(8, min(16, (panel_width - 24) // 5))
    _draw_piece_preview(screen, held_piece, panel_x + 10, 184, mini_cell)
    draw_label("下一顆", 256, small_font, MUTED_TEXT)
    _draw_piece_preview(screen, next_piece, panel_x + 10, 280, mini_cell)
    controls_y = 360
    draw_label("操作", controls_y, small_font, MUTED_TEXT)
    controls = (
        "← → 移動",
        "↓ 軟降",
        "Space 硬降",
        "↑ / X / Z 旋轉",
        "C 暫存",
        "P 暫停",
        "Esc / Q 離開",
    )
    for index, control in enumerate(controls):
        draw_label(control, controls_y + 24 + index * 22, small_font)

    if game_over:
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((5, 8, 14, 205))
        screen.blit(overlay, (0, 0))

        card_width = min(560, width - 32)
        card_height = min(540, height - 32)
        card = pygame.Rect(
            (width - card_width) // 2,
            (height - card_height) // 2,
            card_width,
            card_height,
        )
        pygame.draw.rect(screen, PANEL, card, border_radius=18)
        pygame.draw.rect(screen, PANEL_BORDER, card, width=2, border_radius=18)
        accent = pygame.Rect(card.x + 32, card.y + 25, card.width - 64, 5)
        pygame.draw.rect(screen, (229, 100, 86), accent, border_radius=3)

        title_font = pygame.font.SysFont("Microsoft JhengHei", 38, bold=True)
        label_font = pygame.font.SysFont("Microsoft JhengHei", 18)
        score_font = pygame.font.SysFont("Microsoft JhengHei", 52, bold=True)
        stat_font = pygame.font.SysFont("Microsoft JhengHei", 28, bold=True)
        button_font = pygame.font.SysFont("Microsoft JhengHei", 19, bold=True)
        card_center_x = card.centerx
        draw_centered_text(
            screen,
            "遊戲結束",
            title_font,
            TEXT,
            (card_center_x, card.y + 78),
        )
        status = score_status or {"score": 0, "lines": 0, "level": 1}
        draw_centered_text(
            screen,
            "本局分數",
            label_font,
            MUTED_TEXT,
            (card_center_x, card.y + 140),
        )
        draw_centered_text(
            screen,
            f"{status['score']:,}",
            score_font,
            TEXT,
            (card_center_x, card.y + 195),
        )
        stat_y = card.y + 285
        for x, label, value in (
            (card_center_x - 120, "消行", status["lines"]),
            (card_center_x + 120, "等級", status["level"]),
        ):
            draw_centered_text(
                screen,
                label,
                label_font,
                MUTED_TEXT,
                (x, stat_y),
            )
            draw_centered_text(
                screen,
                str(value),
                stat_font,
                TEXT,
                (x, stat_y + 38),
            )

        if game_over_reason:
            reason_font = pygame.font.SysFont("Microsoft JhengHei", 16)
            draw_centered_text(
                screen,
                game_over_reason,
                reason_font,
                MUTED_TEXT,
                (card_center_x, card.y + 375),
            )

        button_rects = get_game_over_button_rects(screen.get_size())
        mouse_pos = pygame.mouse.get_pos()
        for action, label in GAME_OVER_ACTIONS:
            rect = button_rects[action]
            hovered = rect.collidepoint(mouse_pos)
            if action == "quit":
                color = (176, 67, 75) if hovered else (137, 54, 63)
            else:
                color = BUTTON_HOVER if hovered else BUTTON
            pygame.draw.rect(screen, color, rect, border_radius=8)
            draw_centered_text(
                screen,
                label,
                button_font,
                TEXT,
                rect.center,
            )
        draw_centered_text(
            screen,
            "Enter 重玩    T 回主畫面    Esc 離開",
            pygame.font.SysFont("Microsoft JhengHei", 13),
            MUTED_TEXT,
            (card_center_x, card.bottom - 17),
        )
    elif paused:
        overlay = pygame.Surface((board_width, board_height), pygame.SRCALPHA)
        overlay.fill((6, 10, 16, 200))
        screen.blit(overlay, (offset_x, offset_y))
        message_font = pygame.font.SysFont(
            "Microsoft JhengHei", max(24, min(42, cell_size * 2)), bold=True
        )
        subtitle_font = pygame.font.SysFont(
            "Microsoft JhengHei", max(14, min(20, cell_size))
        )
        center = (offset_x + board_width // 2, offset_y + board_height // 2)
        draw_centered_text(screen, "遊戲暫停", message_font, TEXT, center)
        draw_centered_text(
            screen,
            "按 P 繼續",
            subtitle_font,
            MUTED_TEXT,
            (center[0], center[1] + cell_size * 2),
        )

