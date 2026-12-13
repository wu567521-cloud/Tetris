import io
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import pygame


if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent

AUDIO_DIR = PROJECT_ROOT / "assets" / "音檔" / "原始音檔"
OPENING_MUSIC = AUDIO_DIR / "-開場 -19.m4a"
GAMEPLAY_MUSIC = AUDIO_DIR / "-輕快 -18.m4a"
GAME_OVER_SOUND = AUDIO_DIR / "-失敗 -8.m4a"

_music_stream = None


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
