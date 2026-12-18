"""SoulEdit 1.1.0 desktop application."""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import sys
import threading
import json
import time

# Qt's Windows Media Foundation backend does not consistently expose an OGG
# decoder. PySide6 ships its FFmpeg backend, which supports the bundled Vorbis
# track in source and frozen builds.
os.environ.setdefault("QT_MEDIA_BACKEND", "ffmpeg")

from PySide6.QtCore import QObject, QSettings, QUrl, Qt, Signal, Slot, QProcess, QTimer
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplashScreen,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel

from converter_core import ConverterError, IniDocument, MappingCatalog
from spatial_analysis import load_master
from storage_core import StorageCatalog
from item_assets import ItemAssetCatalog
from qt_panels import AboutTab, ArchiveTab, ChestTab, ConverterTab, DyeTab, SpatialTab, SettingsTab
from archive_core import automatic_backup, ensure_layout


APP_NAME = "SoulEdit"
VERSION = "1.1.0"
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


class ViewerServer:
    def __init__(self, root: Path):
        self.root = root
        self.current_blueprint: Path | None = None
        owner = self

        class Handler(SimpleHTTPRequestHandler):
            def do_GET(self):
                if self.path.split("?", 1)[0] == "/current-blueprint.ini":
                    source = owner.current_blueprint
                    if source is None or not source.is_file():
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

        self.handler = partial(Handler, directory=str(root))
        self.httpd: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None

    def start(self) -> int:
        if self.httpd is None:
            self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), self.handler)
            self.thread = threading.Thread(
                target=self.httpd.serve_forever,
                name="SoulEditQtViewer",
                daemon=True,
            )
            self.thread.start()
        return self.httpd.server_port

    def stop(self):
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.thread = None


class PlaceholderTab(QWidget):
    def __init__(self, title: str, detail: str):
        super().__init__()
        layout = QVBoxLayout(self)
        heading = QLabel(title)
        heading.setStyleSheet("font-size: 20px; font-weight: 650;")
        text = QLabel(detail)
        text.setWordWrap(True)
        text.setMaximumWidth(850)
        layout.addWidget(heading)
        layout.addWidget(text)
        layout.addStretch(1)


class SelectionBridge(QObject):
    selected = Signal(str)

    @Slot(str)
    def storageSelected(self, section):
        self.selected.emit(section)


class EmbeddedViewer(QWidget):
    def __init__(self, owner, profile="viewer", compact=False):
        super().__init__()
        self.owner = owner
        self.profile = profile
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = QWebEngineView()
        self.web.setContextMenuPolicy(Qt.NoContextMenu)
        self.bridge = SelectionBridge()
        self.channel = QWebChannel(self.web.page())
        self.channel.registerObject("soulEditBridge", self.bridge)
        self.web.page().setWebChannel(self.channel)
        self.web.loadFinished.connect(self._enforce_profile)
        self.web.page().renderProcessTerminated.connect(self._renderer_terminated)
        layout.addWidget(self.web)
        self.base_url = owner.viewer_base + f"?profile={profile}" + ("&compact=1" if compact else "")
        self.loaded = False

    def _enforce_profile(self, loaded):
        if loaded:
            safe = self.profile.replace("\\", "\\\\").replace("'", "\\'")
            self.web.page().runJavaScript(
                f"window.soulEditSetProfile&&window.soulEditSetProfile('{safe}')"
            )
            QTimer.singleShot(80, self.force_redraw)
            QTimer.singleShot(260, self.force_redraw)

    def force_redraw(self):
        if self.loaded:
            self.web.page().runJavaScript("window.soulEditForceRedraw&&window.soulEditForceRedraw()")

    def reload_source(self):
        if self.owner.current_ini is None:
            self.web.setUrl(QUrl(self.base_url + "&ini=/free-view/Default-Overlook.ini&stamp=default"))
            self.loaded = True
            return
        stamp = self.owner.current_ini.stat().st_mtime_ns
        self.web.setUrl(QUrl(self.base_url + f"&ini=/current-blueprint.ini&stamp={stamp}"))
        self.loaded = True

    def unload(self):
        if self.loaded:self.web.setUrl(QUrl("about:blank")); self.loaded=False

    def _renderer_terminated(self, status, code):
        self.loaded=False
        self.owner.statusBar().showMessage(f"Viewer renderer stopped ({status}, code {code}); reloading active view…")
        QTimer.singleShot(250, self.reload_source)

    def select_section(self, section):
        safe = str(section).replace("\\", "\\\\").replace("'", "\\'")
        self.web.page().runJavaScript(f"window.soulEditSelectSection&&window.soulEditSelectSection('{safe}')")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{VERSION}")
        self.resize(1440, 940)
        icon = ROOT / "assets" / "SoulEdit.ico"
        if icon.is_file():
            self.setWindowIcon(QIcon(str(icon)))

        self.server = ViewerServer(ROOT)
        self.current_ini: Path | None = None
        self.data_paths = ensure_layout()
        self.settings = QSettings(str(self.data_paths["config"] / "settings.ini"), QSettings.IniFormat)
        self.resetting = False
        self.root = ROOT
        self.mapping = MappingCatalog.load(ROOT / "mapping_catalog.json")
        self.builtin_storage = StorageCatalog.load(ROOT / "storage_catalog.json")
        self.custom_logic_path = self.data_paths["config"] / "custom_chest_logic.json"
        use_custom = self.settings.value("useCustomChestLogic",False,type=bool)
        self.storage_catalog = StorageCatalog.load(ROOT / "storage_catalog.json", self.custom_logic_path if use_custom else None)
        self.custom_item_assets = {}
        if use_custom and self.custom_logic_path.is_file():
            try:self.custom_item_assets=json.loads(self.custom_logic_path.read_text(encoding="utf-8")).get("assets",{})
            except (OSError,ValueError):pass
        self.item_assets = ItemAssetCatalog.load(self.builtin_storage, ROOT / "item_assets.json")
        self.master = load_master(ROOT / "free-view" / "master-furnishings.js")
        self.known_bps = set(self.mapping.reverse_lookup()) | set(self.master) | set(self.storage_catalog.classes)
        self.dyeable_bps = set(self.mapping.reverse_lookup())
        geometry = self.settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)

        central = QWidget()
        central_layout = QVBoxLayout(central); central_layout.setContentsMargins(8,8,8,4)
        self.tabs = QTabWidget(); central_layout.addWidget(self.tabs,1); self.setCentralWidget(central)
        self.base_workspace=QWidget(); base_layout=QVBoxLayout(self.base_workspace); base_layout.setContentsMargins(0,0,0,0)
        global_bar = QHBoxLayout()
        global_bar.addWidget(QLabel("Active blueprint INI"))
        self.global_path = QLineEdit()
        self.global_path.setReadOnly(True)
        global_bar.addWidget(self.global_path, 1)
        global_choose = QPushButton("Choose INI…")
        global_choose.clicked.connect(self.choose_ini)
        global_bar.addWidget(global_choose)
        base_layout.addLayout(global_bar); self.base_tabs=QTabWidget(); base_layout.addWidget(self.base_tabs,1)
        port = self.server.start()
        self.viewer_base = f"http://127.0.0.1:{port}/free-view/viewer.html"
        self._build_tabs()
        self._build_menu()
        self.statusBar().showMessage("Choose a Soulmask building-transfer INI to begin.")

    def _build_tabs(self):
        self.tabs.addTab(self.base_workspace,"INI Base Editor")
        self.tabs.addTab(PlaceholderTab(
            "Airships — Future V2.x Workspace",
            "Reserved for airship-only conversion, storage, dye, optimization, and viewing. "
            "It is intentionally inactive until the ship renderer and attachment rules are complete."
        ), "Airship Blueprint Editor")
        self.converter = ConverterTab(self)
        self.chest_viewer = EmbeddedViewer(self, "chest", True)
        self.chests = ChestTab(self, self.chest_viewer)
        self.dye_viewer = EmbeddedViewer(self, "dye")
        self.dyes = DyeTab(self, self.dye_viewer)
        self.spatial_viewer = EmbeddedViewer(self, "spatial")
        self.spatial = SpatialTab(self, self.spatial_viewer)
        self.free_viewer = EmbeddedViewer(self, "viewer")
        self.archive_viewer = EmbeddedViewer(self,"archive",True)
        self.archive = ArchiveTab(self,self.archive_viewer)
        self.settings_tab = SettingsTab(self)
        self.about = AboutTab(self)
        for widget, name in ((self.converter, "INI Conversion"), (self.chests, "Chest Editing"),
                             (self.dyes, "Dye Control"), (self.spatial, "Spatial Analysis"),
                             (self.free_viewer, "Free View")):
            self.base_tabs.addTab(widget, name)
        self.tabs.addTab(self.archive,"Blueprint Archive"); self.tabs.addTab(self.settings_tab,"Settings"); self.tabs.addTab(self.about,"About")
        self.tabs.currentChanged.connect(self._tab_changed)
        self.base_tabs.currentChanged.connect(lambda _:self._activate_viewer())

    def _build_menu(self):
        file_menu = self.menuBar().addMenu("File")
        open_action = QAction("Open INI…", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.choose_ini)
        file_menu.addAction(open_action)
        file_menu.addSeparator()
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def choose_ini(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Soulmask building INI", self.default_ini_folder(), "INI files (*.ini);;All files (*.*)"
        )
        if path:
            self.open_ini(Path(path))

    def open_ini(self, path: Path):
        if not path.is_file():
            QMessageBox.critical(self, APP_NAME, f"The selected INI does not exist:\n\n{path}")
            return
        try:
            IniDocument.load(path).validate()
        except (OSError, ValueError, ConverterError) as exc:
            QMessageBox.critical(self, APP_NAME, str(exc))
            return
        self.current_ini = path.resolve()
        self.server.current_blueprint = self.current_ini
        self.global_path.setText(str(self.current_ini))
        self.converter.source.setText(str(self.current_ini))
        self.converter.output.setText(str(self.current_ini.with_name(self.current_ini.stem + "-Converted.ini")))
        self.reload_view()

    def reload_view(self):
        if self.current_ini is None:
            self.statusBar().showMessage("Choose an INI before reloading.")
            return
        # Changing a benign query value guarantees that WebEngine does not use
        # an earlier document while the INI endpoint itself remains no-store.
        self._activate_viewer(force=True)
        self.statusBar().showMessage(f"Loading {self.current_ini.name}…")

    def _tab_changed(self, index):
        self.about.activate(self.tabs.widget(index) is self.about)
        self._activate_viewer()
        if self.tabs.widget(index) is self.archive:self.archive.refresh()

    def _active_viewer(self):
        if self.tabs.currentWidget() is self.archive:return self.archive_viewer
        if self.tabs.currentWidget() is not self.base_workspace:return None
        widget=self.base_tabs.currentWidget()
        return {self.chests:self.chest_viewer,self.dyes:self.dye_viewer,self.spatial:self.spatial_viewer,self.free_viewer:self.free_viewer}.get(widget)

    def _activate_viewer(self,force=False):
        active=self._active_viewer()
        for viewer in (self.free_viewer,self.chest_viewer,self.dye_viewer,self.spatial_viewer,self.archive_viewer):
            if viewer is active:
                if force or not viewer.loaded:viewer.reload_source()
                else:
                    QTimer.singleShot(0,viewer.force_redraw)
                    QTimer.singleShot(180,viewer.force_redraw)
            elif viewer.loaded:
                viewer.unload()

    def default_ini_folder(self):
        custom=self.settings.value("customIniFolder","")
        if self.settings.value("useCustomIniFolder",False,type=bool) and custom and Path(custom).is_dir():return custom
        return str(self.current_ini.parent) if self.current_ini else str(Path.home())

    def backup_current(self):
        if self.current_ini and self.current_ini.is_file():automatic_backup(self.current_ini,self.data_paths)

    def restart(self):
        QProcess.startDetached(sys.executable,sys.argv); self.close()

    def closeEvent(self, event):
        if not self.resetting:self.settings.setValue("geometry", self.saveGeometry()); self.settings.sync()
        if self.about.player is not None:
            self.about.player.stop()
        for viewer in (self.free_viewer, self.chest_viewer, self.dye_viewer, self.spatial_viewer,self.archive_viewer):
            viewer.web.setUrl(QUrl("about:blank"))
        self.server.stop()
        event.accept()


def main() -> int:
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName("SoulEdit")
    splash_pixmap = QPixmap(str(ROOT / "assets" / "SoulEdit_Splash.png"))
    if not splash_pixmap.isNull():
        splash_pixmap = splash_pixmap.scaled(900, 520, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        splash = QSplashScreen(splash_pixmap)
        splash.showMessage("Loading SoulEdit…", Qt.AlignBottom | Qt.AlignHCenter, Qt.white)
        splash.show(); app.processEvents(); splash_started = time.monotonic()
    else:splash = None
    window = MainWindow()
    window.show()
    if splash is not None:
        while time.monotonic() - splash_started < 2.0:
            app.processEvents()
            time.sleep(.01)
        splash.finish(window)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
