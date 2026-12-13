"""Phần riêng của Facebook: dò thông số thật của các bản có sẵn.

Facebook không cho biết độ phân giải và chuẩn nén của hai bản ghép sẵn `sd`/`hd`,
nên phải đọc bằng ffprobe thì mới hiện đúng chất lượng và chọn được bản H.264.
"""
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

PROBE_TIMEOUT = 20
_STATS = re.compile(r"^[^|]*\b(?:views?|reactions?)\b[^|]*\|\s*")


def clean_title(title: str) -> str:
    """Bỏ phần thống kê Facebook chèn vào đầu, ví dụ "8.4K views · 222 reactions | "."""
    return _STATS.sub("", title) or title


def complete_formats(info: dict) -> None:
    """Điền độ phân giải, chuẩn nén và dung lượng còn thiếu vào danh sách định dạng."""
    unknown = [
        fmt for fmt in info.get("formats", [])
        if not fmt.get("filesize") and fmt.get("url") and fmt.get("protocol") in ("http", "https")
    ]
    if unknown:
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(_probe, unknown))


def _probe(fmt: dict) -> None:
    command = [
        "ffprobe", "-v", "error",
        "-show_entries", "stream=codec_type,codec_name,width,height:format=size",
        "-of", "json", fmt["url"],
    ]
    try:
        result = subprocess.run(
            command, capture_output=True, stdin=subprocess.DEVNULL, timeout=PROBE_TIMEOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        probed = json.loads(result.stdout)
        streams = probed.get("streams") or []
        size = int(probed.get("format", {}).get("size") or 0)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return  # không dò được thì để nguyên, vẫn tải được
    if size:
        fmt["filesize"] = size
    if fmt.get("vcodec"):
        return  # yt-dlp đã biết các thông số còn lại
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video:
        return
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt.update(
        width=video.get("width"),
        height=video.get("height"),
        resolution=f"{video.get('width')}x{video.get('height')}",
        vcodec=video.get("codec_name"),
        acodec=audio.get("codec_name") if audio else "none",
    )
