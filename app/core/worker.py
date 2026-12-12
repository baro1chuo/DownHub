"""Chạy tác vụ ở luồng nền và gửi sự kiện về giao diện qua hàng đợi."""
import queue
import threading
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.core import downloader
from app.core.errors import AppError, Cancelled, friendly_message
from app.core.models import DownloadRequest, ErrorReport


@dataclass(frozen=True)
class Event:
    kind: str  # "info" | "progress" | "done" | "cancelled" | "error"
    data: Any = None


class Worker:
    """Mỗi lúc chỉ chạy một tác vụ; giao diện tự khoá nút khi đang bận."""

    def __init__(self) -> None:
        self.events: queue.Queue[Event] = queue.Queue()
        self._cancel = threading.Event()

    def fetch_info(self, url: str) -> None:
        self._start(url, lambda: Event("info", downloader.fetch_info(url)))

    def download(self, request: DownloadRequest) -> None:
        def task() -> Event:
            path = downloader.download(
                request, lambda p: self.events.put(Event("progress", p)), self._cancel
            )
            return Event("done", path)

        self._start(request.url, task)

    def cancel(self) -> None:
        self._cancel.set()

    def _start(self, url: str, task: Callable[[], Event]) -> None:
        self._cancel.clear()

        def run() -> None:
            try:
                event = task()
            except Cancelled:
                event = Event("cancelled")
            except Exception as error:  # mọi lỗi đều phải hiện ở tab báo lỗi
                detail = "" if isinstance(error, AppError) else traceback.format_exc()
                event = Event("error", ErrorReport(url, friendly_message(error), detail))
            self.events.put(event)

        threading.Thread(target=run, daemon=True).start()
