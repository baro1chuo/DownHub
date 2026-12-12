"""Lỗi của app và chuyển lỗi kỹ thuật thành thông báo tiếng Việt dễ hiểu."""


class AppError(Exception):
    """Lỗi đã có sẵn thông báo cho người dùng."""


class Cancelled(Exception):
    """Người dùng bấm huỷ."""


# (các từ khoá trong lỗi gốc, thông báo) - xét theo thứ tự
_RULES = [
    (("private video",), "Video này ở chế độ riêng tư."),
    (("not a bot",), "Trang web đang yêu cầu xác minh không phải robot. Hãy thử lại sau hoặc đổi mạng."),
    (("no video found", "logged-in", "registered users", "unsupported url", "cannot parse data"),
     "Không xem được video ở link này. Video có thể đã bị xoá, ở chế độ riêng tư, trong nhóm kín, "
     "cần đăng nhập, hoặc bài đăng chỉ có ảnh."),
    (("ip address is blocked", "video not available, status code"),
     "TikTok không cho xem video này. Video có thể đã bị xoá, ở chế độ riêng tư hoặc bị chặn ở khu vực của bạn."),
    (("confirm your age", "age-restricted"), "Video giới hạn độ tuổi, cần đăng nhập nên không tải được."),
    (("members-only", "join this channel"), "Video chỉ dành cho hội viên của kênh."),
    (("available in your country", "blocked it in your country"), "Video bị chặn ở quốc gia của bạn."),
    (("premieres in", "live event will begin"), "Video chưa được phát sóng."),
    (("requested format is not available",), "Không có chất lượng này cho video. Hãy chọn chất lượng khác."),
    (("ffmpeg not found", "ffmpeg is not installed"),
     "Thiếu FFmpeg. Hãy cài bằng lệnh: winget install Gyan.FFmpeg rồi mở lại app."),
    (("no space left",), "Ổ đĩa đã hết dung lượng."),
    (("permission denied", "access is denied"), "Không ghi được vào thư mục đã chọn. Hãy chọn thư mục khác."),
    (("getaddrinfo", "failed to resolve", "timed out", "connection refused", "connection reset",
      "network is unreachable"), "Lỗi kết nối mạng. Hãy kiểm tra Internet rồi thử lại."),
    (("http error 429",), "Trang web đang giới hạn vì có quá nhiều yêu cầu. Hãy thử lại sau."),
    (("http error 403",), "Trang web từ chối cho tải (403). Hãy thử lại, nếu vẫn lỗi thì cập nhật yt-dlp."),
    (("video unavailable", "video is unavailable", "video is not available", "has been removed", "http error 404"),
     "Video không tồn tại hoặc đã bị xoá."),
]


def friendly_message(error: Exception) -> str:
    if isinstance(error, AppError):
        return str(error)
    text = str(error).lower()
    for keywords, message in _RULES:
        if any(keyword in text for keyword in keywords):
            return message
    return "Có lỗi không xác định. Xem chi tiết kỹ thuật bên dưới."
