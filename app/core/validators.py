"""Kiểm tra và chuẩn hoá link YouTube, Facebook, TikTok."""
import re
from urllib.parse import parse_qs, urlparse

from app.core.errors import AppError

_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
_FACEBOOK_HOSTS = ("facebook.com", "fb.com", "fb.watch")
_TIKTOK_HOSTS = ("tiktok.com",)
_TIKTOK_SHORT_HOSTS = ("vm.tiktok.com", "vt.tiktok.com")
_VIDEO_ID = re.compile(r"[\w-]{11}", re.ASCII)


def _matches(host: str, names: tuple[str, ...]) -> bool:
    return any(host == name or host.endswith(f".{name}") for name in names)


def is_facebook(url: str) -> bool:
    return _matches((urlparse(url).hostname or "").lower(), _FACEBOOK_HOSTS)


def is_tiktok(url: str) -> bool:
    return _matches((urlparse(url).hostname or "").lower(), _TIKTOK_HOSTS)


def _normalize_tiktok(host: str, parts: list[str]) -> str:
    if host in _TIKTOK_SHORT_HOSTS and parts:
        return f"https://{host}/{parts[0]}"
    if len(parts) >= 2 and parts[0] == "t":
        return f"https://www.tiktok.com/t/{parts[1]}"
    if len(parts) >= 3 and parts[0].startswith("@") and parts[1] in ("video", "photo") and parts[2].isdecimal():
        return f"https://www.tiktok.com/{parts[0]}/video/{parts[2]}"
    raise AppError("Link TikTok không trỏ tới video nào. Hãy dán link của từng video.")


def normalize_url(raw: str) -> str:
    """Trả về link video chuẩn, bỏ tham số playlist. Ném AppError nếu không hợp lệ."""
    raw = raw.strip()
    if not raw:
        raise AppError("Bạn chưa nhập link video.")
    try:
        parsed = urlparse(raw if "://" in raw else f"https://{raw}")
        host = (parsed.hostname or "").lower()
    except ValueError:
        raise AppError("Link không hợp lệ.") from None
    parts = [p for p in parsed.path.split("/") if p]

    if _matches(host, _TIKTOK_HOSTS):
        return _normalize_tiktok(host, parts)
    if _matches(host, _FACEBOOK_HOSTS):
        if not parts:
            raise AppError("Link Facebook không trỏ tới video nào. Hãy kiểm tra lại link.")
        return parsed._replace(scheme="https", fragment="").geturl()

    video_id = ""
    if host in ("youtu.be", "www.youtu.be"):
        video_id = parts[0] if parts else ""
    elif host in _HOSTS:
        if parts[:1] == ["watch"]:
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif len(parts) >= 2 and parts[0] in ("shorts", "live", "embed"):
            video_id = parts[1]
        elif parts[:1] == ["playlist"]:
            raise AppError("Đây là link playlist. Hãy dán link của từng video.")
    else:
        raise AppError("App chỉ hỗ trợ link YouTube, Facebook và TikTok.")

    if not _VIDEO_ID.fullmatch(video_id):
        raise AppError("Link YouTube không trỏ tới video nào. Hãy kiểm tra lại link.")
    return f"https://www.youtube.com/watch?v={video_id}"
