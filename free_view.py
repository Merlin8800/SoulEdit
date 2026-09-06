"""Provisional SoulEdit-owned launcher for the WebGL2 Free View."""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser


class _ViewerHandler(SimpleHTTPRequestHandler):
    blueprint_provider = None

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/current-blueprint.ini":
            provider = type(self).blueprint_provider
            source = provider() if provider else None
            if not source or not source.is_file():
                self.send_error(404, "No blueprint selected")
                return
            data = source.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def log_message(self, _format, *_args):
        pass


class FreeViewPanel(ttk.Frame):
    """Free View beta tab; SoulEdit owns the local server and source path."""

    def __init__(self, master, application_root: Path, source_getter, source_setter):
        super().__init__(master, padding=18)
        self.application_root = application_root
        self.source_getter = source_getter
        self.source_setter = source_setter
        self.server = None
        self.thread = None
        self.current_blueprint: Path | None = None
        self.status = tk.StringVar(value="Choose an INI, then open the provisional WebGL Free View.")
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        ttk.Label(self, text="Free View — Provisional Merge Beta", font=("Segoe UI", 18, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(
            self,
            text="Unrestricted OpenGL/WebGL inspection using SoulEdit's shared BP and icon registries. This viewer never writes the INI.",
            wraplength=900,
        ).grid(row=1, column=0, sticky="w", pady=(4, 18))
        controls = ttk.Frame(self)
        controls.grid(row=2, column=0, sticky="w")
        ttk.Button(controls, text="Open current SoulEdit INI", command=self.open_current).pack(side="left")
        ttk.Button(controls, text="Choose INI for Free View…", command=self.choose_and_open).pack(side="left", padx=(10, 0))
        ttk.Label(self, textvariable=self.status, wraplength=900).grid(row=3, column=0, sticky="w", pady=(16, 0))
        notes = (
            "The beta opens in your system browser because SoulEdit's current interface is Tkinter and the renderer requires WebGL2. "
            "SoulEdit remains the owning process and serves only the selected INI plus bundled viewer assets on localhost. "
            "Close the browser view normally; closing SoulEdit also stops the local viewer service."
        )
        ttk.Label(self, text=notes, wraplength=900, foreground="#586775").grid(row=4, column=0, sticky="w", pady=(18, 0))

    def choose_and_open(self):
        path = filedialog.askopenfilename(parent=self, title="Select Soulmask building INI", filetypes=[("INI files", "*.ini"), ("All files", "*.*")])
        if not path:
            return
        self.source_setter(path)
        self._open(Path(path))

    def open_current(self):
        value = self.source_getter().strip()
        if not value:
            messagebox.showinfo("Free View", "Choose a source INI in SoulEdit first.", parent=self)
            return
        self._open(Path(value))

    def _open(self, source: Path):
        if not source.is_file():
            messagebox.showerror("Free View", f"The selected INI does not exist:\n\n{source}", parent=self)
            return
        try:
            self.current_blueprint = source.resolve()
            self._ensure_server()
            url = f"http://127.0.0.1:{self.server.server_port}/free-view/viewer.html?ini=/current-blueprint.ini"
            if not webbrowser.open(url, new=1):
                raise RuntimeError("No browser accepted the Free View URL")
            self.status.set(f"Free View opened: {source.name}")
        except (OSError, RuntimeError) as exc:
            messagebox.showerror("Free View", f"Could not open the viewer:\n\n{exc}", parent=self)

    def _ensure_server(self):
        if self.server is not None:
            return
        handler = partial(_ViewerHandler, directory=str(self.application_root))
        _ViewerHandler.blueprint_provider = lambda: self.current_blueprint
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, name="SoulEditFreeView", daemon=True)
        self.thread.start()

    def shutdown(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.thread = None
