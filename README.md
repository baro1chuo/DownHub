# DownHub

App Windows tải video và âm thanh từ YouTube, Facebook và TikTok bằng đường link.

## Tính năng

- Dán link là tự kiểm tra, hiện thumbnail, tiêu đề, thời lượng và dung lượng ước tính
- Tải video (MP4) hoặc âm thanh (MP3)
- Chọn chất lượng: hiện đúng các mức video đó có; MP3 từ 128 đến 320 kbps
- TikTok: chỉ lấy bản không có watermark
- Thanh tiến độ, nút huỷ, nhớ thư mục lưu
- Tab **Báo lỗi** ghi lý do bằng tiếng Việt, kèm chi tiết kỹ thuật

Chỉ tải được nội dung công khai, từng video một (chưa hỗ trợ playlist hay video cần đăng nhập).

## Chạy từ mã nguồn

Cần Windows 64-bit, [Python](https://www.python.org/) 3.11 trở lên, [FFmpeg](https://ffmpeg.org/) và [Node.js](https://nodejs.org/) (có trong PATH).

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Đóng gói thành .exe

```powershell
.\build.bat
```

Kết quả là `dist\DownHub.zip`, đã kèm FFmpeg và Node nên máy khác giải nén là chạy được. Khi một trang web thay đổi làm app không tải được, chạy lại lệnh này để cập nhật yt-dlp.

## Chạy test

```powershell
.venv\Scripts\python -m unittest discover tests -t .
```

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `main.py` | Điểm khởi chạy |
| `app/config.py` | Hằng số, thư mục lưu |
| `app/core/` | Kiểm tra link, tải video, xử lý lỗi, phần riêng của từng trang |
| `app/ui/` | Cửa sổ, tab tải xuống, tab báo lỗi |
| `tests/` | Unit test |

## Lưu ý

Chỉ tải nội dung của bạn hoặc nội dung bạn được phép tải.

Dùng [yt-dlp](https://github.com/yt-dlp/yt-dlp), [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) và [FFmpeg](https://ffmpeg.org/).
