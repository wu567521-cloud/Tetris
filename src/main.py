import random

import pygame
from game_engine import (
    FPS,
    clear_full_rows,
    create_cross_board,
    is_playable_cell,
    move_piece,
    process_environment,
    rotate_piece,
    rotate_world,
    ScoreTracker,
)
from block_handler import (
    SHAPES_MATRIX,
    decode_piece_code,
    generate_piece,
    merge_piece,
    special_block,
)
from ui import (
    GAME_OVER_SOUND,
    GAMEPLAY_MUSIC,
    animate_world_rotation,
    close_background_video,
    draw_cross_board,
    get_game_over_action,
    get_background_frame,
    handle_window_state_event,
    is_window_resize_event,
    load_sound_effect,
    play_music,
    restore_windowed_mode,
    show_start_screen,
    stop_music,
)


FALL_INTERVAL_MS = 1000
SAND_FALL_INTERVAL_MS = 500  # 已落地的流沙方塊：一般方塊下落速度的兩倍
ROTATE_INTERVAL_MS = 20000
MOVE_REPEAT_DELAY_MS = 250
MOVE_REPEAT_INTERVAL_MS = 80
LOCK_DELAY_MS = 500
MAX_LOCK_RESETS = 15
MOVE_KEY_DIRECTIONS = {
    pygame.K_LEFT: "L",
    pygame.K_RIGHT: "R",
    pygame.K_DOWN: "D",
}

def _ensure_queue(queue):
    queue = list(queue)
    if not queue:
        queue = list(SHAPES_MATRIX)
        random.shuffle(queue)
    return queue


def place_piece(board, piece_info, position=(0, 13)):
    """以複製棋盤的方式放置方塊；失敗時不更動棋盤。"""
    if not board or not board[0]:
        return board, None, False
    matrix = piece_info.get("matrix", [])
    if not matrix or any(len(row) != len(matrix[0]) for row in matrix):
        return board, None, False

    start_row, start_col = position
    piece = {
        "code": piece_info["code"],
        "matrix": [row[:] for row in matrix],
        "position": [start_row, start_col],
    }
    new_board = [row[:] for row in board]

    for row, shape_row in enumerate(piece["matrix"]):
        for col, cell in enumerate(shape_row):
            if cell == 0:
                continue
            board_row = start_row + row
            board_col = start_col + col
            if (
                not 0 <= board_row < len(new_board)
                or not 0 <= board_col < len(new_board[0])
                or not is_playable_cell(board_row, board_col)
                or new_board[board_row][board_col] != 0
            ):
                return board, None, False

    for row, shape_row in enumerate(piece["matrix"]):
        for col, cell in enumerate(shape_row):
            if cell:
                new_board[start_row + row][start_col + col] = cell
    return new_board, piece, True


def place_piece_at_top(board, piece_info):
    """從可玩區上緣選擇最接近中心且可放置的位置。"""
    if not board or not board[0]:
        return board, None, False
    matrix = piece_info.get("matrix", [])
    if not matrix or any(len(row) != len(matrix[0]) for row in matrix):
        return board, None, False

    occupied_columns = [
        col
        for shape_row in matrix
        for col, cell in enumerate(shape_row)
        if cell
    ]
    if not occupied_columns:
        return board, None, False
    shape_center = (min(occupied_columns) + max(occupied_columns) + 1) / 2
    playable_columns = [
        col
        for col in range(len(board[0]))
        if is_playable_cell(0, col)
    ]
    if not playable_columns:
        return board, None, False
    well_center = (playable_columns[0] + playable_columns[-1] + 1) / 2
    max_start = len(board[0]) - len(matrix[0])
    if max_start < 0:
        return board, None, False
    candidate_columns = sorted(
        range(max_start + 1),
        key=lambda col: abs(col + shape_center - well_center),
    )
    for start_col in candidate_columns:
        placed_board, piece, success = place_piece(
            board, piece_info, (0, start_col)
        )
        if success:
            return placed_board, piece, True
    return board, None, False


def remove_piece(board, piece_info):
    """從棋盤移除目前受玩家控制的方塊。"""
    new_board = [row[:] for row in board]
    start_row, start_col = piece_info["position"]
    for row, shape_row in enumerate(piece_info["matrix"]):
        for col, cell in enumerate(shape_row):
            if cell == 0:
                continue
            board_row = start_row + row
            board_col = start_col + col
            if (
                0 <= board_row < len(new_board)
                and 0 <= board_col < len(new_board[0])
                and new_board[board_row][board_col] == cell
            ):
                new_board[board_row][board_col] = 0
    return new_board


def spawn_new_piece(board, queue, times):
    """生成方塊；出生失敗時保留原佇列和編號供呼叫端決定如何處理。"""
    original_queue = list(queue)
    base_code, next_queue, next_times = generate_piece(
        _ensure_queue(queue), times
    )
    full_code = base_code + special_block()
    _, piece_type, _ = decode_piece_code(full_code)
    raw_matrix = SHAPES_MATRIX[piece_type]
    _, piece_matrix = merge_piece(full_code, raw_matrix)
    piece_info = {
        "code": full_code,
        "matrix": piece_matrix,
    }
    new_board, placed_piece, success = place_piece_at_top(board, piece_info)
    if not success:
        return None, original_queue, times, False, board
    return placed_piece, _ensure_queue(next_queue), next_times, True, new_board


def try_hold_piece(board, active_piece, held_piece, queue, times):
    """原子式存取方塊；替換方塊無法出生時保留原本狀態。"""
    if active_piece is None:
        return board, active_piece, held_piece, queue, times, False

    current_piece = {
        "code": active_piece["code"],
        "matrix": [row[:] for row in active_piece["matrix"]],
    }
    board_without_active = remove_piece(board, active_piece)

    if held_piece is None:
        replacement, new_queue, new_times, success, new_board = spawn_new_piece(
            board_without_active, queue, times
        )
        if not success:
            return board, active_piece, held_piece, queue, times, False
    else:
        new_board, replacement, success = place_piece_at_top(
            board_without_active, held_piece
        )
        if not success:
            return board, active_piece, held_piece, queue, times, False
        new_queue, new_times = queue, times

    return new_board, replacement, current_piece, new_queue, new_times, True


def _preview_piece(queue):
    if not queue:
        return None
    piece_type = queue[0]
    code = piece_type * 10 + 1
    _, matrix = merge_piece(code, SHAPES_MATRIX[piece_type])
    return {
        "code": code,
        "matrix": matrix,
    }


def _is_grounded(board, piece):
    if piece is None:
        return False
    _, moved_piece = move_piece(board, "D", piece)
    return moved_piece["position"] == piece["position"]


def _ghost_piece(board, piece):
    if piece is None:
        return None
    ghost_board = board
    ghost = {
        "code": piece["code"],
        "matrix": [row[:] for row in piece["matrix"]],
        "position": list(piece["position"]),
    }
    while True:
        ghost_board, moved = move_piece(ghost_board, "D", ghost)
        if moved["position"] == ghost["position"]:
            return ghost
        ghost = moved


def apply_pending_world_rotation(board, pending_world_rotation):
    """方塊鎖定後才旋轉整個世界；活動方塊移動時不旋轉。"""
    if not pending_world_rotation:
        return board, False

    # 此時呼叫端已確認方塊落地／鎖定，因此活動方塊不再參與旋轉排除。
    rotated_board, _, rotation_succeeded = rotate_world(board, None)
    return rotated_board, rotation_succeeded


def main():
    if not show_start_screen():
        close_background_video()
        pygame.quit()
        return
    screen = pygame.display.get_surface()
    if screen is None:
        pygame.quit()
        raise RuntimeError("初始畫面沒有建立 Pygame 顯示視窗")
    pygame.display.set_caption("30x30 十字旋轉俄羅斯方塊")
    clock = pygame.time.Clock()
    app_running = True
    focus_lost_event = getattr(pygame, "WINDOWFOCUSLOST", None)
    game_over_sound = load_sound_effect(GAME_OVER_SOUND)

    while app_running:
        game_over_sound.stop()
        play_music(GAMEPLAY_MUSIC)
        board = create_cross_board()
        piece_queue = []
        times_counter = 1
        can_hold = True
        held_piece = None
        score_tracker = ScoreTracker()
        active_piece, piece_queue, times_counter, success, board = spawn_new_piece(
            board, piece_queue, times_counter
        )
        game_over = not success
        game_over_sound_played = False
        game_over_reason = "出生位置被方塊占據" if game_over else ""
        paused = False
        pause_started = None
        held_move_key = None
        next_move_repeat_time = 0
        grounded_since = None
        lock_resets = 0
        # 只在方塊鎖定後執行；計時到點時先排定旋轉，不打斷目前活動方塊的移動。
        pending_world_rotation = False
        current_time = pygame.time.get_ticks()
        last_simulation_time = current_time
        last_sand_fall_time = current_time
        last_rotate_time = current_time
        restart_requested = False
        return_to_title = False

        while app_running and not restart_requested and not return_to_title:
            clock.tick(FPS)
            current_time = pygame.time.get_ticks()
            if game_over and not game_over_sound_played:
                stop_music()
                game_over_sound.play()
                game_over_sound_played = True

            status = score_tracker.get_status()
            pygame.display.set_caption(
                "十字旋轉俄羅斯方塊 | "
                f"分數: {status['score']} | 消行: {status['lines']} | "
                f"等級: {status['level']}"
            )

            rotation_animated = False
            for event in pygame.event.get():
                handle_window_state_event(event)
                if is_window_resize_event(event):
                    screen = pygame.display.get_surface()
                    continue
                if event.type == pygame.QUIT:
                    app_running = False
                    break
                if focus_lost_event is not None and event.type == focus_lost_event:
                    if not paused and not game_over:
                        paused = True
                        pause_started = current_time
                    held_move_key = None
                    continue
                if event.type == pygame.KEYUP and event.key == held_move_key:
                    held_move_key = None
                    continue
                if game_over:
                    if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                        action = get_game_over_action(
                            event.pos, screen.get_size()
                        )
                        if action == "restart":
                            restart_requested = True
                            break
                        if action == "title":
                            return_to_title = True
                            break
                        if action == "quit":
                            app_running = False
                            break
                        continue
                    if event.type != pygame.KEYDOWN:
                        continue
                    if event.key in (
                        pygame.K_r,
                        pygame.K_RETURN,
                        pygame.K_KP_ENTER,
                    ):
                        restart_requested = True
                        break
                    if event.key == pygame.K_t:
                        return_to_title = True
                        break
                    if event.key == pygame.K_ESCAPE:
                        screen = restore_windowed_mode()
                        continue
                    if event.key == pygame.K_q:
                        app_running = False
                        break
                    continue
                if event.type != pygame.KEYDOWN:
                    continue

                if event.key == pygame.K_ESCAPE:
                    screen = restore_windowed_mode()
                    continue
                if event.key == pygame.K_q:
                    app_running = False
                    break
                if event.key == pygame.K_p:
                    if paused:
                        paused_duration = current_time - pause_started
                        last_simulation_time += paused_duration
                        last_sand_fall_time += paused_duration
                        last_rotate_time += paused_duration
                        if grounded_since is not None:
                            grounded_since += paused_duration
                        next_move_repeat_time += paused_duration
                        paused = False
                        pause_started = None
                    else:
                        paused = True
                        pause_started = current_time
                    held_move_key = None
                    continue
                if paused:
                    continue

                if event.key in MOVE_KEY_DIRECTIONS:
                    direction = MOVE_KEY_DIRECTIONS[event.key]
                    was_grounded = _is_grounded(board, active_piece)
                    old_position = list(active_piece["position"])
                    board, active_piece = move_piece(board, direction, active_piece)
                    moved = active_piece["position"] != old_position
                    if direction == "D" and moved:
                        score_tracker.add_soft_drop()
                    if moved and was_grounded:
                        if _is_grounded(board, active_piece) and lock_resets < MAX_LOCK_RESETS:
                            grounded_since = current_time
                            lock_resets += 1
                        else:
                            grounded_since = None
                    held_move_key = event.key
                    next_move_repeat_time = current_time + MOVE_REPEAT_DELAY_MS
                elif event.key in (pygame.K_UP, pygame.K_x, pygame.K_z):
                    direction = "L" if event.key == pygame.K_z else "R"
                    was_grounded = _is_grounded(board, active_piece)
                    old_board = board
                    board = rotate_piece(board, active_piece, direction)
                    if board is not old_board and was_grounded:
                        if _is_grounded(board, active_piece) and lock_resets < MAX_LOCK_RESETS:
                            grounded_since = current_time
                            lock_resets += 1
                        else:
                            grounded_since = None
                elif event.key == pygame.K_SPACE:
                    distance = 0
                    while True:
                        old_position = list(active_piece["position"])
                        board, active_piece = move_piece(
                            board, "D", active_piece
                        )
                        if active_piece["position"] == old_position:
                            break
                        distance += 1
                    score_tracker.add_hard_drop(distance)
                    board, cleared_lines = clear_full_rows(board)
                    if cleared_lines:
                        score_tracker.clear_lines(cleared_lines)
                    if pending_world_rotation:
                        board_before_rotation = board
                        board, rotation_succeeded = apply_pending_world_rotation(
                            board, True
                        )
                        if rotation_succeeded:
                            pending_world_rotation = False
                            animation_duration = animate_world_rotation(
                                screen,
                                board_before_rotation,
                                board,
                                score_status=score_tracker.get_status(),
                                held_piece=held_piece,
                                next_piece=_preview_piece(piece_queue),
                                background_frame_provider=get_background_frame,
                            )
                            if animation_duration is None:
                                app_running = False
                                break
                            current_time = pygame.time.get_ticks()
                            last_simulation_time = current_time
                            last_sand_fall_time += animation_duration
                            last_rotate_time += animation_duration
                            next_move_repeat_time = current_time
                            held_move_key = None
                            rotation_animated = True
                        else:
                            game_over = True
                            game_over_reason = "方塊鎖定後旋轉世界失敗"
                    can_hold = True
                    if not game_over:
                        active_piece, piece_queue, times_counter, success, board = (
                            spawn_new_piece(board, piece_queue, times_counter)
                        )
                        game_over = not success
                        if game_over:
                            game_over_reason = "新方塊無法出生"
                    grounded_since = None
                    lock_resets = 0
                elif event.key == pygame.K_c and can_hold:
                    (
                        board,
                        active_piece,
                        held_piece,
                        piece_queue,
                        times_counter,
                        hold_succeeded,
                    ) = try_hold_piece(
                        board,
                        active_piece,
                        held_piece,
                        piece_queue,
                        times_counter,
                    )
                    if hold_succeeded:
                        can_hold = False
                        grounded_since = None
                        lock_resets = 0
                if rotation_animated:
                    break

            if not app_running or restart_requested or return_to_title:
                break

            if not paused and not game_over:
                if held_move_key is not None and current_time >= next_move_repeat_time:
                    direction = MOVE_KEY_DIRECTIONS[held_move_key]
                    was_grounded = _is_grounded(board, active_piece)
                    old_position = list(active_piece["position"])
                    board, active_piece = move_piece(
                        board, direction, active_piece
                    )
                    moved = active_piece["position"] != old_position
                    if direction == "D" and moved:
                        score_tracker.add_soft_drop()
                    if moved and was_grounded:
                        if _is_grounded(board, active_piece) and lock_resets < MAX_LOCK_RESETS:
                            grounded_since = current_time
                            lock_resets += 1
                        else:
                            grounded_since = None
                    next_move_repeat_time = (
                        current_time + MOVE_REPEAT_INTERVAL_MS
                    )

                while current_time - last_rotate_time >= ROTATE_INTERVAL_MS:
                    # 時間到只排定旋轉；等目前方塊鎖定後再執行世界旋轉。
                    pending_world_rotation = True
                    last_rotate_time += ROTATE_INTERVAL_MS

                while (
                    not game_over
                    and current_time - last_simulation_time >= FALL_INTERVAL_MS
                ):
                    last_simulation_time += FALL_INTERVAL_MS
                    old_position = list(active_piece["position"])
                    board, active_piece = move_piece(
                        board, "D", active_piece
                    )
                    if active_piece["position"] == old_position:
                        if grounded_since is None:
                            grounded_since = last_simulation_time
                    else:
                        grounded_since = None

                # 流沙在方塊已落地後以 500ms 為週期繼續移動，
                # 因此相較一般方塊的 1000ms 下落間隔快兩倍。
                while (
                    not game_over
                    and current_time - last_sand_fall_time >= SAND_FALL_INTERVAL_MS
                ):
                    last_sand_fall_time += SAND_FALL_INTERVAL_MS
                    board = process_environment(
                        board, active_piece, apply_gravity=True
                    )

                if _is_grounded(board, active_piece):
                    if grounded_since is None:
                        grounded_since = current_time
                    elif current_time - grounded_since >= LOCK_DELAY_MS:
                        board, cleared_lines = clear_full_rows(board)
                        if cleared_lines:
                            score_tracker.clear_lines(cleared_lines)
                        if pending_world_rotation:
                            board_before_rotation = board
                            board, rotation_succeeded = apply_pending_world_rotation(
                                board, True
                            )
                            if rotation_succeeded:
                                pending_world_rotation = False
                                animation_duration = animate_world_rotation(
                                    screen,
                                    board_before_rotation,
                                    board,
                                    score_status=score_tracker.get_status(),
                                    held_piece=held_piece,
                                    next_piece=_preview_piece(piece_queue),
                                    background_frame_provider=get_background_frame,
                                )
                                if animation_duration is None:
                                    app_running = False
                                    break
                                current_time = pygame.time.get_ticks()
                                last_simulation_time = current_time
                                last_sand_fall_time += animation_duration
                                last_rotate_time += animation_duration
                                next_move_repeat_time = current_time
                                held_move_key = None
                            else:
                                game_over = True
                                game_over_reason = "方塊鎖定後旋轉世界失敗"
                        can_hold = True
                        if not game_over:
                            active_piece, piece_queue, times_counter, success, board = (
                                spawn_new_piece(board, piece_queue, times_counter)
                            )
                            game_over = not success
                            if game_over:
                                game_over_reason = "新方塊無法出生"
                        grounded_since = None
                        lock_resets = 0
                else:
                    grounded_since = None

            status = score_tracker.get_status()
            draw_cross_board(
                screen,
                board,
                active_piece=active_piece,
                ghost_piece=_ghost_piece(board, active_piece),
                score_status=status,
                held_piece=held_piece,
                next_piece=_preview_piece(piece_queue),
                paused=paused,
                game_over=game_over,
                game_over_reason=game_over_reason,
                background_frame=get_background_frame(screen.get_size()),
            )
            pygame.display.flip()

        if not app_running:
            break
        if restart_requested:
            continue
        if return_to_title:
            game_over_sound.stop()
            if not show_start_screen():
                app_running = False
            continue

    close_background_video()
    pygame.quit()


if __name__ == "__main__":
    main()
