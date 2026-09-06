"""Startup presentation only; never reads or changes a player's INI.

Windows uses a native layered window for the PNG's soft per-pixel alpha.
Other platforms (or a failed native renderer) use a dark-backed Tk splash.
"""
from __future__ import annotations

import ctypes
import math
from pathlib import Path
import sys
import time
import tkinter as tk


def resource_path(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


def remaining_ms(started: float, now: float, minimum: float = 2.0) -> int:
    """Round up, so a fast load never shortens the minimum visible time."""
    return max(0, math.ceil((minimum - (now - started)) * 1000))


def fitted_size(size, screen):
    scale = min(1.0, 900 / size[0], screen[0] * .75 / size[0],
                screen[1] * .75 / size[1])
    return tuple(max(1, int(dimension * scale)) for dimension in size)


def premultiplied_bgra(image):
    from PIL import Image, ImageChops
    r, g, b, a = image.convert("RGBA").split()
    return Image.merge("RGBA", (ImageChops.multiply(b, a),
                               ImageChops.multiply(g, a),
                               ImageChops.multiply(r, a), a)).tobytes()


class WindowsSplash:
    """A stock STATIC popup avoids Tk painting over the layered bitmap."""

    def __init__(self, root, image, x, y):
        from ctypes import wintypes as w

        class BitmapHeader(ctypes.Structure):
            _fields_ = [("size", w.DWORD), ("width", w.LONG), ("height", w.LONG),
                        ("planes", w.WORD), ("bits", w.WORD), ("compression", w.DWORD),
                        ("image_size", w.DWORD), ("xppm", w.LONG), ("yppm", w.LONG),
                        ("colors", w.DWORD), ("important", w.DWORD)]

        class Blend(ctypes.Structure):
            _fields_ = [("operation", w.BYTE), ("flags", w.BYTE),
                        ("alpha", w.BYTE), ("format", w.BYTE)]

        self.user = ctypes.WinDLL("user32", use_last_error=True)
        gdi = ctypes.WinDLL("gdi32", use_last_error=True)
        self.hwnd = None

        def signature(dll, name, result, args):
            fn = getattr(dll, name)
            fn.restype, fn.argtypes = result, args
            return fn

        create = signature(self.user, "CreateWindowExW", w.HWND,
                           [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int,
                            ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND,
                            w.HMENU, w.HINSTANCE, ctypes.c_void_p])
        signature(self.user, "DestroyWindow", w.BOOL, [w.HWND])
        show = signature(self.user, "ShowWindow", w.BOOL, [w.HWND, ctypes.c_int])
        ancestor = signature(self.user, "GetAncestor", w.HWND, [w.HWND, w.UINT])
        get_dc = signature(self.user, "GetDC", w.HDC, [w.HWND])
        release = signature(self.user, "ReleaseDC", ctypes.c_int, [w.HWND, w.HDC])
        update = signature(self.user, "UpdateLayeredWindow", w.BOOL,
                           [w.HWND, w.HDC, ctypes.POINTER(w.POINT), ctypes.POINTER(w.SIZE),
                            w.HDC, ctypes.POINTER(w.POINT), w.DWORD,
                            ctypes.POINTER(Blend), w.DWORD])
        compatible = signature(gdi, "CreateCompatibleDC", w.HDC, [w.HDC])
        bitmap = signature(gdi, "CreateDIBSection", w.HBITMAP,
                           [w.HDC, ctypes.POINTER(BitmapHeader), w.UINT,
                            ctypes.POINTER(ctypes.c_void_p), w.HANDLE, w.DWORD])
        select = signature(gdi, "SelectObject", w.HANDLE, [w.HDC, w.HANDLE])
        delete_object = signature(gdi, "DeleteObject", w.BOOL, [w.HANDLE])
        delete_dc = signature(gdi, "DeleteDC", w.BOOL, [w.HDC])
        width, height = image.size
        # LAYERED | TOOLWINDOW | NOACTIVATE; POPUP (no border or taskbar entry).
        self.hwnd = create(0x00080000 | 0x80 | 0x08000000, "STATIC", "SoulEdit",
                           0x80000000, x, y, width, height,
                           ancestor(root.winfo_id(), 2), None, None, None)
        screen_dc = memory_dc = handle = old = None
        try:
            if not self.hwnd:
                raise ctypes.WinError(ctypes.get_last_error())
            screen_dc = get_dc(None)
            memory_dc = compatible(screen_dc)
            if not screen_dc or not memory_dc:
                raise ctypes.WinError(ctypes.get_last_error())
            header = BitmapHeader(ctypes.sizeof(BitmapHeader), width, -height, 1, 32,
                                  0, width * height * 4, 0, 0, 0, 0)
            bits = ctypes.c_void_p()
            handle = bitmap(memory_dc, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
            if not handle or not bits.value:
                raise ctypes.WinError(ctypes.get_last_error())
            old = select(memory_dc, handle)
            if not old or old == ctypes.c_void_p(-1).value:
                old = None
                raise ctypes.WinError(ctypes.get_last_error())
            data = premultiplied_bgra(image)
            ctypes.memmove(bits, data, len(data))
            destination, source = w.POINT(x, y), w.POINT(0, 0)
            size, blend = w.SIZE(width, height), Blend(0, 0, 255, 1)
            if not update(self.hwnd, screen_dc, ctypes.byref(destination), ctypes.byref(size),
                          memory_dc, ctypes.byref(source), 0, ctypes.byref(blend), 2):
                raise ctypes.WinError(ctypes.get_last_error())
            show(self.hwnd, 4)  # SW_SHOWNOACTIVATE
        except Exception:
            self.destroy()
            raise
        finally:
            if old:
                select(memory_dc, old)
            if handle:
                delete_object(handle)
            if memory_dc:
                delete_dc(memory_dc)
            if screen_dc:
                release(None, screen_dc)

    def destroy(self):
        if self.hwnd:
            self.user.DestroyWindow(self.hwnd)
            self.hwnd = None


class StartupSplash:
    def __init__(self, root, minimum=2.0):
        self.root, self.minimum = root, minimum
        self.window = self.timer = None
        self.closed = False
        try:
            from PIL import Image, ImageTk
            with Image.open(resource_path("assets/SoulEdit_Splash.png")) as source:
                image = source.convert("RGBA")
            screen = root.winfo_screenwidth(), root.winfo_screenheight()
            image = image.resize(fitted_size(image.size, screen), Image.Resampling.LANCZOS)
            x, y = (screen[0] - image.width) // 2, (screen[1] - image.height) // 2
            if sys.platform == "win32":
                try:
                    self.window = WindowsSplash(root, image, x, y)
                except (OSError, ValueError):
                    pass  # A display failure must not prevent using the editor.
            if self.window is None:
                window = self.window = tk.Toplevel(root)
                window.withdraw()
                window.overrideredirect(True)
                window.geometry(f"{image.width}x{image.height}+{x}+{y}")
                self.photo = ImageTk.PhotoImage(image, master=root)
                tk.Label(window, image=self.photo, bg="#101827", borderwidth=0).pack()
                window.deiconify()
                window.update_idletasks()
        except (ImportError, OSError, ValueError, tk.TclError):
            if self.window is not None:
                self.window.destroy()
            self.window = None
        self.started = time.monotonic()

    def ready(self, reveal):
        """Call only after ALL initialization work has finished successfully.

        Future item-asset loading must finish before this call, not on a
        separate unconditional two-second timer. Never sleep on the UI thread.
        """
        if self.closed or self.timer is not None:
            return
        delay = remaining_ms(self.started, time.monotonic(), self.minimum) if self.window else 0

        def finish():
            self.timer = None
            self.close()
            reveal()

        self.timer = self.root.after(delay, finish)

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.window is not None:
            self.window.destroy()
            self.window = None


def set_app_icon(root):
    try:
        if sys.platform == "win32":
            root.iconbitmap(default=str(resource_path("assets/SoulEdit.ico")))
        else:
            from PIL import Image, ImageTk
            with Image.open(resource_path("assets/SoulEdit.ico")) as icon:
                root._app_icon = ImageTk.PhotoImage(icon.convert("RGBA"), master=root)
            root.iconphoto(True, root._app_icon)
    except (ImportError, OSError, ValueError, tk.TclError):
        pass
