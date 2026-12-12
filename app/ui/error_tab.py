"""Tab báo lỗi: hiện lỗi mới nhất lên đầu, kèm chi tiết kỹ thuật."""
import customtkinter as ctk

from app.core.models import ErrorReport
from app.ui import theme


class ErrorTab(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        self._reports: list[ErrorReport] = []
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._headline = ctk.CTkLabel(self, font=theme.BOLD, anchor="w", justify="left", wraplength=560)
        self._headline.grid(row=0, column=0, columnspan=3, sticky="ew", padx=8, pady=8)
        self._box = ctk.CTkTextbox(self, font=theme.BODY, fg_color=theme.CARD, wrap="word")
        self._box.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=8)
        self._copy = ctk.CTkButton(self, text="Sao chép lỗi", command=self._copy_all, **theme.SECONDARY_BUTTON)
        self._copy.grid(row=2, column=1, padx=8, pady=12)
        self._clear = ctk.CTkButton(self, text="Xoá danh sách", command=self._clear_all, **theme.SECONDARY_BUTTON)
        self._clear.grid(row=2, column=2, padx=(0, 8), pady=12)
        self._render()

    def add(self, report: ErrorReport) -> None:
        self._reports.insert(0, report)
        self._render()

    def _as_text(self) -> str:
        blocks = []
        for report in self._reports:
            lines = [f"[{report.time:%H:%M:%S}] {report.message}"]
            if report.url:
                lines.append(f"Link: {report.url}")
            if report.detail:
                lines.append(f"Chi tiết kỹ thuật:\n{report.detail.strip()}")
            blocks.append("\n".join(lines))
        return f"\n\n{'─' * 40}\n\n".join(blocks)

    def _render(self) -> None:
        has_errors = bool(self._reports)
        self._headline.configure(
            text=self._reports[0].message if has_errors else "Chưa có lỗi nào.",
            text_color=theme.ERROR if has_errors else theme.MUTED,
        )
        self._box.configure(state="normal")
        self._box.delete("1.0", "end")
        self._box.insert("1.0", self._as_text())
        self._box.configure(state="disabled")
        for button in (self._copy, self._clear):
            button.configure(state="normal" if has_errors else "disabled")

    def _copy_all(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self._as_text())

    def _clear_all(self) -> None:
        self._reports.clear()
        self._render()
