import io
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import pygame
from block_handler import (
    ID_TO_COLOR,
    decode_piece_code,
    get_piece_color,
)
from game_engine import WELL_HEIGHT, WELL_LEFT, WELL_RIGHT

def resource_path(*parts):
    base_dir = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)
    return Path(base_dir).joinpath(*parts)


CELL_SIZE = 30
BLOCK_IMAGE_FILES = {
    1: "一般方塊.png",
    2: "固定方塊.png",
    3: "流沙方塊.png",
}
BLOCK_IMAGE_DIR = resource_path("assets", "圖檔")
BACKGROUND_VIDEO = BLOCK_IMAGE_DIR / "背景.mp4"
PAPER_IMAGE = BLOCK_IMAGE_DIR / "白紙.jpeg"
WOODEN_BOARD_FILES = {
    "hold": "細木板.png",
    "panel": "大木板.png",
}
BACKGROUND = (16, 32, 22)
PANEL = (22, 45, 30)
PANEL_BORDER = (119, 151, 88)
TEXT = (240, 244, 222)
MUTED_TEXT = (194, 211, 172)
BUTTON = (69, 120, 54)
BUTTON_HOVER = (91, 150, 66)
BUTTON_PRESSED = (47, 91, 42)
WINDOWED_SIZE = (960, 640)
AUDIO_DIR = resource_path("assets", "音檔", "原始音檔")
OPENING_MUSIC = AUDIO_DIR / "-開場 -19.m4a"
GAMEPLAY_MUSIC = AUDIO_DIR / "-輕快 -18.m4a"
GAME_OVER_SOUND = AUDIO_DIR / "-失敗 -8.m4a"

_music_stream = None
_window_maximized = False


@lru_cache(maxsize=8)
def _decode_audio_to_wav(path):
    return subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-v",
            "error",
            "-i",
            path,
            "-vn",
            "-f",
            "wav",
            "-acodec",
            "pcm_s16le",
            "pipe:1",
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def play_music(path, loop=True):
    global _music_stream
    if pygame.mixer.get_init() is None:
        pygame.mixer.init()
    _music_stream = io.BytesIO(_decode_audio_to_wav(str(path)))
    pygame.mixer.music.load(_music_stream, namehint=".wav")
    pygame.mixer.music.play(loops=-1 if loop else 0)


def stop_music():
    global _music_stream
    if pygame.mixer.get_init() is not None:
        pygame.mixer.music.stop()
    _music_stream = None


@lru_cache(maxsize=8)
def load_sound_effect(path):
    if pygame.mixer.get_init() is None:
        pygame.mixer.init()
    return pygame.mixer.Sound(file=io.BytesIO(_decode_audio_to_wav(str(path))))


def handle_window_state_event(event):
    global _window_maximized

    maximized_event = getattr(pygame, "WINDOWMAXIMIZED", None)
    restored_event = getattr(pygame, "WINDOWRESTORED", None)
    if maximized_event is not None and event.type == maximized_event:
        _window_maximized = True
    elif restored_event is not None and event.type == restored_event:
        _window_maximized = False


def is_window_resize_event(event):
    resize_events = {pygame.VIDEORESIZE}
    for event_name in ("WINDOWRESIZED", "WINDOWSIZECHANGED"):
        event_type = getattr(pygame, event_name, None)
        if event_type is not None:
            resize_events.add(event_type)
    return event.type in resize_events


def restore_windowed_mode():
    global _window_maximized

    screen = pygame.display.get_surface()
    if screen is None:
        return None
    if not _window_maximized and not (screen.get_flags() & pygame.FULLSCREEN):
        return screen
    screen = pygame.display.set_mode(WINDOWED_SIZE, pygame.RESIZABLE)
    _window_maximized = False
    return screen


def draw_centered_text(surface, text, font, color, center):
    label = font.render(text, True, color)  # 產生 pygame 文字圖像
    surface.blit(label, label.get_rect(center=center))  # 將文字置中繪製


def _draw_wood_text(surface, text, font, position):
    highlight = font.render(text, True, (255, 220, 163))
    shadow = font.render(text, True, (45, 24, 11))
    label = font.render(text, True, (58, 31, 14))
    surface.blit(highlight, (position[0] - 1, position[1] - 1))
    surface.blit(shadow, (position[0] + 1, position[1] + 1))
    surface.blit(label, position)


def _draw_centered_wood_text(surface, text, font, rect):
    label_rect = font.render(text, True, (66, 35, 16)).get_rect(center=rect.center)
    _draw_wood_text(surface, text, font, label_rect.topleft)


def _draw_paper(surface, rect):
    pygame.draw.rect(surface, (74, 48, 30), rect.move(2, 2))
    surface.blit(
        _get_paper_image(rect.width, rect.height),
        rect.topleft,
    )


def _draw_paper_text(surface, text, font, position, max_width):
    label = font.render(text, True, (48, 38, 29))
    font_size = font.get_height()
    while label.get_width() > max_width and font_size > 10:
        font_size -= 1
        font = pygame.font.SysFont("Microsoft JhengHei", font_size, bold=True)
        label = font.render(text, True, (48, 38, 29))
    surface.blit(label, position)


def _scale_video_frame(frame, source_size, target_size):
    image = pygame.image.frombuffer(frame, source_size, "RGB").copy()
    return pygame.transform.smoothscale(image, target_size)


def _open_background_video(screen_size):
    reader = imageio_ffmpeg.read_frames(str(BACKGROUND_VIDEO), pix_fmt="rgb24")
    try:
        metadata = next(reader)
        first_frame = next(reader)
    except StopIteration as exc:
        reader.close()
        raise RuntimeError(f"背景影片沒有可播放影格：{BACKGROUND_VIDEO}") from exc
    return (
        reader,
        metadata,
        _scale_video_frame(first_frame, metadata["size"], screen_size),
    )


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


@lru_cache(maxsize=2)
def _load_wooden_board(board_type):
    image_path = BLOCK_IMAGE_DIR / WOODEN_BOARD_FILES[board_type]
    return pygame.image.load(str(image_path))


@lru_cache(maxsize=1)
def _load_paper_image():
    source = pygame.image.load(str(PAPER_IMAGE))
    width, height = source.get_size()
    # Crop the gray JPEG canvas while keeping the photographed paper edge.
    paper_bounds = pygame.Rect(
        round(width * 0.09),
        round(height * 0.07),
        round(width * 0.815),
        round(height * 0.86),
    )
    return source.subsurface(paper_bounds).copy()


@lru_cache(maxsize=32)
def _get_paper_image(width, height):
    return pygame.transform.smoothscale(
        _load_paper_image(),
        (width, height),
    )


@lru_cache(maxsize=32)
def _get_wooden_board_image(board_type, width, height):
    source = _load_wooden_board(board_type)
    board_bounds = source.get_bounding_rect()
    return pygame.transform.smoothscale(
        source.subsurface(board_bounds).copy(),
        (width, height),
    )


def _draw_wooden_board(screen, board_type, rect):
    screen.blit(
        _get_wooden_board_image(board_type, rect.width, rect.height),
        rect.topleft,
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
    screen = pygame.display.get_surface()
    if screen is None:
        screen = pygame.display.set_mode(WINDOWED_SIZE, pygame.RESIZABLE)
    pygame.display.set_caption("俄羅斯方塊變異版")  # 設定視窗標題
    width, height = screen.get_size()  # 讀取使用者螢幕尺寸
    clock = pygame.time.Clock()  # 控制畫面更新頻率

    title_font = pygame.font.SysFont("Microsoft JhengHei", 64, bold=True)  # 主標題字型
    button_font = pygame.font.SysFont("Microsoft JhengHei", 32, bold=True)  # 按鈕字型
    hint_font = pygame.font.SysFont("Microsoft JhengHei", 20)  # 提示文字字型

    button_rect = pygame.Rect(
        0,
        0,
        min(260, max(1, width - 32)),
        min(74, max(1, height - 32)),
    )  # 建立「開始遊戲」按鈕範圍
    button_rect.center = (width // 2, height // 2 + min(76, height // 8))
    running = True  # 控制程式是否持續執行
    started = False  # 記錄玩家是否點擊開始遊戲
    video_reader = None

    try:
        play_music(OPENING_MUSIC)

        video_reader, video_metadata, background_frame = _open_background_video(
            screen.get_size()
        )
        frame_interval_ms = max(1, round(1000 / video_metadata["fps"]))
        next_video_frame_at = pygame.time.get_ticks() + frame_interval_ms

        def refresh_window():
            nonlocal screen, width, height, background_frame
            nonlocal title_font, button_font, hint_font
            screen = pygame.display.get_surface()
            if screen is None:
                raise RuntimeError("視窗調整後沒有可用的 Pygame 顯示表面")
            width, height = screen.get_size()
            title_size = max(18, min(64, width // 12, height // 7))
            button_size = max(14, min(32, width // 24, height // 15))
            hint_size = max(11, min(20, width // 48, height // 32))
            title_font = pygame.font.SysFont(
                "Microsoft JhengHei",
                title_size,
                bold=True,
            )
            button_font = pygame.font.SysFont(
                "Microsoft JhengHei",
                button_size,
                bold=True,
            )
            hint_font = pygame.font.SysFont("Microsoft JhengHei", hint_size)
            button_rect.size = (
                min(260, max(1, width - 32)),
                min(74, max(1, height - 32)),
            )
            button_rect.center = (
                width // 2,
                height // 2 + min(76, height // 8),
            )
            background_frame = pygame.transform.smoothscale(
                background_frame,
                screen.get_size(),
            )

        refresh_window()

        while running:
            mouse_pos = pygame.mouse.get_pos()  # 取得滑鼠目前位置
            button_hovered = button_rect.collidepoint(
                mouse_pos
            )  # 判斷滑鼠是否停在按鈕上
            button_down = False  # 記錄本幀是否正在按下按鈕

            for event in pygame.event.get():  # 讀取鍵盤、滑鼠與視窗事件
                handle_window_state_event(event)
                if event.type == pygame.QUIT:
                    running = False  # 按右上角關閉遊戲
                elif is_window_resize_event(event):
                    refresh_window()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    restore_windowed_mode()
                    refresh_window()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if button_hovered:
                        button_down = True  # 滑鼠左鍵按下按鈕
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if button_hovered:
                        started = True  # 滑鼠左鍵放開後開始遊戲
                        running = False

            current_time = pygame.time.get_ticks()
            if current_time >= next_video_frame_at:
                try:
                    frame = next(video_reader)
                except StopIteration:
                    video_reader.close()
                    video_reader, video_metadata, background_frame = (
                        _open_background_video(screen.get_size())
                    )
                    frame_interval_ms = max(1, round(1000 / video_metadata["fps"]))
                else:
                    background_frame = _scale_video_frame(
                        frame,
                        video_metadata["size"],
                        screen.get_size(),
                    )
                next_video_frame_at = current_time + frame_interval_ms

            screen.blit(background_frame, (0, 0))

            panel_rect = pygame.Rect(
                0,
                0,
                max(1, min(680, width - 64)),
                max(1, min(330, height - 64)),
            )  # 建立中央選單面板
            panel_rect.center = (width // 2, height // 2)  # 將面板置於畫面中央
            pygame.draw.rect(
                screen, PANEL, panel_rect, border_radius=12
            )  # 繪製面板底色
            pygame.draw.rect(
                screen, PANEL_BORDER, panel_rect, width=2, border_radius=12
            )  # 繪製面板外框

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

            button_color = (
                BUTTON_PRESSED
                if button_down
                else BUTTON_HOVER if button_hovered else BUTTON
            )  # 依滑鼠狀態選擇按鈕顏色
            pygame.draw.rect(
                screen, button_color, button_rect, border_radius=8
            )  # 繪製滑鼠可操作的開始按鈕
            draw_centered_text(
                screen, "開始遊戲", button_font, TEXT, button_rect.center
            )  # 繪製按鈕文字

            draw_centered_text(
                screen,
                "要切英文輸入",
                hint_font,
                MUTED_TEXT,
                (width // 2, height - 42),
            )

            pygame.display.flip()  # 顯示本幀畫面
            clock.tick(60)  # 將畫面更新限制在每秒 60 幀
    finally:
        if video_reader is not None:
            video_reader.close()
        stop_music()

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


def _draw_centered_piece_preview(screen, piece, area, max_cell_size):
    if not piece:
        return
    matrix = piece.get("matrix", [])
    occupied = [
        (row, column)
        for row, values in enumerate(matrix)
        for column, cell in enumerate(values)
        if cell
    ]
    if not occupied:
        return

    min_row = min(row for row, _ in occupied)
    max_row = max(row for row, _ in occupied)
    min_column = min(column for _, column in occupied)
    max_column = max(column for _, column in occupied)
    piece_width = max_column - min_column + 1
    piece_height = max_row - min_row + 1
    cell_size = max(
        1,
        min(
            max_cell_size,
            area.width // piece_width,
            area.height // piece_height,
        ),
    )
    x = area.centerx - piece_width * cell_size // 2 - min_column * cell_size
    y = area.centery - piece_height * cell_size // 2 - min_row * cell_size
    _draw_piece_preview(screen, piece, x, y, cell_size)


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


def _get_board_layout(screen_size, board):
    width, height = screen_size
    board_rows = len(board)
    board_cols = len(board[0])
    sidebar_width = max(150, min(250, width // 4))
    hold_panel_width = max(96, min(140, width // 6))
    left_reserved_width = hold_panel_width + 16
    board_area_width = max(1, width - sidebar_width - 30 - left_reserved_width)
    cell_size = max(
        1,
        min(
            board_area_width // board_cols,
            max(1, (height - 32) // board_rows),
        ),
    )
    board_width = board_cols * cell_size
    board_height = board_rows * cell_size
    offset_x = left_reserved_width + max(0, (board_area_width - board_width) // 2)
    offset_y = max(8, (height - board_height) // 2)
    return (
        offset_x,
        offset_y,
        cell_size,
        board_width,
        board_height,
        hold_panel_width,
    )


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
    screen.fill(BACKGROUND)  # 填入深綠色背景

    if not board or not board[0]:
        return
    width, height = screen.get_size()
    (
        offset_x,
        offset_y,
        cell_size,
        board_width,
        board_height,
        hold_panel_width,
    ) = _get_board_layout(screen.get_size(), board)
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

    hold_panel = pygame.Rect(
        8,
        16,
        hold_panel_width,
        126,
    )
    hold_title_board = pygame.Rect(
        hold_panel.x,
        hold_panel.y,
        hold_panel.width,
        42,
    )
    hold_piece_board = pygame.Rect(
        hold_panel.x,
        hold_panel.y + 44,
        hold_panel.width,
        hold_panel.height - 44,
    )
    _draw_wooden_board(screen, "hold", hold_title_board)
    _draw_wooden_board(screen, "hold", hold_piece_board)
    hold_piece_paper = pygame.Rect(
        hold_piece_board.x + 10,
        hold_piece_board.y + 7,
        max(1, hold_piece_board.width - 20),
        max(1, hold_piece_board.height - 14),
    )
    _draw_paper(screen, hold_piece_paper)

    panel_x = offset_x + board_width + 16
    panel_width = max(1, width - panel_x - 8)
    title_font = pygame.font.SysFont(
        "Microsoft JhengHei",
        max(16, min(24, cell_size)),
        bold=True,
    )
    body_font = pygame.font.SysFont(
        "Microsoft JhengHei",
        max(12, min(17, cell_size - 3)),
        bold=True,
    )
    small_font = pygame.font.SysFont(
        "Microsoft JhengHei",
        max(11, min(14, cell_size - 5)),
        bold=True,
    )

    _draw_centered_wood_text(screen, "暫存方塊", small_font, hold_title_board)
    _draw_centered_piece_preview(
        screen,
        held_piece,
        hold_piece_paper,
        16,
    )

    status_board = pygame.Rect(panel_x, 16, panel_width, 128)
    next_board = pygame.Rect(panel_x, 150, panel_width, 108)
    controls_board = pygame.Rect(panel_x, 264, panel_width, 204)
    _draw_wooden_board(screen, "panel", status_board)
    _draw_wooden_board(screen, "panel", next_board)
    _draw_wooden_board(screen, "panel", controls_board)

    status_paper = pygame.Rect(
        panel_x + 10,
        status_board.y + 38,
        max(1, panel_width - 20),
        78,
    )
    next_piece_paper = pygame.Rect(
        panel_x + 12,
        next_board.y + 32,
        max(1, panel_width - 24),
        next_board.height - 42,
    )
    _draw_paper(screen, status_paper)
    _draw_paper(screen, next_piece_paper)

    def draw_label(text, y, font=body_font):
        _draw_wood_text(screen, text, font, (panel_x + 18, y))

    def draw_paper_label(text, paper, y, font):
        _draw_paper_text(
            screen,
            text,
            font,
            (paper.x + 8, y),
            max(1, paper.width - 16),
        )

    draw_label("十字方塊", 25, title_font)
    status = score_status or {"score": 0, "lines": 0, "level": 1}
    draw_paper_label(f"分數  {status['score']}", status_paper, 60, body_font)
    draw_paper_label(f"消行  {status['lines']}", status_paper, 84, body_font)
    draw_paper_label(f"等級  {status['level']}", status_paper, 108, body_font)
    draw_label("下一顆", 158, small_font)
    _draw_centered_piece_preview(
        screen,
        next_piece,
        next_piece_paper,
        16,
    )
    controls_y = 276
    draw_label("操作介紹", controls_y, small_font)
    controls_paper = pygame.Rect(
        panel_x + 10,
        controls_y + 22,
        max(1, panel_width - 20),
        156,
    )
    _draw_paper(screen, controls_paper)
    controls = (
        "← → 移動",
        "↓ 軟降",
        "Space 硬降",
        "↑ / X / Z 旋轉",
        "C 暫存",
        "P 暫停",
    )
    for index, control in enumerate(controls):
        draw_paper_label(
            control,
            controls_paper,
            controls_paper.y + 2 + index * 22,
            small_font,
        )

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
            "Enter 重玩    T 回主畫面    Esc 還原 / Q 離開",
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


def animate_world_rotation(
    screen,
    before_board,
    after_board,
    *,
    score_status,
    held_piece,
    next_piece,
    duration_ms=1000,
    direction="R",
):
    if duration_ms <= 0:
        raise ValueError("旋轉動畫時間必須大於 0")
    if direction not in ("L", "R"):
        raise ValueError("direction 必須是 'L' 或 'R'")

    transition_started = pygame.time.get_ticks()
    snapshot = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    draw_cross_board(
        snapshot,
        before_board,
        score_status=score_status,
        held_piece=held_piece,
        next_piece=next_piece,
    )
    offset_x, offset_y, _, board_width, board_height, _ = _get_board_layout(
        screen.get_size(), before_board
    )
    board_rect = pygame.Rect(offset_x, offset_y, board_width, board_height)
    board_snapshot = snapshot.subsurface(board_rect).copy()

    animation_started = pygame.time.get_ticks()
    clock = pygame.time.Clock()
    rotation_sign = -1 if direction == "R" else 1

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None

        elapsed = pygame.time.get_ticks() - animation_started
        progress = min(1.0, elapsed / duration_ms)
        eased_progress = (1 - math.cos(math.pi * progress)) / 2

        draw_cross_board(
            screen,
            after_board,
            score_status=score_status,
            held_piece=held_piece,
            next_piece=next_piece,
        )
        rotated_board = pygame.transform.rotozoom(
            board_snapshot,
            rotation_sign * 90 * eased_progress,
            1,
        )
        previous_clip = screen.get_clip()
        screen.set_clip(board_rect)
        screen.fill(BACKGROUND, board_rect)
        screen.blit(rotated_board, rotated_board.get_rect(center=board_rect.center))
        screen.set_clip(previous_clip)
        pygame.display.flip()

        if progress >= 1:
            break
        clock.tick(60)

    draw_cross_board(
        screen,
        after_board,
        score_status=score_status,
        held_piece=held_piece,
        next_piece=next_piece,
    )
    pygame.display.flip()
    return pygame.time.get_ticks() - transition_started
