"""Chạy: .venv\\Scripts\\python -m unittest discover tests -t ."""
import unittest

from app.core.downloader import _resolution, _video_formats, _video_selector
from app.core.facebook import clean_title
from app.core.errors import AppError, friendly_message
from app.core.sizes import estimate_mp3_size, format_size, selected_size
from app.core.thumbnail import candidate_urls
from app.core.tiktok import clean_formats
from app.core.validators import is_facebook, is_tiktok, normalize_url

ID = "jNQXAC9IVRw"
CANONICAL = f"https://www.youtube.com/watch?v={ID}"


class ValidatorTest(unittest.TestCase):
    def test_accepts_every_link_style(self):
        for url in (
            CANONICAL,
            f"  youtube.com/watch?v={ID}&list=PL123&t=4s ",
            f"https://youtu.be/{ID}?si=abc",
            f"https://m.youtube.com/shorts/{ID}",
            f"https://music.youtube.com/watch?v={ID}",
            f"https://www.youtube.com/live/{ID}",
        ):
            with self.subTest(url):
                self.assertEqual(normalize_url(url), CANONICAL)

    def test_accepts_facebook_links(self):
        for url in ("https://www.facebook.com/share/v/19ifTVMb6V/", "https://fb.watch/nmacn41QAw",
                    "https://m.facebook.com/watch/?v=647537299265662", "https://web.facebook.com/reel/1"):
            with self.subTest(url):
                self.assertEqual(normalize_url(url), url)
                self.assertTrue(is_facebook(url))
        self.assertFalse(is_facebook(CANONICAL))

    def test_accepts_tiktok_links(self):
        video = "https://www.tiktok.com/@a.b/video/7047596209028074758"
        for url, expected in (
            (video + "?is_from_webapp=1&sender_device=pc", video),
            ("https://m.tiktok.com/@a.b/photo/7047596209028074758", video),
            ("https://vt.tiktok.com/ZSe4FqkKd/", "https://vt.tiktok.com/ZSe4FqkKd"),
            ("https://www.tiktok.com/t/ZTRC5xgJp/", "https://www.tiktok.com/t/ZTRC5xgJp"),
        ):
            with self.subTest(url):
                self.assertEqual(normalize_url(url), expected)
                self.assertTrue(is_tiktok(expected))

    def test_rejects_bad_links(self):
        for url in ("", "abc", "https://vimeo.com/1", f"https://youtube.com.evil.com/watch?v={ID}",
                    "https://youtube.com/@kenh", "https://youtube.com/watch?v=ngan",
                    "https://youtube.com/playlist?list=PL1", "http://[sai", "https://facebook.com/", "https://www.tiktok.com/@a.b",
                    "https://notfacebook.com/reel/1", "https://facebook.com.evil.com/reel/1"):
            with self.subTest(url), self.assertRaises(AppError):
                normalize_url(url)


class ErrorTest(unittest.TestCase):
    def test_messages(self):
        self.assertIn("riêng tư", friendly_message(Exception("ERROR: Private video. Sign in")))
        self.assertIn("không tồn tại", friendly_message(Exception("This video is unavailable")))
        self.assertIn("mạng", friendly_message(Exception("getaddrinfo failed")))
        self.assertIn("không xác định", friendly_message(Exception("???")))


class TikTokFormatsTest(unittest.TestCase):
    CLEAN = {"format_id": "h264_540p", "vcodec": "h264", "acodec": "aac"}
    MARKED = {"format_id": "download", "vcodec": "h264", "format_note": "Untested, watermarked"}
    MUSIC = {"format_id": "audio", "vcodec": "none", "acodec": "mp3"}

    def test_keeps_only_clean_video(self):
        self.assertEqual(clean_formats([self.MUSIC, self.MARKED, self.CLEAN]), [self.CLEAN])
        self.assertEqual(clean_formats([self.MUSIC]), [self.MUSIC])

    def test_never_falls_back_to_watermark(self):
        with self.assertRaises(AppError):
            clean_formats([self.MUSIC, self.MARKED])


class SizeTest(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_size(1.5 * 1024**2), "1.5 MB")
        self.assertEqual(format_size(313 * 1024**2), "313 MB")
        self.assertEqual(format_size(2 * 1024**3), "2.00 GB")

    def test_estimates(self):
        self.assertEqual(estimate_mp3_size(192, 10), 240_000)
        self.assertIsNone(estimate_mp3_size(192, 0))
        parts = {"requested_formats": [{"filesize": 100}, {"filesize_approx": 50}]}
        self.assertEqual(selected_size(parts, 10), 150)
        self.assertEqual(selected_size({"tbr": 8}, 10), 10_000)
        self.assertIsNone(selected_size({"requested_formats": [{"filesize": 100}, {}]}, 10))


class ThumbnailTest(unittest.TestCase):
    def test_best_first_without_duplicates(self):
        info = {"thumbnail": "b", "thumbnails": [{"url": "a"}, {"url": "b"}, {"id": "0"}]}
        self.assertEqual(candidate_urls(info), ["b", "a"])
        self.assertEqual(candidate_urls({}), [])


class FacebookTitleTest(unittest.TestCase):
    def test_removes_stats_only(self):
        self.assertEqual(clean_title("8.4K views · 222 reactions | Xin chào | Kênh A"), "Xin chào | Kênh A")
        self.assertEqual(clean_title("Xin chào | Kênh A"), "Xin chào | Kênh A")


class ResolutionTest(unittest.TestCase):
    def test_vertical_video_uses_short_side(self):
        self.assertEqual(_resolution({"vcodec": "avc1", "width": 1080, "height": 1920}), 1080)
        self.assertIsNone(_resolution({"vcodec": "none"}))


class SelectorTest(unittest.TestCase):
    SD = {"format_id": "sd", "vcodec": "h264", "acodec": "aac", "width": 640, "height": 360}
    HD = {"format_id": "hd", "vcodec": "vp9", "acodec": "aac", "width": 1920, "height": 1080}
    DASH = {"format_id": "v", "vcodec": "av01", "acodec": "none", "width": 1280, "height": 720}
    AUDIO = {"format_id": "a", "vcodec": "none", "acodec": "mp4a"}

    def test_prefers_h264_only_at_best_matching_quality(self):
        formats = [self.SD, self.HD, self.DASH, self.AUDIO]
        self.assertEqual(_video_selector(formats, 480), "sd")
        self.assertEqual(_video_selector(formats, 144), "sd")
        self.assertIn("bestvideo", _video_selector(formats, 720))
        self.assertIn("bestvideo", _video_selector([], 720))

    def test_hides_video_only_when_no_separate_audio(self):
        self.assertEqual(_video_formats([self.SD, self.DASH]), [self.SD])
        self.assertEqual(_video_formats([self.DASH]), [self.DASH])


if __name__ == "__main__":
    unittest.main()
