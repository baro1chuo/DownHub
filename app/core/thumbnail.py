"""Tải ảnh thumbnail của video. Không có ảnh thì trả về None, không làm hỏng việc tải video."""
import io

from PIL import Image
from yt_dlp import YoutubeDL
from yt_dlp.networking import Request

MAX_BYTES = 10 * 1024 * 1024
MAX_TRIES = 3
TIMEOUT = 5
MAX_SIZE = (640, 640)


def candidate_urls(info: dict) -> list[str]:
    """Các link ảnh, tốt nhất đứng trước. YouTube có thể liệt kê cả ảnh không tồn tại."""
    urls = [info.get("thumbnail")]
    urls += [item.get("url") for item in reversed(info.get("thumbnails") or [])]
    return list(dict.fromkeys(url for url in urls if url))[:MAX_TRIES]


def fetch_thumbnail(ydl: YoutubeDL, info: dict) -> Image.Image | None:
    for url in candidate_urls(info):
        try:
            with ydl.urlopen(Request(url, extensions={"timeout": TIMEOUT})) as response:
                image = Image.open(io.BytesIO(response.read(MAX_BYTES)))
            image = image.convert("RGB")
            image.thumbnail(MAX_SIZE)
            return image
        except Exception:  # ảnh chỉ để xem trước: lỗi nào cũng bỏ qua và thử ảnh kế tiếp
            continue
    return None
