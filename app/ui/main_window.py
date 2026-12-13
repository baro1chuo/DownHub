"""Cửa sổ chính: ghép các tab và chuyển sự kiện từ luồng nền vào giao diện."""
import queue

import customtkinter as ctk

from app import config
from app.core.models import ErrorReport
from app.core.worker import Event, Worker
from app.ui import theme
from app.ui.download_tab import DownloadTab
from app.ui.error_tab import ErrorTab

TAB_DOWNLOAD = "Tải xuống"
TAB_ERROR = "Báo lỗi"
POLL_MS = 100
WIDTH, HEIGHT = 660, 670
TITLE_BAR = 32


class MainWindow(ctk.CTk):
    def __init__(self) -> None:
        super().__init__(fg_color=theme.WINDOW)
        config.add_local_tools_to_path()
        self.title(config.APP_NAME)
        self.iconbitmap(config.ICON_FILE)
        self._center()
        self.minsize(620, 650)

        self._worker = Worker()
        self._tabs = ctk.CTkTabview(
            self, fg_color="transparent", text_color=theme.TEXT,
            segmented_button_fg_color=theme.NEUTRAL,
            segmented_button_unselected_color=theme.NEUTRAL,
            segmented_button_unselected_hover_color=theme.NEUTRAL_HOVER,
            segmented_button_selected_color=theme.CARD,
            segmented_button_selected_hover_color=theme.CARD)
        self._tabs.pack(fill="both", expand=True, padx=16, pady=(8, 16))
        self._download_tab = DownloadTab(self._tabs.add(TAB_DOWNLOAD), self._worker, self._report_error)
        self._download_tab.pack(fill="both", expand=True)
        self._error_tab = ErrorTab(self._tabs.add(TAB_ERROR))
        self._error_tab.pack(fill="both", expand=True)

        self.after(POLL_MS, self._poll)

    def _center(self) -> None:
        """Mở cửa sổ ở giữa màn hình chính."""
        # CustomTkinter tự nhân tỉ lệ màn hình cho kích thước nhưng không nhân cho toạ độ
        scale = ctk.ScalingTracker.get_window_scaling(self)
        x = (self.winfo_screenwidth() - WIDTH * scale) / 2
        y = (self.winfo_screenheight() - (HEIGHT + TITLE_BAR) * scale) / 2
        self.geometry(f"{WIDTH}x{HEIGHT}+{max(0, round(x))}+{max(0, round(y))}")

    def _report_error(self, report: ErrorReport) -> None:
        self._download_tab.show_failed()
        self._error_tab.add(report)
        self._tabs.set(TAB_ERROR)

    def _poll(self) -> None:
        try:
            while True:
                self._handle(self._worker.events.get_nowait())
        except queue.Empty:
            pass
        self.after(POLL_MS, self._poll)

    def _handle(self, event: Event) -> None:
        match event.kind:
            case "info":
                self._download_tab.show_info(event.data)
            case "progress":
                self._download_tab.show_progress(event.data)
            case "done":
                self._download_tab.show_done(event.data)
            case "cancelled":
                self._download_tab.show_cancelled()
            case "error":
                self._report_error(event.data)
