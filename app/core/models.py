"""Kiểu dữ liệu dùng chung giữa phần tải và giao diện."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path

from PIL import Image


class MediaType(Enum):
    VIDEO = "mp4"
    AUDIO = "mp3"


@dataclass(frozen=True)
class VideoInfo:
    title: str
    channel: str
    duration: int
    resolutions: list[int]
    video_sizes: dict[int, int] = field(default_factory=dict)  # độ phân giải -> số byte ước tính
    thumbnail: Image.Image | None = None


@dataclass(frozen=True)
class DownloadRequest:
    url: str
    media: MediaType
    quality: int  # độ phân giải (p) với video, kbps với audio
    save_dir: Path


@dataclass(frozen=True)
class Progress:
    percent: float | None  # 0..1, None = chưa biết dung lượng
    text: str


@dataclass(frozen=True)
class ErrorReport:
    url: str
    message: str
    detail: str
    time: datetime = field(default_factory=datetime.now)
