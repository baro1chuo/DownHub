"""Ước tính và hiển thị dung lượng file."""
MB = 1024 * 1024
GB = 1024 * MB


def format_size(size: float) -> str:
    """Dung lượng dễ đọc, cùng cách tính với Windows Explorer."""
    if size >= GB:
        return f"{size / GB:.2f} GB"
    return f"{size / MB:.1f} MB" if size < 100 * MB else f"{size / MB:.0f} MB"


def estimate_mp3_size(kbps: int, duration: int) -> int | None:
    """MP3 nén với tốc độ cố định nên dung lượng chỉ phụ thuộc thời lượng."""
    return kbps * 1000 // 8 * duration if duration else None


def selected_size(selected: dict, duration: int) -> int | None:
    """Tổng dung lượng các phần yt-dlp sẽ tải; None nếu có phần không biết."""
    total = 0
    for part in selected.get("requested_formats") or [selected]:
        size = part.get("filesize") or part.get("filesize_approx")
        if not size and part.get("tbr") and duration:
            size = part["tbr"] * 1000 / 8 * duration
        if not size:
            return None
        total += size
    return round(total)
