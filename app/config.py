"""Hằng số và cấu hình người dùng (thư mục lưu)."""
import json
import os
import sys
from pathlib import Path

APP_NAME = "DownHub"
DEFAULT_DIR = Path.home() / "Downloads"
ICON_FILE = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
CONFIG_FILE = Path.home() / ".yt_download.json"

# Chất lượng mặc định khi chưa kiểm tra link
VIDEO_QUALITIES = [2160, 1440, 1080, 720, 480, 360]
AUDIO_QUALITIES = [320, 256, 192, 128]

# Thư mục chứa app: cạnh file .exe khi đã đóng gói, gốc dự án khi chạy mã nguồn
APP_DIR = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent.parent
)


def add_local_tools_to_path() -> None:
    """Cho phép đặt ffmpeg.exe / ffprobe.exe / deno.exe trong thư mục `bin` cạnh app."""
    bin_dir = APP_DIR / "bin"
    if bin_dir.is_dir():
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"


def load_save_dir() -> Path:
    try:
        path = Path(json.loads(CONFIG_FILE.read_text(encoding="utf-8"))["save_dir"])
        if path.is_dir():
            return path
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return DEFAULT_DIR


def store_save_dir(path: Path) -> None:
    try:
        CONFIG_FILE.write_text(json.dumps({"save_dir": str(path)}), encoding="utf-8")
    except OSError:
        pass  # Không nhớ được thư mục thì lần sau dùng mặc định
