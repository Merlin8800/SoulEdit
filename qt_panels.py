"""Native Qt workflow panels used by the unnumbered SoulEdit test build."""
from __future__ import annotations

from pathlib import Path
from copy import deepcopy
import json
import os
import shutil
from datetime import datetime
from PySide6.QtCore import QSize, Qt, QTimer, QUrl, QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QIcon, QPixmap, QDesktopServices, QColor, QBrush, QPainter
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout,
    QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QSplitter, QTextBrowser,
    QTextEdit, QVBoxLayout, QWidget, QDialog, QDialogButtonBox, QInputDialog,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QSlider,
    QTabWidget, QSizePolicy)

from converter_core import BONFIRES, ConverterError, IniDocument, analyze_compatibility, convert_file
from dye_core import export_dyes
from spatial_analysis import SpatialReport
from storage_core import StorageCatalog, StorageSession
from archive_core import create_archive, list_archives, read_archive, restore_archive, reset_app_data
from legacy_scale import analyze_scale, inspect_scale, repair_scale

MONKEY_NEST_CLASS = "BP_JianZhu_HouZiChuWuWo"


def button(text, callback):
    result = QPushButton(text); result.clicked.connect(callback); return result


class ConverterTab(QWidget):
    def __init__(self, app):
        super().__init__(); self.app = app; root = QVBoxLayout(self)
        self.source, self.output = QLineEdit(), QLineEdit()
        self.source.setVisible(False)
        group=QGroupBox("Conversions"); grid=QGridLayout(group); root.addWidget(group)
        self.structures=QCheckBox("Convert structural material tier"); self.structures.setChecked(True)
        self.all_sources=QCheckBox("Convert all detected source tiers"); self.all_sources.setChecked(True); self.all_sources.toggled.connect(lambda checked:self.source_tier.setDisabled(checked))
        self.source_tier=QComboBox(); self.source_tier.addItems(app.mapping.tiers); self.source_tier.setDisabled(True)
        self.target=QComboBox(); self.target.addItems(app.mapping.tiers); self.target.setCurrentText("Wood")
        grid.addWidget(self.structures,0,0); grid.addWidget(self.all_sources,0,1,1,2)
        grid.addWidget(QLabel("Source tier"),1,0); grid.addWidget(self.source_tier,1,1); grid.addWidget(QLabel("Destination tier"),1,2); grid.addWidget(self.target,1,3)
        self.small,self.large=QComboBox(),QComboBox()
        for pair,combo in (("small",self.small),("large",self.large)):
            combo.addItem("Unchanged",None)
            for bp in app.storage_catalog.data["chest_pairs"][pair]: combo.addItem(app.storage_catalog.classes[bp]["default_name"],bp)
        grid.addWidget(QLabel("Thatch Box / Small Wooden Chest"),2,0); grid.addWidget(self.small,2,1,1,3)
        grid.addWidget(QLabel("Wooden / Metal Chest"),3,0); grid.addWidget(self.large,3,1,1,3)
        self.statue=QComboBox(); self.statue.addItems(["Unchanged","Level 1","Level 2","Level 3","Level 4","Level 5"])
        self.bonfire=QComboBox(); self.bonfire.addItems(["Unchanged",*(x[2] for x in BONFIRES.values())])
        grid.addWidget(QLabel("Statues of God"),4,0); grid.addWidget(self.statue,4,1,1,3); grid.addWidget(QLabel("Bonfire rank"),5,0); grid.addWidget(self.bonfire,5,1,1,3)
        self.monkey=QCheckBox("Remove accidentally captured Monkey Storage Nests"); self.monkey.setChecked(True)
        self.policy=QComboBox(); self.policy.addItems(["Keep unchanged (recommended)","Remove unsupported pieces","Cancel if any are unsupported"])
        grid.addWidget(self.monkey,6,0,1,2); grid.addWidget(self.policy,6,2,1,2)
        barriers=QGroupBox("Defensive barrier conversion (independent)"); bg=QGridLayout(barriers); root.addWidget(barriers)
        self.convert_barriers=QCheckBox("Convert barrier walls, frames, gates, and beacons"); self.barrier_all=QCheckBox("Convert all detected barrier tiers"); self.barrier_all.setChecked(True); self.barrier_source=QComboBox(); self.barrier_source.addItems(app.mapping.tiers); self.barrier_source.setDisabled(True); self.barrier_all.toggled.connect(lambda v:self.barrier_source.setDisabled(v)); self.barrier_target=QComboBox(); self.barrier_target.addItems(app.mapping.tiers); self.barrier_target.setCurrentText("Stone")
        bg.addWidget(self.convert_barriers,0,0,1,2); bg.addWidget(self.barrier_all,0,2); bg.addWidget(QLabel("Source tier"),1,0); bg.addWidget(self.barrier_source,1,1); bg.addWidget(QLabel("Destination tier"),1,2); bg.addWidget(self.barrier_target,1,3)
        actions=QHBoxLayout(); actions.addWidget(button("Analyze",self.analyze)); actions.addWidget(button("Convert and validate",self.convert)); actions.addStretch(); root.addLayout(actions)
        repair=QGroupBox("Experimental legacy blueprint relation-size repair"); rp=QHBoxLayout(repair); rp.addWidget(QLabel("Read-only analysis is separate from the guarded repair.")); rp.addWidget(button("Analyze Relation Size",self.analyze_relation)); rp.addWidget(button("Fix Relation Size Bug…",self.repair_scale)); root.addWidget(repair)
        logs=QSplitter(Qt.Horizontal); self.log=QTextEdit(); self.scale_log=QTextEdit()
        for widget in (self.log,self.scale_log):widget.setReadOnly(True); widget.setFontFamily("Consolas")
        self.log.setPlaceholderText("Conversion analysis"); self.scale_log.setPlaceholderText("Relation-size analysis")
        logs.addWidget(self.log); logs.addWidget(self.scale_log); logs.setSizes([720,520]); root.addWidget(logs,1)
        paths=QGridLayout(); paths.addWidget(QLabel("Output INI"),0,0); paths.addWidget(self.output,0,1); paths.addWidget(button("Browse…",self.browse_output),0,2); root.addLayout(paths)

    def browse(self):
        path,_=QFileDialog.getOpenFileName(self,"Select building INI","","INI files (*.ini)")
        if path:self.source.setText(path); self.output.setText(str(Path(path).with_name(Path(path).stem+"-Converted.ini"))); self.app.open_ini(Path(path)); self.analyze()
    def browse_output(self):
        path,_=QFileDialog.getSaveFileName(self,"Save converted INI",self.output.text(),"INI files (*.ini)")
        if path:self.output.setText(path)
    def input_path(self):
        path=Path(self.source.text())
        if not path.is_file():raise ConverterError("Select an existing source INI first.")
        return path
    def levels(self):
        statue=None if self.statue.currentIndex()==0 else self.statue.currentIndex()
        bonfire=next((level for level,value in BONFIRES.items() if value[2]==self.bonfire.currentText()),None)
        return statue,bonfire
    def analyze(self):
        try:
            source=self.input_path(); doc=IniDocument.load(source); reverse=self.app.mapping.reverse_lookup(); tiers={}
            for record in doc.records():
                match=reverse.get(record.fields().get("JianZhuClassName",""))
                if match:tiers[match[0]]=tiers.get(match[0],0)+1
            lines=[f"File: {source}",f"Objects: {len(doc.records())}",f"Recognized tier structures: {sum(tiers.values())}",*(f"  {k}: {v}" for k,v in sorted(tiers.items()))]
            if self.structures.isChecked():
                check=analyze_compatibility(source,self.app.mapping,self.target.currentText()); lines += ["",f"Target: {self.target.currentText()}",f"Convertible: {sum(check.convertible.values())}",f"Unsupported: {sum(check.unsupported.values())}",*(f"  {k}: {v}" for k,v in sorted(check.unsupported.items()))]
            self.log.setPlainText("\n".join(lines))
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def analyze_relation(self):
        try:self.scale_log.setPlainText(analyze_scale(self.input_path()))
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def convert(self):
        try:
            source=self.input_path(); output=Path(self.output.text())
            if not self.output.text():raise ConverterError("Choose an output path.")
            overwrite=output.exists() and QMessageBox.question(self,"SoulEdit","Replace existing output?")==QMessageBox.Yes
            if output.exists() and not overwrite:return
            self.app.backup_current(); statue,bonfire=self.levels(); selected_sources=None if self.all_sources.isChecked() else {self.source_tier.currentText()}; barrier_sources=None if self.barrier_all.isChecked() else {self.barrier_source.currentText()}; report=convert_file(source,output,self.app.mapping,self.target.currentText() if self.structures.isChecked() else None,{MONKEY_NEST_CLASS} if self.monkey.isChecked() else set(),unsupported_policy=("keep","remove","cancel")[self.policy.currentIndex()],small_chest_target=self.small.currentData(),large_chest_target=self.large.currentData(),storage_catalog=self.app.storage_catalog,statue_level=statue,bonfire_level=bonfire,source_tiers=selected_sources,barrier_target_tier=self.barrier_target.currentText() if self.convert_barriers.isChecked() else None,barrier_source_tiers=barrier_sources,separate_barriers=True)
            output.with_suffix(".report.txt").write_text(report.as_text(),encoding="utf-8"); self.log.setPlainText(report.as_text()); self.app.open_ini(output); QMessageBox.information(self,"SoulEdit","Conversion completed and validated.")
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def repair_scale(self):
        try:
            source=self.input_path(); old,target,factors,count=inspect_scale(source)
            message=(f"Experimental repair for legacy blueprints only.\n\nObjects: {count}\nCurrent root: {old}\nTarget root: {target}\nAxis factors: {tuple(round(x,6) for x in factors)}\n\nRelativeLocation and RelativeScale will both be adjusted to preserve effective world placement. A new INI will be created.")
            if QMessageBox.warning(self,"Experimental Relation-Size Repair",message,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            path,_=QFileDialog.getSaveFileName(self,"Save repaired legacy blueprint",str(source.with_name(source.stem+"-RelationScale-Fixed.ini")),"INI files (*.ini)")
            if not path:return
            self.app.backup_current(); repaired,_,_=repair_scale(source,Path(path)); QMessageBox.information(self,"SoulEdit",f"Repaired and validated {repaired} object records."); self.app.open_ini(Path(path))
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))


class ChestTab(QWidget):
    def __init__(self,app,viewer):
        super().__init__(); self.app,self.viewer,self.session,self.current,self.copied_schema,self.copied_profile=app,viewer,None,None,None,None; root=QVBoxLayout(self); bar=QHBoxLayout(); root.addLayout(bar)
        self.show=QCheckBox("Show 3D Locator"); self.show.setChecked(False); self.show.toggled.connect(self.toggle); self.direction=QComboBox(); self.direction.addItems(["Expand right","Expand below"]); self.direction.setCurrentIndex(app.settings.value("chestLocatorDirection",0,type=int)); self.direction.currentIndexChanged.connect(self.orient)
        bar.addWidget(button("Load current INI",self.load)); bar.addWidget(button("Export edited INI…",self.export)); bar.addWidget(self.show); bar.addWidget(self.direction); bar.addStretch()
        self.split=QSplitter(Qt.Horizontal); root.addWidget(self.split,1); editor=QWidget(); el=QHBoxLayout(editor); self.split.addWidget(editor)
        left=QVBoxLayout(); el.addLayout(left,1); self.search=QLineEdit(); self.search.setPlaceholderText("Filter stored names"); self.search.textChanged.connect(self.populate); self.list=QListWidget(); self.list.currentItemChanged.connect(self.select); left.addWidget(self.search); left.addWidget(self.list)
        right=QVBoxLayout(); el.addLayout(right,3); self.identity=QLabel("Load an INI and select storage."); right.addWidget(self.identity); form=QFormLayout(); right.addLayout(form); self.name=QLineEdit(); self.name.editingFinished.connect(self.apply_name); self.category=QComboBox()
        for key in sorted(app.storage_catalog.categories):
            info=app.storage_catalog.categories[key]
            if info["selectable"]:self.category.addItem(f"{key} — {info['name']}",key)
        self.category.currentIndexChanged.connect(self.apply_category); form.addRow("Stored name",self.name); form.addRow("Sorting category",self.category)
        actions=QHBoxLayout(); actions.addWidget(button("Auto name",self.auto_name)); actions.addWidget(button("Allow all",lambda:self.set_all(True))); actions.addWidget(button("Disallow all",lambda:self.set_all(False)))
        self.copy_schema_button=button("Copy filters",self.copy_schema); self.paste_schema_button=button("Paste filters",self.paste_schema)
        self.copy_setup_button=button("Copy full setup",self.copy_profile); self.paste_setup_button=button("Paste full setup",self.paste_profile)
        for control in (self.copy_schema_button,self.paste_schema_button,self.copy_setup_button,self.paste_setup_button):actions.addWidget(control)
        self.nondecay=button("Disallow Non-Decaying Ingredients",self.disallow_nondecay); self.nondecay.setVisible(False); actions.addWidget(self.nondecay); actions.addStretch(); right.addLayout(actions)
        self.update_copy_buttons()
        self.item_search=QLineEdit(); self.item_search.setPlaceholderText("Search allowed items by name, description, or Blueprint class"); self.item_search.textChanged.connect(self.refresh_items); right.addWidget(self.item_search)
        self.items=QListWidget(); self.items.setViewMode(QListWidget.IconMode); self.items.setResizeMode(QListWidget.Adjust); self.items.setWrapping(True); self.items.setMovement(QListWidget.Static); self.items.setGridSize(QSize(170,82)); self.items.setIconSize(QSize(48,48)); self.items.setSelectionMode(QAbstractItemView.SingleSelection); self.items.itemClicked.connect(self.item_clicked); right.addWidget(self.items,1); self.split.addWidget(viewer); viewer.setVisible(self.show.isChecked()); self.orient(self.direction.currentIndex()); viewer.bridge.selected.connect(self.select_section)
    def load(self):
        if not self.app.current_ini:return QMessageBox.information(self,"SoulEdit","Choose an INI first.")
        try:
            self.session=StorageSession(self.app.current_ini,self.app.storage_catalog); self.current=None; self.copied_schema=None; self.copied_profile=None; self.populate(); self.update_copy_buttons()
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def populate(self):
        self.list.blockSignals(True); self.list.clear()
        if self.session:
            for key in self.session.visible(self.search.text()):
                f=self.session.fields(key); item=QListWidgetItem(f"[{key}] {f['JianZhuDisplayName'] or '[blank]'}"); item.setData(Qt.UserRole,key)
                try:
                    if self.session.category(key) not in self.app.storage_catalog.categories:item.setForeground(QBrush(QColor("#ef5350"))); item.setToolTip("Unsupported category. It is preserved while viewing; editing will require normalization to 15 — Unsorted.")
                except ConverterError:item.setForeground(QBrush(QColor("#ef5350")))
                self.list.addItem(item)
        self.list.blockSignals(False)
    def select(self,item,_old=None):
        if not item or not self.session:return
        self.current=item.data(Qt.UserRole); f=self.session.fields(self.current); self.identity.setText(f"Section [{self.current}] · {f['JianZhuClassName']}")
        self.name.blockSignals(True); self.name.setText(f["JianZhuDisplayName"]); self.name.blockSignals(False); self.category.blockSignals(True); self.category.setCurrentIndex(self.category.findData(self.session.category(self.current))); self.category.blockSignals(False); self.nondecay.setVisible(f["JianZhuClassName"]=="BP_GongZuoTai_BingJiao"); self.refresh_items(); self.update_copy_buttons(); self.viewer.select_section(self.current)
    def select_section(self,section):
        found=self.list.findItems(f"[{section}]",Qt.MatchStartsWith)
        if found:self.list.setCurrentItem(found[0]); self.list.scrollToItem(found[0])
    def refresh_items(self):
        self.items.blockSignals(True); self.items.clear()
        try:
            disabled=self.session.restrictions(self.current)
            category=self.session.category(self.current)
            query=self.item_search.text().casefold().strip()
            for index,name in self.session.editable_items(self.current).items():
                asset=self.app.item_assets.records.get((category,index)); custom=self.app.custom_item_assets.get(f"{category}:{index}",{}); display=custom.get("name") or (asset.display_name if asset else name); icon_path=Path(custom.get("icon", "")) if custom.get("icon") else (self.app.item_assets.icon_path(category,index) if asset else self.app.root/"assets"/"T_UE4Logo_Mask.webp"); item=QListWidgetItem(QIcon(str(icon_path)),f"{index} — {display}"); item.setData(Qt.UserRole,index); item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable)
                detail=(asset.description if asset else None) or "No description available."
                native=f"<br><i>{asset.native_name}</i>" if asset and asset.native_name and asset.native_name!=display else ""
                bp_path=custom.get("blueprint") or (asset.unreal_class if asset else None); unreal=f"<br><code>{bp_path}</code>" if bp_path else ""
                haystack=" ".join(filter(None,[display,asset.native_name if asset else None,asset.description if asset else None,bp_path])).casefold()
                if query and query not in haystack: continue
                icon_url=QUrl.fromLocalFile(str(icon_path)).toString()
                item.setToolTip(f"<img src='{icon_url}' width='96' height='96'><br><b>{display}</b>{native}<br>{detail}<br>Position {index}{unreal}")
                item.setText(("☐ " if index in disabled else "☑ ")+f"{index} — {display}")
                self.items.addItem(item)
        except ConverterError as exc:self.items.addItem(str(exc))
        self.items.blockSignals(False)
    def apply_name(self):
        if self.session and self.current:
            try:self.session.rename(self.current,self.name.text()); self.populate(); self.select_section(self.current)
            except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def apply_category(self):
        if self.session and self.current and self.category.currentData() is not None:
            try:self.session.change_category(self.current,self.category.currentData()); self.refresh_items()
            except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def item_changed(self,item):
        if self.session and self.current:
            try:self.session.set_allowed(self.current,item.data(Qt.UserRole),item.checkState()==Qt.Checked)
            except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def item_clicked(self,item):
        if not self.session or not self.current:return
        try:
            index=item.data(Qt.UserRole); allowed=index in self.session.restrictions(self.current)
            self.session.set_allowed(self.current,index,allowed); self.refresh_items()
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def disallow_nondecay(self):
        names={"Locust","Nut","Cocoa Fruit","Cashew","Potato","Peanut","Quinoa","Honey","Mushroom","Crude Salt","Refined Salt","Cooking Oil","Carrion","Acidic Fluid","Chili Sauce","Salsa","Cup","Bowl","Frozen Potato","Cocoa Powder","Egg","Yerba Mate Leaf","Bee Larvae","Tigernut","Fig","Garlic","Sesame","Onion","Wheat","Flour","Perfumed Powder"}
        if QMessageBox.question(self,"Ice Cellar preset","Disallow 31 non-decaying Ingredients? Existing unrelated restrictions will be preserved.\n\nNon-decaying Dishes, including Mint Water, cannot be encoded by the Ice Cellar's Ingredients category.")!=QMessageBox.Yes:return
        try:
            items=self.session.editable_items(self.current); disabled=self.session.restrictions(self.current); targets={i for i,n in items.items() if n in names}; before=len(disabled); self.session._set_disabled(self.current,disabled|targets); self.refresh_items(); QMessageBox.information(self,"Ice Cellar preset",f"Applied all {len(targets)} supported Ingredients; {len(disabled|targets)-before} were newly disallowed.")
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def set_all(self,allowed):
        if self.session and self.current:
            try:self.session.set_all_allowed(self.current,allowed); self.refresh_items()
            except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def auto_name(self):
        if self.session and self.current:
            try:self.name.setText(self.session.auto_name(self.current)); self.apply_name()
            except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def update_copy_buttons(self):
        active=bool(self.session and self.current in self.session.records)
        self.copy_schema_button.setEnabled(active)
        self.copy_setup_button.setEnabled(active)
        self.paste_schema_button.setEnabled(active and self.copied_schema is not None)
        self.paste_setup_button.setEnabled(active and self.copied_profile is not None)

    def copy_schema(self):
        if not self.session or not self.current:return
        try:
            self.apply_name()
            self.copied_schema=self.session.copy_schema(self.current)
            self.update_copy_buttons()
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))

    def paste_schema(self):
        if not self.session or not self.current or self.copied_schema is None:return
        try:
            self.session.paste_schema(self.current,self.copied_schema)
            self.populate(); self.select_section(self.current)
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))

    def copy_profile(self):
        if not self.session or not self.current:return
        try:
            self.apply_name()
            self.copied_profile=self.session.copy_profile(self.current)
            self.update_copy_buttons()
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))

    def paste_profile(self):
        if not self.session or not self.current or self.copied_profile is None:return
        try:
            if QMessageBox.question(self,"Paste full storage setup",
                    "Replace this storage object's name, category, and allowed/disallowed items?\n\n"
                    "Its blueprint class and placement will remain unchanged.",
                    QMessageBox.Yes | QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            self.session.paste_profile(self.current,self.copied_profile)
            self.populate(); self.select_section(self.current)
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))

    def export(self):
        if not self.session:return QMessageBox.information(self,"SoulEdit","Load storage records first.")
        self.apply_name(); path,_=QFileDialog.getSaveFileName(self,"Export edited INI",str(self.app.current_ini.with_name(self.app.current_ini.stem+"-ChestEdited.ini")),"INI files (*.ini)")
        if not path:return
        try:
            self.app.backup_current()
            output=Path(path); overwrite=output.exists() and QMessageBox.question(self,"SoulEdit","Replace existing output?")==QMessageBox.Yes
            if output.exists() and not overwrite:return
            count=self.session.save(output,overwrite=overwrite); self.app.open_ini(output); QMessageBox.information(self,"SoulEdit",f"Exported edits for {count} storage record(s).")
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def toggle(self,shown):self.app.settings.setValue("chestLocatorVisible",shown); self.viewer.setVisible(shown); self.viewer.reload_source() if shown else None; self.split.setSizes([700,420])
    def orient(self,index):self.app.settings.setValue("chestLocatorDirection",index); self.split.setOrientation(Qt.Horizontal if index==0 else Qt.Vertical)


class DyeTab(QWidget):
    def __init__(self,app,viewer):
        super().__init__(); self.app,self.viewer=app,viewer; root=QVBoxLayout(self); root.addWidget(QLabel("Approved structural families only. Floating foundations remain visible as undyeable gunmetal references.")); bar=QHBoxLayout(); bar.addWidget(button("Reload current INI",viewer.reload_source)); bar.addWidget(button("Export staged dyes…",self.export)); bar.addStretch(); root.addLayout(bar); root.addWidget(viewer,1)
    def export(self):
        if not self.app.current_ini:return QMessageBox.information(self,"SoulEdit","Choose an INI first.")
        self.viewer.web.page().runJavaScript("window.soulEditGetPendingDyes?window.soulEditGetPendingDyes():{}",self.save_pending)
    def save_pending(self,pending):
        if not pending:return QMessageBox.information(self,"SoulEdit","No staged dye changes.")
        path,_=QFileDialog.getSaveFileName(self,"Export dyed INI",str(self.app.current_ini.with_name(self.app.current_ini.stem+"-Dyed.ini")),"INI files (*.ini)")
        if not path:return
        try:
            self.app.backup_current()
            output=Path(path); overwrite=output.exists() and QMessageBox.question(self,"SoulEdit","Replace existing output?")==QMessageBox.Yes
            if output.exists() and not overwrite:return
            count=export_dyes(self.app.current_ini,output,{str(k):(None if v is None else int(v)) for k,v in pending.items()},self.app.dyeable_bps,overwrite); self.app.open_ini(output); QMessageBox.information(self,"SoulEdit",f"Exported {count} dye change(s).")
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))


class SpatialTab(QWidget):
    def __init__(self,app,viewer):
        super().__init__(); self.app,self.viewer,self.analysis=app,viewer,None; root=QVBoxLayout(self); bar=QHBoxLayout(); bar.addWidget(button("Analyze current INI",self.analyze)); bar.addWidget(QLabel("Maximum functional ranges; comfort shown as the four strongest 30m spherical groupings.")); bar.addStretch(); root.addLayout(bar); split=QSplitter(Qt.Horizontal); split.addWidget(viewer); self.report=QTextEdit(); self.report.setReadOnly(True); self.report.setFontFamily("Consolas"); split.addWidget(self.report); split.setSizes([900,420]); root.addWidget(split,1); viewer.web.loadFinished.connect(self.viewer_loaded)
    def analyze(self):
        if not self.app.current_ini:return QMessageBox.information(self,"SoulEdit","Choose an INI first.")
        try:
            self.analysis=SpatialReport(self.app.current_ini,self.app.master,self.app.known_bps)
            self.report.setPlainText(self.analysis.as_text()+"\n\nMeasuring 70% geometry coverage in the viewer…")
            # Keep the user's current bonfire radius. Reloading here recreated
            # the HTML control at 50m before every analysis.
            if self.viewer.loaded:
                self.viewer.web.page().runJavaScript(
                    self.analysis_script(),
                    self.coverage_ready,
                )
            else:self.viewer.reload_source()
        except Exception as exc:QMessageBox.critical(self,"SoulEdit",str(exc))
    def analysis_script(self):
        hotspots=[{"point":list(obj.point),"total":total,"level":level,"section":obj.section}
                  for obj,total,level in self.analysis.comfort_hotspots]
        payload=json.dumps(hotspots,separators=(",",":"))
        return (f"window.soulEditSetComfortHotspots&&window.soulEditSetComfortHotspots({payload});"
                "window.soulEditAnalyzeBonfireCoverage&&window.soulEditAnalyzeBonfireCoverage()")
    def viewer_loaded(self,ok):
        if ok and self.analysis:QTimer.singleShot(300,lambda:self.viewer.web.page().runJavaScript(self.analysis_script(),self.coverage_ready))
    def coverage_ready(self,result):
        if not self.analysis or not isinstance(result,dict):return
        self.analysis.apply_bonfire_coverage(result); self.report.setPlainText(self.analysis.as_text())


class ArchiveTab(QWidget):
    """Manual visual archives and guarded restoration of rotating backups."""
    def __init__(self, app, viewer):
        super().__init__(); self.app=app; self.viewer=viewer; self.preview_bytes=None; self.entries=[]
        root=QVBoxLayout(self); self.tabs=QTabWidget(); root.addWidget(self.tabs)
        archive=QWidget(); al=QHBoxLayout(archive); left=QVBoxLayout(); al.addLayout(left,1)
        row=QHBoxLayout(); self.source=QLineEdit(); row.addWidget(self.source); row.addWidget(button("Select INI…",self.choose_source)); left.addLayout(row)
        form=QFormLayout(); self.archive_name=QLineEdit(); self.tags=QLineEdit(); self.notes=QTextEdit(); self.notes.setMaximumHeight(110); form.addRow("Archive name",self.archive_name); form.addRow("Tags (comma-separated)",self.tags); form.addRow("Notes",self.notes); left.addLayout(form)
        capture=QHBoxLayout(); capture.addWidget(button("Capture Preview",self.capture)); capture.addWidget(button("Save Without Preview",self.clear_preview)); left.addLayout(capture); left.addWidget(button("Save Archive",self.save_archive)); left.addStretch()
        preview_col=QVBoxLayout(); al.addLayout(preview_col); viewer.setFixedSize(300,300); preview_col.addWidget(viewer,0,Qt.AlignCenter); preview_col.addWidget(QLabel("Preview: structures and bonfires only"),0,Qt.AlignCenter); cut=QSlider(Qt.Horizontal); cut.setRange(-50,200); cut.setValue(200); cut.valueChanged.connect(lambda v:viewer.web.page().runJavaScript(f"document.getElementById('cut').value={v/10};requestDraw()")); edge=QSlider(Qt.Horizontal); edge.setRange(20,100); edge.setValue(55); edge.valueChanged.connect(lambda v:viewer.web.page().runJavaScript(f"document.getElementById('edgeStrength').value={v};requestDraw()")); preview_col.addWidget(QLabel("Cutaway height")); preview_col.addWidget(cut); preview_col.addWidget(QLabel("Edge thickness")); preview_col.addWidget(edge)
        self.tabs.addTab(archive,"Base Archive")
        restore=QWidget(); rl=QHBoxLayout(restore); self.archive_list=QListWidget(); self.archive_list.currentRowChanged.connect(self.show_entry); rl.addWidget(self.archive_list,1); detail=QVBoxLayout(); rl.addLayout(detail,2); self.preview=QLabel("No preview"); self.preview.setAlignment(Qt.AlignCenter); self.preview.setFixedSize(300,300); detail.addWidget(self.preview); self.archive_info=QTextBrowser(); detail.addWidget(self.archive_info,1); actions=QHBoxLayout(); actions.addWidget(button("Restore To…",self.restore)); actions.addWidget(button("Delete",self.delete)); actions.addStretch(); detail.addLayout(actions)
        self.tabs.addTab(restore,"Base Restore")
        for label in ("Airship Archive","Airship Restore"):
            page=QWidget(); pl=QVBoxLayout(page); pl.addWidget(QLabel("Reserved for SoulEdit V2.x airship support.")); pl.addStretch(); index=self.tabs.addTab(page,label); self.tabs.setTabEnabled(index,False)
        self.tabs.currentChanged.connect(lambda _:self.refresh())
    def choose_source(self):
        path,_=QFileDialog.getOpenFileName(self,"Select blueprint to archive",self.app.default_ini_folder(),"INI files (*.ini)")
        if path:self.source.setText(path); self.archive_name.setText(Path(path).stem); self.app.open_ini(Path(path)); self.viewer.reload_source()
    def capture(self):
        image=self.viewer.web.grab(); data=QByteArray(); buf=QBuffer(data); buf.open(QIODevice.WriteOnly); image.save(buf,"PNG"); self.preview_bytes=bytes(data); QMessageBox.information(self,"Blueprint Archive","Current 300×300 viewer angle captured.")
    def clear_preview(self):self.preview_bytes=None; QMessageBox.information(self,"Blueprint Archive","The archive will be saved without a preview.")
    def save_archive(self):
        try:
            source=Path(self.source.text()); output=create_archive(source,self.app.data_paths["base_archive"],name=self.archive_name.text(),notes=self.notes.toPlainText(),tags=self.tags.text(),preview=self.preview_bytes,app_version="1.1.0"); self.refresh(); QMessageBox.information(self,"Blueprint Archive",f"Archived as {output.name}")
        except Exception as exc:QMessageBox.critical(self,"Blueprint Archive",str(exc))
    def refresh(self):
        self.entries=list_archives(self.app.data_paths["base_archive"],self.app.data_paths["base_backup"]); self.archive_list.clear()
        for entry in self.entries:
            meta=entry.metadata; prefix="* AUTO BACKUP — " if meta.get("archive_type")=="automatic" else ""; self.archive_list.addItem(prefix+meta.get("name",entry.path.stem))
    def show_entry(self,row):
        if row<0 or row>=len(self.entries):return
        entry=self.entries[row]; m=entry.metadata
        self.archive_info.setPlainText("\n".join((f"Archive name: {m.get('name','')}",f"Original INI: {m.get('original_filename','')}",f"Type: {m.get('archive_type','')}",f"Archived: {m.get('archived_utc','')}",f"Objects: {m.get('object_count',0)}",f"Source size: {m.get('source_size',0):,} bytes",f"Tags: {', '.join(m.get('tags',[]))}",f"Notes: {m.get('notes','')}","Integrity: verified")))
        if entry.preview:
            pix=QPixmap(); pix.loadFromData(entry.preview); self.preview.setPixmap(pix.scaled(300,300,Qt.KeepAspectRatio,Qt.SmoothTransformation)); self.preview.setText("")
        else:self.preview.clear(); self.preview.setText("No preview captured")
    def restore(self):
        row=self.archive_list.currentRow()
        if row<0:return
        entry=self.entries[row]; suggested=str(Path(self.app.default_ini_folder())/entry.metadata.get("original_filename","Restored.ini")); path,_=QFileDialog.getSaveFileName(self,"Restore archived blueprint",suggested,"INI files (*.ini)")
        if not path:return
        overwrite=Path(path).exists()
        if overwrite and QMessageBox.warning(self,"Replace blueprint?","The destination exists. SoulEdit will automatically back it up before replacement. Continue?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        try:restore_archive(entry,Path(path),self.app.data_paths,overwrite=overwrite); self.app.open_ini(Path(path)); QMessageBox.information(self,"Blueprint Archive","Blueprint restored and verified.")
        except Exception as exc:QMessageBox.critical(self,"Blueprint Archive",str(exc))
    def delete(self):
        row=self.archive_list.currentRow()
        if row<0:return
        entry=self.entries[row]
        if QMessageBox.warning(self,"Delete archive?",f"Permanently delete {entry.path.name}?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:entry.path.unlink(); self.refresh()


class ChestLogicEditor(QDialog):
    def __init__(self,app):
        super().__init__(app); self.app=app; self.setWindowTitle("Custom Chest Logic Editor"); self.resize(1180,720); self.data=deepcopy(app.builtin_storage.data); self.asset_overrides={}; self.loaded_key=None
        if app.custom_logic_path.is_file():
            try:
                saved=json.loads(app.custom_logic_path.read_text(encoding="utf-8")); self.data["categories"].update(saved.get("categories",{})); self.asset_overrides=saved.get("assets",{})
            except (OSError,ValueError):pass
        self.clipboard=[]; root=QHBoxLayout(self)
        left=QVBoxLayout(); root.addLayout(left,1); self.categories=QListWidget(); self.categories.currentItemChanged.connect(self.load_category); left.addWidget(self.categories); self.experimental=QCheckBox("I understand categories above 15 require compatible mods"); left.addWidget(self.experimental); left.addWidget(button("Add Experimental Category",self.add_category))
        right=QVBoxLayout(); root.addLayout(right,4); self.search=QLineEdit(); self.search.setPlaceholderText("Search this category"); self.search.textChanged.connect(lambda:self.load_category(self.categories.currentItem())); right.addWidget(self.search)
        self.table=QTableWidget(0,6); self.table.setHorizontalHeaderLabels(["Icon","English Name","Blueprint path","Position","Order","Delete"]); self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch); self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch); right.addWidget(self.table)
        tools=QHBoxLayout();
        for title,fn in (("Copy",self.copy),("Cut",self.cut),("Paste",self.paste),("Move Up",lambda:self.move(-1)),("Move Down",lambda:self.move(1)),("Choose Icon",self.choose_icon),("Delete",self.remove),("Add Entry",self.add_entry)):tools.addWidget(button(title,fn))
        tools.addStretch(); right.addLayout(tools); buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.save); buttons.rejected.connect(self.reject); right.addWidget(buttons); self.populate_categories()
    def populate_categories(self):
        current=self.categories.currentItem().data(Qt.UserRole) if self.categories.currentItem() else None; self.categories.clear()
        for key in sorted(map(int,self.data["categories"])):
            item=QListWidgetItem(f"{key} — {self.data['categories'][str(key)]['name']}"); item.setData(Qt.UserRole,key)
            if key in {8,15}:
                item.setFlags(Qt.NoItemFlags); item.setForeground(QBrush(QColor("#7f8790"))); item.setToolTip("Reserved global/Unsorted category; custom editing is disabled.")
            self.categories.addItem(item)
            if key==current:self.categories.setCurrentItem(item)
        if self.categories.currentRow()<0:self.categories.setCurrentRow(0)
    def current_key(self):return self.categories.currentItem().data(Qt.UserRole) if self.categories.currentItem() else None
    def load_category(self,item,*_):
        if not item:return
        self.commit_table()
        key=item.data(Qt.UserRole); rows=list(self.data["categories"][str(key)]["items"].items()); query=self.search.text().casefold(); self.table.setRowCount(0)
        for pos,name in rows:
            asset=self.app.item_assets.records.get((key,int(pos))); custom=self.asset_overrides.get(f"{key}:{pos}",{}); path=custom.get("blueprint") or (asset.unreal_class if asset else ""); icon=custom.get("icon") or (str(self.app.item_assets.icon_path(key,int(pos))) if asset else str(self.app.root/"assets"/"T_UE4Logo_Mask.webp")); name=custom.get("name") or name
            if query and query not in (name+" "+(path or "")).casefold():continue
            row=self.table.rowCount(); self.table.insertRow(row); icon_item=QTableWidgetItem(Path(icon).name); icon_item.setIcon(QIcon(icon)); icon_item.setData(Qt.UserRole,icon); self.table.setItem(row,0,icon_item); self.table.setItem(row,1,QTableWidgetItem(name)); self.table.setItem(row,2,QTableWidgetItem(path or "")); self.table.setItem(row,3,QTableWidgetItem(pos))
            order=QWidget(); ol=QHBoxLayout(order); ol.setContentsMargins(4,2,4,2); ol.setSpacing(10)
            up=button("▲",lambda _=False,p=int(pos):self.move_position(p,-1)); down=button("▼",lambda _=False,p=int(pos):self.move_position(p,1))
            for control in (up,down):control.setMinimumSize(44,32)
            ol.addWidget(up); ol.addWidget(down); self.table.setCellWidget(row,4,order); self.table.setItem(row,5,QTableWidgetItem("×")); self.table.setRowHeight(row,38)
        self.loaded_key=key
    def commit_table(self):
        if self.loaded_key is None:return
        items=self.data["categories"][str(self.loaded_key)]["items"]
        for row in range(self.table.rowCount()):
            pos=self.table.item(row,3).text(); name=self.table.item(row,1).text().strip(); path=self.table.item(row,2).text().strip(); icon=self.table.item(row,0).data(Qt.UserRole) or ""
            if name:items[pos]=name
            self.asset_overrides[f"{self.loaded_key}:{pos}"]={"name":name,"blueprint":path,"icon":icon}
    def selected_positions(self):return sorted((int(self.table.item(i,3).text()) for i in {x.row() for x in self.table.selectedIndexes()}))
    def copy(self):
        self.commit_table(); key=self.current_key(); items=self.data["categories"][str(key)]["items"]; self.clipboard=[{"name":items[str(p)],**self.asset_overrides.get(f"{key}:{p}",{})} for p in self.selected_positions() if str(p) in items]
    def cut(self):self.copy(); self.remove()
    def paste(self):
        items=self.data["categories"][str(self.current_key())]["items"]
        for entry in self.clipboard:
            pos=str(len(items)); items[pos]=entry.get("name","New Item"); self.asset_overrides[f"{self.current_key()}:{pos}"]=dict(entry)
        self.load_category(self.categories.currentItem())
    def move(self,delta):
        selected=self.selected_positions()
        if len(selected)!=1:return
        p=selected[0]; q=p+delta; items=self.data["categories"][str(self.current_key())]["items"]
        if str(q) in items:items[str(p)],items[str(q)]=items[str(q)],items[str(p)]; self.load_category(self.categories.currentItem()); self.table.selectRow(q)
    def move_position(self,position,delta):
        self.table.clearSelection()
        for row in range(self.table.rowCount()):
            if int(self.table.item(row,3).text())==position:self.table.selectRow(row); break
        self.move(delta)
    def remove(self):
        selected=set(self.selected_positions()); items=self.data["categories"][str(self.current_key())]["items"]; remaining=[v for k,v in sorted(items.items(),key=lambda x:int(x[0])) if int(k) not in selected]; self.data["categories"][str(self.current_key())]["items"]={str(i):v for i,v in enumerate(remaining)}; self.load_category(self.categories.currentItem())
    def add_entry(self):
        name,ok=QInputDialog.getText(self,"Add chest item","English display name")
        if ok and name:self.data["categories"][str(self.current_key())]["items"][str(len(self.data["categories"][str(self.current_key())]["items"]))]=name; self.load_category(self.categories.currentItem())
    def choose_icon(self):
        rows={x.row() for x in self.table.selectedIndexes()}
        if len(rows)!=1:return
        path,_=QFileDialog.getOpenFileName(self,"Choose item icon","","Images (*.png *.webp *.jpg *.jpeg)")
        if not path:return
        target_dir=self.app.data_paths["config"] / "custom-icons"; target_dir.mkdir(parents=True,exist_ok=True); target=target_dir/Path(path).name; shutil.copy2(path,target); row=next(iter(rows)); cell=self.table.item(row,0); cell.setText(target.name); cell.setIcon(QIcon(str(target))); cell.setData(Qt.UserRole,str(target))
    def add_category(self):
        if not self.experimental.isChecked():return QMessageBox.warning(self,"Experimental category","Acknowledge the mod requirement first.")
        key=max(map(int,self.data["categories"]))+1; name,ok=QInputDialog.getText(self,"Experimental category","Category name")
        if ok and name:self.data["categories"][str(key)]={"name":name,"selectable":True,"items":{}}; self.populate_categories()
    def save(self):
        self.commit_table(); built=self.app.builtin_storage.data["categories"]; changed={k:v for k,v in self.data["categories"].items() if k not in built or v!=built[k]}; payload={"format_version":1,"categories":changed,"assets":self.asset_overrides}; self.app.custom_logic_path.parent.mkdir(parents=True,exist_ok=True)
        temporary=self.app.custom_logic_path.with_suffix(".json.tmp"); temporary.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        try:StorageCatalog.load(self.app.root/"storage_catalog.json",temporary)
        except Exception as exc:temporary.unlink(missing_ok=True); return QMessageBox.critical(self,"Invalid custom chest logic",str(exc))
        if self.app.custom_logic_path.exists():
            backups=self.app.data_paths["config"] / "chest-logic-backups"; backups.mkdir(parents=True,exist_ok=True); shutil.copy2(self.app.custom_logic_path,backups/f"custom_chest_logic-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json")
        os.replace(temporary,self.app.custom_logic_path); self.accept()


class SettingsTab(QWidget):
    def __init__(self,app):
        super().__init__(); self.app=app; root=QVBoxLayout(self)
        locations=QGroupBox("File locations"); form=QFormLayout(locations); root.addWidget(locations); self.custom_folder=QCheckBox("Use custom INI opening folder"); self.custom_folder.setChecked(app.settings.value("useCustomIniFolder",False,type=bool)); form.addRow(self.custom_folder); row=QHBoxLayout(); self.folder=QLineEdit(app.settings.value("customIniFolder","")); row.addWidget(self.folder); row.addWidget(button("Browse…",self.browse)); form.addRow("Base INI folder",row); air=QLineEdit(app.settings.value("airshipDataFolder","")); air.setEnabled(False); air.setPlaceholderText("Reserved until Airship Blueprint Editor implementation"); form.addRow("Airship .data folder",air); form.addRow(button("Open Blueprint Archive Folder",lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(app.data_paths["root"] / "BlueprintArchive")))))
        custom=QGroupBox("Advanced custom chest logic"); cl=QHBoxLayout(custom); root.addWidget(custom); self.use_custom=QCheckBox("Use custom Chest Logic"); self.use_custom.setChecked(app.settings.value("useCustomChestLogic",False,type=bool)); cl.addWidget(self.use_custom); cl.addWidget(button("Open Chest Logic Editor",self.open_logic)); cl.addWidget(button("Apply Changes and Restart SoulEdit",self.apply_restart)); cl.addStretch()
        reset=QGroupBox("Reset and recovery"); rr=QHBoxLayout(reset); root.addWidget(reset); rr.addWidget(button("Reset Settings and Caches",lambda:self.reset(False))); rr.addWidget(button("Erase All SoulEdit App Data",lambda:self.reset(True))); rr.addStretch(); root.addStretch()
        self.custom_folder.toggled.connect(lambda v:app.settings.setValue("useCustomIniFolder",v)); self.folder.editingFinished.connect(lambda:app.settings.setValue("customIniFolder",self.folder.text()))
    def browse(self):
        path=QFileDialog.getExistingDirectory(self,"Select default Base INI folder",self.folder.text())
        if path:self.folder.setText(path); self.app.settings.setValue("customIniFolder",path)
    def open_logic(self):
        warning=QMessageBox(self); warning.setWindowTitle("Advanced Custom Chest Logic"); warning.setIcon(QMessageBox.Warning); warning.setText("This editor changes how SoulEdit interprets chest categories, item positions, and disallowed-item lists."); warning.setInformativeText("Incorrect or outdated mappings can display the wrong items or apply unintended restrictions. Standard logic remains available by disabling custom logic and restarting. You must acknowledge this warning every time."); acknowledge=QCheckBox("I understand that incorrect custom chest logic can cause unintended chest edits."); warning.setCheckBox(acknowledge); proceed=warning.addButton("Continue to Editor",QMessageBox.AcceptRole); warning.addButton(QMessageBox.Cancel); proceed.setEnabled(False); acknowledge.toggled.connect(proceed.setEnabled); warning.exec()
        if warning.clickedButton() is proceed:ChestLogicEditor(self.app).exec()
    def apply_restart(self):
        if self.use_custom.isChecked() and not self.app.custom_logic_path.exists():return QMessageBox.warning(self,"Custom Chest Logic","Create and save custom logic before enabling it.")
        if self.use_custom.isChecked():
            try:StorageCatalog.load(self.app.root/"storage_catalog.json",self.app.custom_logic_path)
            except Exception as exc:return QMessageBox.critical(self,"Custom Chest Logic",f"Validation failed; SoulEdit was not restarted.\n\n{exc}")
        self.app.settings.setValue("useCustomChestLogic",self.use_custom.isChecked())
        if QMessageBox.question(self,"Restart SoulEdit","Validate settings and restart SoulEdit now?") == QMessageBox.Yes:self.app.restart()
    def reset(self,erase):
        text="ERASE ALL SoulEdit application data, including archives and backups?" if erase else "Reset settings, caches, logs, and temporary data? Archives and backups will be preserved."
        if QMessageBox.warning(self,"Reset SoulEdit",text,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        phrase,ok=QInputDialog.getText(self,"Confirm reset","Type RESET SOULEDIT to continue")
        if ok and phrase=="RESET SOULEDIT":self.app.resetting=True; reset_app_data(self.app.data_paths,erase); self.app.close()


class PortraitLabel(QLabel):
    def __init__(self,path):
        super().__init__(); self.source=QPixmap(str(path)); self.setAlignment(Qt.AlignCenter)
        self.setMinimumWidth(300); self.setMaximumWidth(410); self.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Expanding)
        self.setStyleSheet("background:#10151b; border:1px solid #33404a;")
    def sizeHint(self):return QSize(360,680)
    def minimumSizeHint(self):return QSize(300,360)
    def paintEvent(self,event):
        painter=QPainter(self); painter.fillRect(self.rect(),QColor("#10151b"))
        if not self.source.isNull() and self.width()>1 and self.height()>1:
            target_ratio=self.width()/self.height(); source_ratio=self.source.width()/self.source.height()
            if source_ratio>target_ratio:
                crop_w=int(self.source.height()*target_ratio); source_rect=self.source.rect(); source_rect.setLeft((self.source.width()-crop_w)//2); source_rect.setWidth(crop_w)
            else:
                crop_h=int(self.source.width()/target_ratio); source_rect=self.source.rect(); source_rect.setTop((self.source.height()-crop_h)//2); source_rect.setHeight(crop_h)
            painter.setRenderHint(QPainter.SmoothPixmapTransform); painter.drawPixmap(self.rect(),self.source,source_rect)
        painter.end()


class AboutTab(QWidget):
    def __init__(self,app):
        super().__init__(); self.app=app; root=QHBoxLayout(self); art=PortraitLabel(app.root/"assets"/"SoulEdit_Merlin.png"); root.addWidget(art); right=QVBoxLayout(); root.addLayout(right,2)
        logo=QLabel(); logo.setAlignment(Qt.AlignCenter); logo.setPixmap(QPixmap(str(app.root/"assets"/"SoulEdit_Splash.png")).scaled(680,230,Qt.KeepAspectRatio,Qt.SmoothTransformation)); right.addWidget(logo)
        text=QTextBrowser(); text.setOpenExternalLinks(True)
        text.setHtml("""<h1>About SoulEdit</h1>
<p>SoulEdit began as a personal tool for cataloging and visualizing Soulmask bases. What started as a way to restore an older base's wooden, tribal character grew into bulk tier conversion, storage organization, dye control, 3D inspection, world-object identification, and spatial analysis.</p>
<p>Its purpose is to make complex blueprint editing visual, understandable, and efficient. Its long-term direction includes expanded airship editing and a complete offline blueprint and prefab-building environment.</p>
<h2>Acknowledgements</h2><p>Created with substantial assistance from OpenAI and ChatGPT. Special thanks to <b>saraserenity</b> for exceptional cataloging of Soulmask data, assets, and internal pathways.</p>
<h2>Project</h2><p><b>Creator:</b> Merlin<br><b>Discord:</b> merlin.of.avalon<br><b>GitHub:</b> <a href='https://github.com/Merlin8800'>github.com/Merlin8800</a><br><b>Version:</b> 1.1.0</p>
<h2>Important Notice</h2><small>SoulEdit is an independent community utility and is not affiliated with or endorsed by Soulmask's developers, publishers, or rights holders. Soulmask and related intellectual property remain the property of their owners.<br><br>INI editing carries risk. Game updates, DLC, servers, mods, and internal data changes can make mappings incomplete or inaccurate. Always retain an unmodified backup. SoulEdit is provided without warranty; users are responsible for reviewing output and any resulting data loss, corruption, incompatibility, or in-game behavior.</small>""")
        right.addWidget(text,1)
        controls=QHBoxLayout(); self.mute=QCheckBox("Mute music"); self.mute.setChecked(app.settings.value("aboutMuted",True,type=bool)); self.mute.toggled.connect(self.set_muted); controls.addWidget(QLabel("♪ Ancient Circuit")); controls.addWidget(self.mute); controls.addStretch(); right.addLayout(controls)
        # Delay multimedia creation until the About tab actually needs audio.
        # This avoids probing Windows Media Foundation during normal startup.
        self.audio=None; self.player=None; self.fade_target=0.0; self.fade=QTimer(self); self.fade.setInterval(40); self.fade.timeout.connect(self.fade_step); self.set_muted(self.mute.isChecked())
    def _ensure_player(self):
        if self.player is not None:return
        self.audio=QAudioOutput(); self.audio.setVolume(0); self.audio.setMuted(self.mute.isChecked())
        self.player=QMediaPlayer(); self.player.setAudioOutput(self.audio); self.player.setSource(QUrl.fromLocalFile(str(self.app.root/"assets"/"Ancient Circuit.ogg"))); self.player.mediaStatusChanged.connect(self.loop)
    def set_muted(self,value):
        if self.audio is not None:self.audio.setMuted(value)
        self.app.settings.setValue("aboutMuted",value)
        if not value and self.app.tabs.currentWidget() is self:self.activate(True)
    def activate(self,active):
        self.fade_target=.18 if active and not self.mute.isChecked() else 0
        if self.fade_target:self._ensure_player(); self.player.play()
        if self.player is None:return
        self.fade.start()
    def fade_step(self):
        if self.audio is None or self.player is None:self.fade.stop(); return
        current=self.audio.volume(); step=.015
        next_value=min(self.fade_target,current+step) if current<self.fade_target else max(self.fade_target,current-step)
        self.audio.setVolume(next_value)
        if abs(next_value-self.fade_target)<.001:
            self.fade.stop()
            if self.fade_target==0:self.player.pause()
    def loop(self,status):
        if self.player is not None and status==QMediaPlayer.EndOfMedia:self.player.setPosition(0); self.player.play()
