"""Tab tải xuống: nhập link, chọn định dạng, chất lượng và thư mục."""
import os
import subprocess
import textwrap
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from app import config
from app.core.errors import AppError
from app.core.models import DownloadRequest, ErrorReport, MediaType, Progress, VideoInfo
from app.core.sizes import estimate_mp3_size, format_size
from app.core.validators import normalize_url
from app.core.worker import Worker
from app.ui import theme

VIDEO_LABEL = "Video (MP4)"
AUDIO_LABEL = "Âm thanh (MP3)"
THUMBNAIL_BOX = (178, 100)
PASTE_MIN_CHARS = 8  # link dài thêm từng này ký tự trong một lần nghĩa là dán, không phải gõ
AUTO_CHECK_MS = 150
UNITS = {MediaType.VIDEO: "p", MediaType.AUDIO: " kbps"}


class DownloadTab(ctk.CTkFrame):
    def __init__(self, master, worker: Worker, on_error: Callable[[ErrorReport], None]) -> None:
        super().__init__(master, fg_color="transparent")
        self._worker = worker
        self._on_error = on_error
        self._save_dir = config.load_save_dir()
        self._last_file: Path | None = None
        self._busy = False
        self._cancelling = False
        self._url_length = 0
        self._auto_check: str | None = None  # lịch tự kiểm tra sau khi dán
        self._video: VideoInfo | None = None  # video đang hiện trong thẻ thông tin
        self._has_info = False  # danh sách chất lượng đang hiện là của link hiện tại
        self._qualities = {
            MediaType.VIDEO: config.VIDEO_QUALITIES,
            MediaType.AUDIO: config.AUDIO_QUALITIES,
        }
        self._wanted = {MediaType.VIDEO: 1080, MediaType.AUDIO: 192}
        self.grid_columnconfigure(0, weight=1)
        self._build()
        self._show_qualities()

    # ---------- Dựng giao diện ----------
    def _build(self) -> None:
        self._label("Link YouTube, Facebook hoặc TikTok", 0)
        row = self._row(1)
        self._url = tk.StringVar()
        self._url.trace_add("write", self._url_changed)
        self._entry = ctk.CTkEntry(row, textvariable=self._url, height=40, font=theme.BODY)
        self._entry.grid(row=0, column=0, sticky="ew")
        self._entry.bind("<Return>", lambda _: self._check())
        self._paste_btn = ctk.CTkButton(
            row, text="Dán", width=64, height=40, command=self._paste, **theme.SECONDARY_BUTTON)
        self._paste_btn.grid(row=0, column=1, padx=8)
        self._check_btn = ctk.CTkButton(
            row, text="Kiểm tra", width=96, height=40, command=self._check, **theme.SECONDARY_BUTTON)
        self._check_btn.grid(row=0, column=2)

        # Thẻ thông tin video, chỉ hiện sau khi kiểm tra link
        self._card = ctk.CTkFrame(self, fg_color=theme.CARD, corner_radius=6)
        self._card.grid_columnconfigure(1, weight=1)
        self._thumbnail: ctk.CTkLabel | None = None
        self._info = ctk.CTkLabel(
            self._card, text="", font=theme.BODY, text_color=theme.TEXT, anchor="w", justify="left", wraplength=360)
        self._info.grid(row=0, column=1, sticky="sew", padx=12, pady=(10, 0))
        self._size = ctk.CTkLabel(
            self._card, text="", font=theme.BODY, text_color=theme.MUTED, anchor="w", justify="left")
        self._size.grid(row=1, column=1, sticky="new", padx=12, pady=(0, 10))

        self._label("Định dạng và chất lượng", 3)
        row = self._row(4)
        self._format = ctk.CTkSegmentedButton(
            row, values=[VIDEO_LABEL, AUDIO_LABEL], height=40, font=theme.BODY, text_color=theme.TEXT,
            fg_color=theme.NEUTRAL, unselected_color=theme.NEUTRAL, unselected_hover_color=theme.NEUTRAL_HOVER,
            selected_color=theme.CARD, selected_hover_color=theme.CARD,
            command=lambda _: self._show_qualities())
        self._format.set(VIDEO_LABEL)
        self._format.grid(row=0, column=0, sticky="ew")
        self._quality = ctk.CTkOptionMenu(
            row, width=170, height=40, font=theme.BODY, dropdown_font=theme.BODY, text_color=theme.TEXT,
            fg_color=theme.NEUTRAL, button_color=theme.NEUTRAL, button_hover_color=theme.NEUTRAL_HOVER,
            command=self._quality_picked)
        self._quality.grid(row=0, column=1, padx=(8, 0))

        self._label("Lưu vào", 5)
        row = self._row(6)
        self._dir_label = ctk.CTkLabel(
            row, text=str(self._save_dir), font=theme.BODY, anchor="w", height=40,
            fg_color=theme.CARD, corner_radius=6, padx=10, width=100)
        self._dir_label.grid(row=0, column=0, sticky="ew")
        self._dir_btn = ctk.CTkButton(
            row, text="Đổi thư mục", width=110, height=40, command=self._pick_dir, **theme.SECONDARY_BUTTON)
        self._dir_btn.grid(row=0, column=1, padx=(8, 0))

        row = self._row(7, pady=(22, 0))
        self._download_btn = ctk.CTkButton(
            row, text="Tải xuống", height=46, command=self._download, **theme.PRIMARY_BUTTON)
        self._download_btn.grid(row=0, column=0, sticky="ew")
        self._cancel_btn = ctk.CTkButton(
            row, text="Huỷ", width=90, height=46, state="disabled", command=self._cancel, **theme.SECONDARY_BUTTON)
        self._cancel_btn.grid(row=0, column=1, padx=(8, 0))

        self._bar = ctk.CTkProgressBar(self, progress_color=theme.ACCENT, fg_color=theme.NEUTRAL)
        self._bar.set(0)
        self._bar.grid(row=8, column=0, sticky="ew", padx=8, pady=(18, 4))
        self._status = ctk.CTkLabel(
            self, text="Sẵn sàng", font=theme.BODY, text_color=theme.MUTED, anchor="w",
            justify="left", wraplength=580)
        self._status.grid(row=9, column=0, sticky="ew", padx=8)
        self._open_btn = ctk.CTkButton(
            self, text="Mở thư mục chứa file", height=36, command=self._open_folder, **theme.SECONDARY_BUTTON)

        self._inputs = [self._entry, self._paste_btn, self._check_btn, self._format,
                        self._quality, self._dir_btn, self._download_btn]

    def _label(self, text: str, row: int) -> None:
        ctk.CTkLabel(self, text=text, font=theme.BOLD, anchor="w").grid(
            row=row, column=0, sticky="ew", padx=8, pady=(10, 2))

    def _row(self, row: int, pady=0) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", padx=8, pady=pady)
        frame.grid_columnconfigure(0, weight=1)
        return frame

    # ---------- Trạng thái ----------
    @property
    def _media(self) -> MediaType:
        return MediaType.VIDEO if self._format.get() == VIDEO_LABEL else MediaType.AUDIO

    def _show_qualities(self) -> None:
        options = self._qualities[self._media]
        unit = UNITS[self._media]
        # Giữ lựa chọn cũ nếu có, không thì lấy mức cao nhất không vượt quá nó
        wanted = self._wanted[self._media]
        current = next((q for q in options if q <= wanted), options[-1])
        self._quality.configure(values=[f"{q}{unit}" for q in options])
        self._quality.set(f"{current}{unit}")
        self._show_size()

    def _selected_quality(self) -> int:
        return int(self._quality.get().removesuffix(UNITS[self._media]))

    def _quality_picked(self, _value: str) -> None:
        self._wanted[self._media] = self._selected_quality()
        self._show_size()

    def _show_size(self) -> None:
        """Dung lượng ước tính của định dạng và chất lượng đang chọn."""
        if not self._video:
            return
        quality = self._selected_quality()
        if self._media is MediaType.VIDEO:
            size = self._video.video_sizes.get(quality)
        else:
            size = estimate_mp3_size(quality, self._video.duration)
        self._size.configure(text=f"Dung lượng: khoảng {format_size(size)}" if size else "Dung lượng: chưa rõ")

    def _show_card(self, info: VideoInfo) -> None:
        self._hide_card()
        self._video = info
        minutes, seconds = divmod(info.duration, 60)
        title = textwrap.shorten(info.title, 120, placeholder="...")
        self._info.configure(text=f"{title}\n{info.channel}  ·  {minutes}:{seconds:02d}")
        if info.thumbnail:
            width, height = info.thumbnail.size
            scale = min(THUMBNAIL_BOX[0] / width, THUMBNAIL_BOX[1] / height)
            size = (max(1, round(width * scale)), max(1, round(height * scale)))
            image = ctk.CTkImage(info.thumbnail, size=size)
            self._thumbnail = ctk.CTkLabel(self._card, text="", image=image)
            self._thumbnail.grid(row=0, column=0, rowspan=2, padx=(10, 0), pady=10)
        self._card.grid(row=2, column=0, sticky="ew", padx=8, pady=(10, 0))

    def _hide_card(self) -> None:
        self._video = None
        self._card.grid_forget()
        if self._thumbnail:
            self._thumbnail.destroy()
            self._thumbnail = None

    def _cancel_auto_check(self) -> None:
        if self._auto_check:
            self.after_cancel(self._auto_check)
            self._auto_check = None

    def _url_changed(self, *_args) -> None:
        length = len(self._url.get())
        pasted = length - self._url_length >= PASTE_MIN_CHARS
        self._url_length = length
        self._cancel_auto_check()
        if pasted:
            self._auto_check = self.after(AUTO_CHECK_MS, self._check)
        if self._has_info:  # link đã đổi: danh sách chất lượng cũ không còn đúng
            self._has_info = False
            self._hide_card()
            self._qualities[MediaType.VIDEO] = config.VIDEO_QUALITIES
            self._show_qualities()

    def _begin(self, status: str, cancellable: bool) -> None:
        self._busy = True
        self._cancelling = False
        self._cancel_auto_check()
        self._open_btn.grid_forget()
        for widget in self._inputs:
            widget.configure(state="disabled")
        self._cancel_btn.configure(state="normal" if cancellable else "disabled")
        self._set_bar(None)
        self._set_status(status)

    def _finish(self, status: str, color=theme.MUTED, percent: float = 0) -> None:
        self._busy = False
        for widget in self._inputs:
            widget.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._set_bar(percent)
        self._set_status(status, color)

    def _set_status(self, text: str, color=theme.MUTED) -> None:
        self._status.configure(text=text, text_color=color)

    def _set_bar(self, percent: float | None) -> None:
        """None = chạy liên tục vì chưa biết tiến độ."""
        if percent is None:
            if self._bar.cget("mode") != "indeterminate":
                self._bar.configure(mode="indeterminate")
                self._bar.start()
        else:
            if self._bar.cget("mode") != "determinate":
                self._bar.stop()
                self._bar.configure(mode="determinate")
            self._bar.set(percent)

    # ---------- Thao tác người dùng ----------
    def _valid_url(self) -> str | None:
        try:
            return normalize_url(self._url.get())
        except AppError as error:
            self._on_error(ErrorReport(self._url.get().strip(), str(error), ""))
            return None

    def _paste(self) -> None:
        try:
            self._url.set(self.clipboard_get().strip())
        except tk.TclError:
            return  # clipboard trống hoặc không phải chữ
        self._check()

    def _check(self) -> None:
        self._cancel_auto_check()
        if not self._busy and (url := self._valid_url()):
            self._begin("Đang lấy thông tin video...", cancellable=False)
            self._worker.fetch_info(url)

    def _download(self) -> None:
        if not self._busy and (url := self._valid_url()):
            request = DownloadRequest(url, self._media, self._selected_quality(), self._save_dir)
            self._begin("Đang chuẩn bị tải...", cancellable=True)
            self._worker.download(request)

    def _cancel(self) -> None:
        self._cancelling = True
        self._cancel_btn.configure(state="disabled")
        self._set_status("Đang huỷ...")
        self._worker.cancel()

    def _pick_dir(self) -> None:
        if chosen := filedialog.askdirectory(initialdir=self._save_dir, title="Chọn thư mục lưu"):
            self._save_dir = Path(chosen)
            self._dir_label.configure(text=str(self._save_dir))
            config.store_save_dir(self._save_dir)

    def _open_folder(self) -> None:
        if self._last_file and self._last_file.exists():
            subprocess.Popen(f'explorer /select,"{self._last_file}"')
        else:
            os.startfile(self._save_dir)

    # ---------- Sự kiện từ luồng nền ----------
    def show_info(self, info: VideoInfo) -> None:
        self._finish("Đã lấy thông tin. Chọn chất lượng rồi bấm Tải xuống.")
        self._has_info = True
        self._show_card(info)
        if info.resolutions:
            self._qualities[MediaType.VIDEO] = info.resolutions
        self._show_qualities()

    def show_progress(self, progress: Progress) -> None:
        if not self._cancelling:
            self._set_bar(progress.percent)
            self._set_status(progress.text)

    def show_done(self, path: Path) -> None:
        self._last_file = path
        self._finish(f"Đã tải xong ({format_size(path.stat().st_size)}): {path.name}", theme.SUCCESS, percent=1)
        self._open_btn.grid(row=10, column=0, sticky="w", padx=8, pady=(10, 0))

    def show_cancelled(self) -> None:
        self._finish("Đã huỷ. Bấm Tải xuống để tải lại.")

    def show_failed(self) -> None:
        self._finish("Không thành công. Xem tab Báo lỗi.", theme.ERROR)
