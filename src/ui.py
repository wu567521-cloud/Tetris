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
TITLE_IMAGE = BLOCK_IMAGE_DIR / "標題.png"
GAME_OVER_IMAGE = BLOCK_IMAGE_DIR / "遊戲結束.png"
GAME_OVER_BUTTON_FILES = {
    "restart": "再鍵.png",
    "title": "回程鍵.png",
    "quit": "離開鍵.png",
}
START_FRAME_IMAGE = BLOCK_IMAGE_DIR / "一般介面框.png"
START_BUTTON_IMAGE = BLOCK_IMAGE_DIR / "開始按鍵.png"
CROSS_FRAME_IMAGE = BLOCK_IMAGE_DIR / "十字框.png"
WOODEN_PLAQUE_FILES = {
    "square": "木牌一.png",
    "wide": "木牌二.png",
    "medium": "木牌三.png",
    "header": "木牌四.png",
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
_background_video_reader = None
_background_video_metadata = None
_background_video_frame = None
_background_video_scaled_frame = None
_background_video_scaled_size = None
_background_video_next_frame_at = 0
_background_video_frame_interval = 1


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


def _draw_plaque_title(surface, text, font, rect):
    label = font.render(text, True, (255, 232, 177))
    label_rect = label.get_rect(center=rect.center)
    shadow = font.render(text, True, (48, 27, 12))
    surface.blit(shadow, label_rect.move(2, 2))
    surface.blit(label, label_rect)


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


def _open_background_video():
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
        first_frame,
    )


def get_background_frame(screen_size):
    global _background_video_reader, _background_video_metadata
    global _background_video_frame, _background_video_scaled_frame
    global _background_video_scaled_size, _background_video_next_frame_at
    global _background_video_frame_interval

    if _background_video_reader is None:
        (
            _background_video_reader,
            _background_video_metadata,
            _background_video_frame,
        ) = _open_background_video()
        _background_video_frame_interval = max(
            1,
            round(1000 / _background_video_metadata["fps"]),
        )
        _background_video_scaled_frame = None
        _background_video_scaled_size = None
        _background_video_next_frame_at = (
            pygame.time.get_ticks() + _background_video_frame_interval
        )
    else:
        current_time = pygame.time.get_ticks()
        while current_time >= _background_video_next_frame_at:
            try:
                _background_video_frame = next(_background_video_reader)
                _background_video_scaled_frame = None
            except StopIteration:
                _background_video_reader.close()
                (
                    _background_video_reader,
                    _background_video_metadata,
                    _background_video_frame,
                ) = _open_background_video()
                _background_video_frame_interval = max(
                    1,
                    round(1000 / _background_video_metadata["fps"]),
                )
                _background_video_scaled_frame = None
                _background_video_scaled_size = None
                _background_video_next_frame_at = current_time
            _background_video_next_frame_at += _background_video_frame_interval

    if (
        _background_video_scaled_frame is None
        or _background_video_scaled_size != screen_size
    ):
        _background_video_scaled_frame = _scale_video_frame(
            _background_video_frame,
            _background_video_metadata["size"],
            screen_size,
        )
        _background_video_scaled_size = screen_size
    return _background_video_scaled_frame


def close_background_video():
    global _background_video_reader, _background_video_metadata
    global _background_video_frame, _background_video_scaled_frame
    global _background_video_scaled_size

    if _background_video_reader is not None:
        _background_video_reader.close()
    _background_video_reader = None
    _background_video_metadata = None
    _background_video_frame = None
    _background_video_scaled_frame = None
    _background_video_scaled_size = None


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
def _load_title_image():
    source = pygame.image.load(str(TITLE_IMAGE)).convert_alpha()
    title_bounds = source.get_bounding_rect(min_alpha=1)
    return source.subsurface(title_bounds).copy()


@lru_cache(maxsize=32)
def _get_title_image(width, height):
    return pygame.transform.smoothscale(
        _load_title_image(),
        (width, height),
    )


@lru_cache(maxsize=1)
def _load_game_over_image():
    source = pygame.image.load(str(GAME_OVER_IMAGE)).convert_alpha()
    image_bounds = source.get_bounding_rect(min_alpha=1)
    return source.subsurface(image_bounds).copy()


@lru_cache(maxsize=32)
def _get_game_over_image(width, height):
    return pygame.transform.smoothscale(
        _load_game_over_image(),
        (width, height),
    )


@lru_cache(maxsize=3)
def _load_game_over_button_image(action):
    image_path = BLOCK_IMAGE_DIR / GAME_OVER_BUTTON_FILES[action]
    source = pygame.image.load(str(image_path))
    image_bounds = source.get_bounding_rect(min_alpha=1)
    return source.subsurface(image_bounds).copy()


@lru_cache(maxsize=96)
def _get_game_over_button_image(action, width, height):
    return pygame.transform.smoothscale(
        _load_game_over_button_image(action),
        (width, height),
    )


@lru_cache(maxsize=1)
def _load_start_frame_image():
    source = pygame.image.load(str(START_FRAME_IMAGE)).convert_alpha()
    image_bounds = source.get_bounding_rect(min_alpha=1)
    return source.subsurface(image_bounds).copy()


@lru_cache(maxsize=32)
def _get_start_frame_image(width, height):
    return pygame.transform.smoothscale(
        _load_start_frame_image(),
        (width, height),
    )


@lru_cache(maxsize=1)
def _load_start_button_image():
    source = pygame.image.load(str(START_BUTTON_IMAGE)).convert_alpha()
    image_bounds = source.get_bounding_rect(min_alpha=1)
    return source.subsurface(image_bounds).copy()


@lru_cache(maxsize=32)
def _get_start_button_image(width, height):
    return pygame.transform.smoothscale(
        _load_start_button_image(),
        (width, height),
    )


@lru_cache(maxsize=1)
def _load_cross_frame_image():
    source = pygame.image.load(str(CROSS_FRAME_IMAGE)).convert_alpha()
    image_bounds = source.get_bounding_rect(min_alpha=1)
    return source.subsurface(image_bounds).copy()


@lru_cache(maxsize=32)
def _get_cross_frame_image(width, height):
    return pygame.transform.smoothscale(
        _load_cross_frame_image(),
        (width, height),
    )


@lru_cache(maxsize=4)
def _load_wooden_plaque(plaque_type):
    image_path = BLOCK_IMAGE_DIR / WOODEN_PLAQUE_FILES[plaque_type]
    source = pygame.image.load(str(image_path)).convert_alpha()
    image_bounds = source.get_bounding_rect(min_alpha=1)
    return source.subsurface(image_bounds).copy()


@lru_cache(maxsize=96)
def _get_wooden_plaque_image(plaque_type, width, height):
    return pygame.transform.smoothscale(
        _load_wooden_plaque(plaque_type),
        (width, height),
    )


def _draw_title(screen, panel_rect):
    source_width, source_height = _load_title_image().get_size()
    title_width = min(520, panel_rect.width - 40)
    title_width = max(1, title_width)
    title_height = round(title_width * source_height / source_width)
    max_title_height = max(1, round(panel_rect.height * 0.42))
    if title_height > max_title_height:
        title_height = max_title_height
        title_width = round(title_height * source_width / source_height)

    title_rect = pygame.Rect(
        0,
        0,
        title_width,
        title_height,
    )
    title_rect.center = (
        panel_rect.centerx,
        panel_rect.top + round(panel_rect.height * 0.28),
    )
    screen.blit(
        _get_title_image(title_rect.width, title_rect.height),
        title_rect.topleft,
    )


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

    start_frame_rect = pygame.Rect(0, 0, 620, 310)
    start_frame_rect.center = (width // 2, round(height * 0.63))
    button_rect = pygame.Rect(0, 0, 260, 86)
    button_rect.center = (width // 2, round(height * 0.64))
    running = True  # 控制程式是否持續執行
    started = False  # 記錄玩家是否點擊開始遊戲

    try:
        play_music(OPENING_MUSIC)

        def refresh_window():
            nonlocal screen, width, height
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
            frame_width = min(620, max(1, width - 64))
            frame_height = round(frame_width * 1404 / 2800)
            frame_height = min(frame_height, max(1, height - 220))
            start_frame_rect.size = (frame_width, frame_height)
            start_frame_rect.center = (
                width // 2,
                round(height * 0.63),
            )
            button_width = min(260, max(1, frame_width - 110))
            button_height = round(button_width * 1152 / 3456)
            button_rect.size = (button_width, button_height)
            button_rect.center = (
                width // 2,
                start_frame_rect.centery + round(frame_height * 0.13),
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

            background_frame = get_background_frame(screen.get_size())
            screen.blit(background_frame, (0, 0))

            title_rect = pygame.Rect(
                0,
                0,
                min(520, max(1, width - 64)),
                max(1, round(height * 0.22)),
            )
            title_rect.center = (
                width // 2,
                round(height * 0.20),
            )
            title_source = _load_title_image()
            source_width, source_height = title_source.get_size()
            title_rect.height = round(title_rect.width * source_height / source_width)
            title_rect.width = min(title_rect.width, round(max(1, height * 0.31) * source_width / source_height))
            title_rect.height = round(title_rect.width * source_height / source_width)
            title_rect.center = (width // 2, round(height * 0.20))
            screen.blit(
                _get_title_image(title_rect.width, title_rect.height),
                title_rect.topleft,
            )

            screen.blit(
                _get_start_frame_image(
                    start_frame_rect.width,
                    start_frame_rect.height,
                ),
                start_frame_rect.topleft,
            )

            if started:  # 玩家已按下開始遊戲按鈕
                draw_centered_text(
                    screen,
                    "遊戲即將開始",
                    hint_font,
                    MUTED_TEXT,
                    (width // 2, start_frame_rect.centery - round(start_frame_rect.height * 0.18)),
                )
            else:  # 尚未開始遊戲時顯示準備提示
                draw_centered_text(
                    screen,
                    "準備好接受變異方塊的挑戰",
                    hint_font,
                    MUTED_TEXT,
                    (width // 2, start_frame_rect.centery - round(start_frame_rect.height * 0.18)),
                )

            button_image = _get_start_button_image(
                button_rect.width,
                button_rect.height,
            )
            if button_down:
                pressed_surface = button_image.copy()
                pressed_surface.set_alpha(220)
                screen.blit(pressed_surface, button_rect.topleft)
            else:
                screen.blit(button_image, button_rect.topleft)

            pygame.display.flip()  # 顯示本幀畫面
            clock.tick(60)  # 將畫面更新限制在每秒 60 幀
    finally:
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
    max_button_width = min(
        170,
        max(1, (card_width - 2 * margin - 2 * gap) // len(GAME_OVER_ACTIONS)),
    )
    max_button_height = min(66, max(1, card_height // 8))
    button_sizes = {}
    for action, _ in GAME_OVER_ACTIONS:
        image_width, image_height = _load_game_over_button_image(action).get_size()
        scale = min(
            max_button_width / image_width,
            max_button_height / image_height,
        )
        button_sizes[action] = (
            max(1, round(image_width * scale)),
            max(1, round(image_height * scale)),
        )
    total_width = sum(size[0] for size in button_sizes.values()) + gap * (
        len(GAME_OVER_ACTIONS) - 1
    )
    first_x = (width - total_width) // 2
    button_center_y = (height - card_height) // 2 + round(card_height * 0.83)
    button_rects = {}
    button_x = first_x
    for action, _ in GAME_OVER_ACTIONS:
        button_width, button_height = button_sizes[action]
        button_rects[action] = pygame.Rect(
            button_x,
            button_center_y - button_height // 2,
            button_width,
            button_height,
        )
        button_x += button_width + gap
    return button_rects


def get_game_over_action(position, screen_size):
    for action, rect in get_game_over_button_rects(screen_size).items():
        if rect.collidepoint(position):
            return action
    return None


def _get_board_layout(screen_size, board):
    width, height = screen_size
    board_rows = len(board)
    board_cols = len(board[0])
    sidebar_width = max(96, min(270, round(width * 0.19)))
    side_margin = max(8, round(width * 0.025))
    gap = max(8, round(width * 0.02))
    board_area_width = max(
        1,
        width - 2 * (sidebar_width + side_margin + gap),
    )
    cell_size = max(
        1,
        min(
            board_area_width // board_cols,
            max(1, (height - 40) // board_rows),
        ),
    )
    board_width = board_cols * cell_size
    board_height = board_rows * cell_size
    offset_x = (width - board_width) // 2
    offset_y = (height - board_height) // 2
    return (
        offset_x,
        offset_y,
        cell_size,
        board_width,
        board_height,
        sidebar_width,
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
    background_frame=None,
):
    """繪製棋盤與目前遊戲狀態；格子依視窗尺寸自動縮放。"""
    if background_frame is None:
        screen.fill(BACKGROUND)
    else:
        screen.blit(background_frame, (0, 0))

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
                    fill = (49, 64, 43)
                    border = (70, 83, 53)
                else:
                    fill = (20, 42, 34)
                    border = (39, 62, 45)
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

    frame_padding = max(4, round(cell_size * 0.9))
    frame_rect = pygame.Rect(
        offset_x - frame_padding,
        offset_y - frame_padding,
        board_width + frame_padding * 2,
        board_height + frame_padding * 2,
    )
    screen.blit(
        _get_cross_frame_image(frame_rect.width, frame_rect.height),
        frame_rect.topleft,
    )

    sidebar_width = min(
        hold_panel_width,
        max(1, (width - max(16, round(width * 0.05))) // 2),
    )
    side_margin = max(8, round(width * 0.025))
    left_panel_x = side_margin
    right_panel_x = width - side_margin - sidebar_width
    title_font = pygame.font.SysFont(
        "Microsoft JhengHei",
        max(16, min(25, round(sidebar_width * 0.105))),
        bold=True,
    )
    body_font = pygame.font.SysFont(
        "Microsoft JhengHei",
        max(11, min(17, round(sidebar_width * 0.065))),
        bold=True,
    )
    small_font = pygame.font.SysFont(
        "Microsoft JhengHei",
        max(10, min(15, round(sidebar_width * 0.06))),
        bold=True,
    )

    hold_board = pygame.Rect(
        left_panel_x,
        max(8, round(height * 0.12)),
        sidebar_width,
        max(1, round(sidebar_width * 0.68)),
    )
    status_board = pygame.Rect(
        right_panel_x,
        max(8, round(height * 0.10)),
        sidebar_width,
        max(1, round(height * 0.22)),
    )
    next_board = pygame.Rect(
        right_panel_x,
        round(height * 0.35),
        sidebar_width,
        max(1, round(height * 0.20)),
    )
    controls_board = pygame.Rect(
        right_panel_x,
        round(height * 0.58),
        sidebar_width,
        max(1, height - round(height * 0.58) - max(8, round(height * 0.02))),
    )

    for plaque_type, label, rect in (
        ("wide", "暫存方塊", hold_board),
        ("wide", "十字方塊", status_board),
        ("medium", "下一顆", next_board),
        ("square", "操作介紹", controls_board),
    ):
        screen.blit(
            _get_wooden_plaque_image(plaque_type, rect.width, rect.height),
            rect.topleft,
        )
        _draw_plaque_title(
            screen,
            label,
            title_font,
            pygame.Rect(
                rect.x,
                rect.y + round(rect.height * 0.08),
                rect.width,
                max(1, round(rect.height * 0.23)),
            ),
        )

    hold_piece_area = pygame.Rect(
        hold_board.x + round(hold_board.width * 0.12),
        hold_board.y + round(hold_board.height * 0.34),
        max(1, round(hold_board.width * 0.76)),
        max(1, round(hold_board.height * 0.52)),
    )
    _draw_centered_piece_preview(screen, held_piece, hold_piece_area, 16)

    status = score_status or {"score": 0, "lines": 0, "level": 1}
    status_y = status_board.y + round(status_board.height * 0.36)
    status_line_gap = max(1, round(status_board.height * 0.17))
    for index, (label, value) in enumerate(
        (
            ("分數", f"{status['score']}"),
            ("消行", f"{status['lines']}"),
            ("等級", f"{status['level']}"),
        )
    ):
        y = status_y + index * status_line_gap
        text_color = (48, 38, 29)
        label_image = body_font.render(label, True, text_color)
        value_image = body_font.render(value, True, text_color)
        screen.blit(
            label_image,
            (status_board.x + round(status_board.width * 0.10), y),
        )
        screen.blit(
            value_image,
            (
                status_board.right
                - round(status_board.width * 0.12)
                - value_image.get_width(),
                y,
            ),
        )

    next_piece_area = pygame.Rect(
        next_board.x + round(next_board.width * 0.12),
        next_board.y + round(next_board.height * 0.35),
        max(1, round(next_board.width * 0.76)),
        max(1, round(next_board.height * 0.52)),
    )
    _draw_centered_piece_preview(
        screen,
        next_piece,
        next_piece_area,
        16,
    )
    controls = (
        "← → 移動",
        "↓ 軟降",
        "Space 硬降",
        "↑ / X / Z 旋轉",
        "C 暫存",
        "P 暫停",
    )
    controls_x = controls_board.x + round(controls_board.width * 0.10)
    controls_y = controls_board.y + round(controls_board.height * 0.33)
    controls_line_gap = max(1, round(controls_board.height * 0.095))
    for index, control in enumerate(controls):
        _draw_paper_text(
            screen,
            control,
            small_font,
            (controls_x, controls_y + index * controls_line_gap),
            round(controls_board.width * 0.8),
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
        screen.blit(
            _get_game_over_image(card.width, card.height),
            card.topleft,
        )

        label_font = pygame.font.SysFont("Microsoft JhengHei", 18)
        score_font = pygame.font.SysFont("Microsoft JhengHei", 52, bold=True)
        stat_font = pygame.font.SysFont("Microsoft JhengHei", 28, bold=True)
        card_center_x = card.centerx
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
        for action, _ in GAME_OVER_ACTIONS:
            rect = button_rects[action]
            hovered = rect.collidepoint(mouse_pos)
            button_image = _get_game_over_button_image(
                action,
                rect.width,
                rect.height,
            )
            if hovered:
                button_image = button_image.copy()
                button_image.set_alpha(235)
            screen.blit(button_image, rect.topleft)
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
    background_frame_provider=None,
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
        background_frame=(
            background_frame_provider(screen.get_size())
            if background_frame_provider is not None
            else None
        ),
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
            background_frame=(
                background_frame_provider(screen.get_size())
                if background_frame_provider is not None
                else None
            ),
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
        background_frame=(
            background_frame_provider(screen.get_size())
            if background_frame_provider is not None
            else None
        ),
    )
    pygame.display.flip()
    return pygame.time.get_ticks() - transition_started
