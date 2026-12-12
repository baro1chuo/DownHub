"""Màu và font dùng chung. Mỗi màu là cặp (giao diện sáng, giao diện tối)."""
ACCENT = ("#C4302B", "#D13A34")
ACCENT_HOVER = ("#A32622", "#B02E29")
MUTED = ("#5F6368", "#A3A7AD")
CARD = ("#FFFFFF", "#26282B")
WINDOW = ("#F1F2F4", "#1B1C1E")
NEUTRAL = ("#E2E4E8", "#3A3D41")
NEUTRAL_HOVER = ("#D2D5DA", "#484B50")
TEXT = ("#1B1C1E", "#F1F2F4")
SUCCESS = ("#1B7F3B", "#5CCB7E")
ERROR = ("#B3261E", "#FF8A80")

FAMILY = "Segoe UI"
BODY = (FAMILY, 14)
SMALL = (FAMILY, 12)
BOLD = (FAMILY, 14, "bold")

PRIMARY_BUTTON = {"fg_color": ACCENT, "hover_color": ACCENT_HOVER, "text_color": "#FFFFFF", "font": BOLD}
SECONDARY_BUTTON = {"fg_color": NEUTRAL, "hover_color": NEUTRAL_HOVER, "text_color": TEXT, "font": BODY}
