from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import startup
from PIL import Image


class StartupTests(unittest.TestCase):
    def splash(self, window=True):
        splash = startup.StartupSplash.__new__(startup.StartupSplash)
        splash.root = Mock()
        splash.root.after.return_value = "timer1"
        splash.window = Mock() if window else None
        splash.minimum, splash.started = 2.0, 10.0
        splash.timer, splash.closed = None, False
        return splash

    def test_remaining_time(self):
        self.assertEqual(startup.remaining_ms(10, 10), 2000)
        self.assertEqual(startup.remaining_ms(10, 11), 1000)
        self.assertEqual(startup.remaining_ms(10, 12), 0)
        self.assertEqual(startup.remaining_ms(10, 15), 0)
        self.assertEqual(startup.remaining_ms(10, 11.9995), 1)

    def test_fast_ready_waits_and_reveals_after_destroy(self):
        splash = self.splash()
        window = splash.window
        reveal = Mock(side_effect=lambda: self.assertTrue(splash.closed))
        with patch.object(startup.time, "monotonic", return_value=11):
            splash.ready(reveal)
            splash.ready(reveal)
        splash.root.after.assert_called_once()
        delay, callback = splash.root.after.call_args.args
        self.assertEqual(delay, 1000)
        reveal.assert_not_called()
        window.destroy.assert_not_called()
        callback()
        window.destroy.assert_called_once()
        reveal.assert_called_once()

    def test_slow_ready_does_not_add_two_more_seconds(self):
        splash = self.splash()
        # Nothing schedules a reveal until initialization calls ready().
        splash.root.after.assert_not_called()
        with patch.object(startup.time, "monotonic", return_value=15):
            splash.ready(Mock())
        self.assertEqual(splash.root.after.call_args.args[0], 0)

    def test_close_cancels_pending_reveal_and_is_idempotent(self):
        splash = self.splash()
        window = splash.window
        with patch.object(startup.time, "monotonic", return_value=10):
            splash.ready(Mock())
        splash.close()
        splash.close()
        splash.root.after_cancel.assert_called_once_with("timer1")
        window.destroy.assert_called_once()

    def test_missing_image_skips_delay(self):
        splash = self.splash(False)
        splash.ready(Mock())
        self.assertEqual(splash.root.after.call_args.args[0], 0)

    def test_missing_asset_constructor_is_safe(self):
        root = Mock()
        with patch.object(startup, "resource_path", return_value=ROOT / "no-such-image.png"):
            splash = startup.StartupSplash(root)
        self.assertIsNone(splash.window)
        splash.ready(Mock())
        self.assertEqual(root.after.call_args.args[0], 0)

    def test_pixel_alpha_and_channel_order(self):
        image = Image.new("RGBA", (3, 1))
        image.putdata([(200, 100, 50, 128), (255, 20, 10, 0), (10, 20, 30, 255)])
        self.assertEqual(startup.premultiplied_bgra(image),
                         bytes([25, 50, 100, 128, 0, 0, 0, 0, 30, 20, 10, 255]))

    def test_fit_preserves_aspect_and_screen_bounds(self):
        for screen in [(1920, 1080), (800, 600), (3840, 2160)]:
            width, height = startup.fitted_size((1728, 1152), screen)
            self.assertLessEqual(width, min(900, screen[0] * .75))
            self.assertLessEqual(height, screen[1] * .75)
            self.assertAlmostEqual(width / height, 1.5, delta=.01)

    def test_bundled_assets(self):
        for filename in ("SoulEdit.ico", "SoulEdit_Splash.png"):
            path = ROOT / "assets" / filename
            with Image.open(path) as image:
                self.assertEqual(image.convert("RGBA").getchannel("A").getextrema(), (0, 255))
                if filename.endswith("ico"):
                    self.assertTrue({(16, 16), (32, 32), (48, 48), (256, 256)} <= image.info["sizes"])

    def test_frozen_asset_path(self):
        with patch.object(sys, "_MEIPASS", str(ROOT / "bundle"), create=True):
            self.assertEqual(startup.resource_path("assets/SoulEdit.ico"), ROOT / "bundle/assets/SoulEdit.ico")

    def test_initialization_success_and_error_cleanup(self):
        app_class = runpy.run_path(str(ROOT / "SoulmaskBaseConverter.pyw"))["App"]
        app = Mock()
        app_class._start(app)
        app._initialize.assert_called_once()
        app.splash.ready.assert_called_once_with(app.deiconify)
        app = Mock()
        app._initialize.side_effect = ValueError("catalog invalid")
        with patch("tkinter.messagebox.showerror") as error:
            app_class._start(app)
        app.splash.ready.assert_not_called()
        app.splash.close.assert_called_once()
        app.destroy.assert_called_once()
        error.assert_called_once()

    def test_app_close_hides_first_and_destroys_even_if_cleanup_fails(self):
        app_class = runpy.run_path(str(ROOT / "SoulmaskBaseConverter.pyw"))["App"]
        app = Mock()
        app.storage_editor.can_discard.return_value = True
        app.storage_editor.shutdown.side_effect = RuntimeError("thumbnail cleanup failed")
        app_class._close(app)
        app.withdraw.assert_called_once()
        app.update_idletasks.assert_called_once()
        app.splash.close.assert_called_once()
        app.quit.assert_called_once()
        app.destroy.assert_called_once()

    def test_app_close_stays_open_when_edits_are_not_discarded(self):
        app_class = runpy.run_path(str(ROOT / "SoulmaskBaseConverter.pyw"))["App"]
        app = Mock()
        app.storage_editor.can_discard.return_value = False
        app_class._close(app)
        app.withdraw.assert_not_called()
        app.quit.assert_not_called()
        app.destroy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
