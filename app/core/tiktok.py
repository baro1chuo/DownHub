"""Phần riêng của TikTok: chỉ giữ các bản không có watermark."""
from app.core.errors import AppError


def clean_formats(formats: list[dict]) -> list[dict]:
    """Bỏ bản có watermark và bỏ track nhạc nền tách riêng.

    Track `audio` của TikTok là bài nhạc gốc, không phải tiếng của video, nên MP3
    phải tách từ video. Bài đăng dạng ảnh không có video thì vẫn giữ track nhạc.
    """
    videos = [fmt for fmt in formats if fmt.get("vcodec") != "none"]
    if not videos:
        return formats
    clean = [fmt for fmt in videos if not _is_watermarked(fmt)]
    if not clean:
        raise AppError("TikTok chỉ cung cấp bản có watermark cho video này nên app không tải.")
    return clean


def _is_watermarked(fmt: dict) -> bool:
    return fmt.get("format_id") == "download" or "watermarked" in (fmt.get("format_note") or "").lower()
