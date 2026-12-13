"""Lấy thông tin và tải video YouTube, Facebook, TikTok bằng yt-dlp. Không phụ thuộc giao diện."""
import copy
import shutil
import threading
from collections.abc import Callable
from pathlib import Path

from yt_dlp import YoutubeDL
from yt_dlp.utils import YoutubeDLError

from app.core import facebook, tiktok
from app.core.errors import AppError, Cancelled
from app.core.models import DownloadRequest, MediaType, Progress, VideoInfo
from app.core.sizes import format_size, selected_size
from app.core.thumbnail import fetch_thumbnail
from app.core.validators import is_facebook, is_tiktok

ProgressCallback = Callable[[Progress], None]


class _SilentLogger:
    """App dạng cửa sổ không có console nên không in log; lỗi được ném ra ngoài."""

    def debug(self, msg): ...
    def info(self, msg): ...
    def warning(self, msg): ...
    def error(self, msg): ...


def _base_options() -> dict:
    return {
        "logger": _SilentLogger(),
        "noprogress": True,
        "noplaylist": True,
        "playlist_items": "1",
        "color": "never",
        "socket_timeout": 20,
        # YouTube cần một trong các JavaScript runtime này để lấy đủ định dạng
        "js_runtimes": {"deno": {}, "node": {}},
    }


def _resolution(fmt: dict) -> int | None:
    """Cạnh ngắn của khung hình, để video dọc (Shorts) vẫn ra 1080p thay vì 1920p."""
    if fmt.get("vcodec") in (None, "none"):
        return None
    sides = [side for side in (fmt.get("width"), fmt.get("height")) if side]
    return min(sides) if sides else None


def _reject_live(info: dict) -> None:
    if info.get("is_live"):
        raise AppError("Video đang phát trực tiếp. Hãy tải sau khi buổi phát kết thúc.")


def _extract(ydl: YoutubeDL, url: str) -> dict:
    info = ydl.extract_info(url, download=False)
    if "entries" in info:  # bài viết Facebook có nhiều video: lấy video đầu tiên
        info = next((entry for entry in info["entries"] if entry), None)
        if not info:
            raise AppError("Không tìm thấy video nào trong bài viết này.")
    _reject_live(info)
    if is_facebook(url):
        facebook.complete_formats(info)
        info["title"] = facebook.clean_title(info.get("title") or "")
    elif is_tiktok(url):
        info["formats"] = tiktok.clean_formats(info.get("formats", []))
    # Bỏ định dạng yt-dlp tự chọn ở bước đọc, nếu không nó lẫn vào lần chọn khi tải
    return ydl.sanitize_info(info, remove_private_keys=True)


def _has_audio(fmt: dict) -> bool:
    return fmt.get("acodec") != "none"


def _video_formats(formats: list[dict]) -> list[dict]:
    """Các bản có hình mà app thật sự tải được kèm tiếng (video câm thì lấy tất cả)."""
    videos = [fmt for fmt in formats if _resolution(fmt)]
    audio_only = any(fmt.get("vcodec") == "none" and _has_audio(fmt) for fmt in formats)
    with_audio = [fmt for fmt in videos if _has_audio(fmt)]
    return videos if audio_only or not with_audio else with_audio


def fetch_info(url: str) -> VideoInfo:
    with YoutubeDL(_base_options()) as ydl:
        info = _extract(ydl, url)
        thumbnail = fetch_thumbnail(ydl, info)
    resolutions = {_resolution(fmt) for fmt in _video_formats(info.get("formats", []))}
    duration = int(info.get("duration") or 0)
    return VideoInfo(
        title=info.get("title") or "Không có tiêu đề",
        channel=info.get("uploader") or "",
        duration=duration,
        resolutions=sorted(resolutions, reverse=True),
        video_sizes=_estimate_video_sizes(info, resolutions, duration),
        thumbnail=thumbnail,
    )


def _estimate_video_sizes(info: dict, resolutions: set[int], duration: int) -> dict[int, int]:
    """Chọn thử định dạng y như lúc tải để biết dung lượng từng mức chất lượng."""
    sizes = {}
    for resolution in resolutions:
        options = {**_base_options(), **_video_options(info["formats"], resolution)}
        try:
            with YoutubeDL(options) as ydl:
                selected = ydl.process_ie_result(copy.deepcopy(info), download=False)
        except YoutubeDLError:
            continue  # không ước tính được mức này thì thôi, vẫn cho tải
        if size := selected_size(selected, duration):
            sizes[resolution] = size
    return sizes


def _video_selector(formats: list[dict], quality: int) -> str:
    """Ưu tiên bản ghép sẵn H.264 nếu nó đạt đúng độ phân giải tốt nhất trong mức đã chọn."""
    available = {_resolution(fmt) for fmt in _video_formats(formats)}
    if formats and not available:
        raise AppError("Bài đăng này không có video. Bạn có thể chọn MP3 để tải phần nhạc.")
    target = max((res for res in available if res <= quality), default=min(available, default=0))
    for fmt in reversed(formats):  # yt-dlp xếp bản tốt nhất ở cuối
        if _resolution(fmt) == target and fmt["vcodec"] == "h264" and _has_audio(fmt):
            return fmt["format_id"]
    return "bestvideo+bestaudio/best/bestvideo"


def _media_options(request: DownloadRequest, formats: list[dict]) -> dict:
    if request.media is MediaType.AUDIO:
        if formats and not any(_has_audio(fmt) for fmt in formats):
            raise AppError("Video này không có âm thanh nên không tải được MP3.")
        return {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": str(request.quality),
                },
                {"key": "FFmpegMetadata"},
            ],
        }
    return _video_options(formats, request.quality)


def _video_options(formats: list[dict], quality: int) -> dict:
    return {
        "format": _video_selector(formats, quality),
        # Gần độ phân giải đã chọn nhất, rồi ưu tiên H.264/AAC để máy nào cũng mở được
        "format_sort": [f"res:{quality}", "vcodec:h264", "acodec:aac"],
        "merge_output_format": "mp4",
        "postprocessors": [{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}],
    }


def _format_progress(data: dict, label: str) -> Progress:
    done = data.get("downloaded_bytes") or 0
    total = data.get("total_bytes") or data.get("total_bytes_estimate")
    parts = [label, f"{format_size(done)} / {format_size(total)}" if total else format_size(done)]
    if data.get("speed"):
        parts.append(f"{format_size(data['speed'])}/s")
    if data.get("eta") is not None:
        minutes, seconds = divmod(int(data["eta"]), 60)
        parts.append(f"còn {minutes}:{seconds:02d}")
    return Progress(min(done / total, 1.0) if total else None, "  ·  ".join(parts))


def download(request: DownloadRequest, on_progress: ProgressCallback, cancel: threading.Event) -> Path:
    """Tải và chuyển đổi, trả về đường dẫn file hoàn chỉnh."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg not found")
    request.save_dir.mkdir(parents=True, exist_ok=True)

    def check_cancel() -> None:
        if cancel.is_set():
            raise Cancelled

    def progress_hook(data: dict) -> None:
        check_cancel()
        if data["status"] == "downloading":
            audio_only = data.get("info_dict", {}).get("vcodec") == "none"
            on_progress(_format_progress(data, "Đang tải âm thanh" if audio_only else "Đang tải video"))

    def postprocessor_hook(data: dict) -> None:
        check_cancel()
        if data["status"] == "started":
            on_progress(Progress(None, f"Đang xử lý file {request.media.value.upper()}..."))

    # Video ghi độ phân giải thật vì có thể thấp hơn mức đã chọn
    quality = f"{request.quality}kbps" if request.media is MediaType.AUDIO else "%(resolution)s"
    with YoutubeDL(_base_options()) as ydl:
        info = _extract(ydl, request.url)
    check_cancel()
    options = {
        **_base_options(),
        **_media_options(request, info.get("formats", [])),
        # Có chất lượng trong tên để tải lại ở chất lượng khác không bị bỏ qua
        "outtmpl": f"%(title).120B [%(id)s] [{quality}].%(ext)s",
        "paths": {"home": str(request.save_dir)},
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [postprocessor_hook],
    }
    with YoutubeDL(options) as ydl:
        info = ydl.process_ie_result(info, download=True)
    return Path(info["requested_downloads"][0]["filepath"])
