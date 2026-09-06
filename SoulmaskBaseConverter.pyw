from __future__ import annotations

from collections import Counter
from pathlib import Path
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from object_catalog import IGNORED_OBJECTS, QOL_OBJECTS, BONFIRES, upgrade_target
from storage_core import StorageCatalog
from storage_ui import StorageEditor
from item_assets import ItemAssetCatalog
from free_view import FreeViewPanel
from startup import StartupSplash, set_app_icon

from converter_core import (
    ConverterError,
    IniDocument,
    MappingCatalog,
    METAL_CHEST_CLASS,
    WOODEN_CHEST_CLASS,
    analyze_compatibility,
    convert_file,
)


APP_NAME = "SoulEdit — Blueprint Editor for Soulmask"
VERSION = "0.9.3"
BUILD_CHANNEL = "Provisional Free View Merge Beta"
MONKEY_NEST_CLASS = "BP_JianZhu_HouZiChuWuWo"


def resource_path(name: str) -> Path:
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return root / name


def user_catalog_path() -> Path:
    appdata = os.environ.get("APPDATA")
    root = Path(appdata) if appdata else Path.home() / ".config"
    return root / "SoulmaskBaseConverter" / "catalog.json"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.withdraw()
        set_app_icon(self)
        self.splash = StartupSplash(self, minimum=2.0)
        self.after(0, self._start)

    def _start(self):
        try:
            self._initialize()
            self.splash.ready(self.deiconify)
        except Exception as exc:
            # Callback exceptions otherwise bypass the __main__ error handler.
            self.splash.close()
            messagebox.showerror(APP_NAME, f"Could not start the editor:\n\n{exc}", parent=self)
            self.destroy()

    def _initialize(self):
        self.title(f"{APP_NAME} {VERSION} — {BUILD_CHANNEL}")
        self.geometry("1280x900")
        self.minsize(1080, 780)
        self.catalog_file = user_catalog_path()
        self.catalog = MappingCatalog.load(resource_path("mapping_catalog.json"), self.catalog_file)
        self.storage_catalog = StorageCatalog.load()
        self.item_assets = ItemAssetCatalog.load(self.storage_catalog)

        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.target_var = tk.StringVar()
        self.convert_structures_var = tk.BooleanVar(value=True)
        self.small_chest_var = tk.StringVar(value="Unchanged")
        self.large_chest_var = tk.StringVar(value="Unchanged")
        self.chest_labels = {pair: {"Unchanged": None, **{
            self.storage_catalog.classes[cl]["default_name"]: cl
            for cl in members}} for pair, members in self.storage_catalog.data["chest_pairs"].items()}
        self.statue_var = tk.StringVar(value="Unchanged")
        self.bonfire_var = tk.StringVar(value="Unchanged")
        self.unsupported_policy_var = tk.StringVar(value="Keep unchanged (recommended)")
        self.remove_monkey_var = tk.BooleanVar(value=True)
        self.include_dlc_var = tk.BooleanVar(value=False)
        self.include_beta_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value="Ready. Select a Soulmask building-transfer INI.")

        self._build_ui()
        self._refresh_tiers()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _close(self):
        if not self.storage_editor.can_discard():
            return
        # A populated category owns hundreds of widgets and PhotoImages. Hide
        # the root before Tcl tears those down so Windows never paints the
        # destruction one child at a time.
        try:
            self.withdraw()
            self.update_idletasks()
        except tk.TclError:
            pass
        try:
            self.free_view.shutdown()
        except Exception:
            pass
        try:
            self.storage_editor.shutdown()
        except Exception:
            pass  # Cleanup must never prevent the root from closing.
        try:
            self.splash.close()
        except Exception:
            pass
        # End mainloop independently of whether Tcl can fully destroy every
        # image-backed child widget.  Without this, a failed destroy leaves a
        # withdrawn but live frozen process behind.
        try:
            self.quit()
        except tk.TclError:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass

    def _build_ui(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        outer = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(outer, text="Tier & object conversions")
        self.storage_editor = StorageEditor(self.notebook, self.storage_catalog, self.item_assets, self.input_var.get)
        self.notebook.add(self.storage_editor, text="Storage editor")
        self.free_view = FreeViewPanel(
            self.notebook,
            resource_path("."),
            self.input_var.get,
            self.input_var.set,
        )
        self.notebook.add(self.free_view, text="Free View (Beta)")
        outer.columnconfigure(1, weight=1)
        outer.rowconfigure(9, weight=1)

        title = ttk.Label(outer, text=APP_NAME, font=("Segoe UI", 18, "bold"))
        title.grid(row=0, column=0, columnspan=3, sticky="w")
        subtitle = ttk.Label(
            outer,
            text="Safely convert verified Soulmask structure classes between material tiers.",
        )
        subtitle.grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 16))

        ttk.Label(outer, text="Source INI").grid(row=2, column=0, sticky="w", padx=(0, 10))
        ttk.Entry(outer, textvariable=self.input_var).grid(row=2, column=1, sticky="ew")
        ttk.Button(outer, text="Browse…", command=self._browse_input).grid(row=2, column=2, padx=(8, 0))

        ttk.Label(outer, text="Output INI").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=(8, 0))
        ttk.Entry(outer, textvariable=self.output_var).grid(row=3, column=1, sticky="ew", pady=(8, 0))
        ttk.Button(outer, text="Browse…", command=self._browse_output).grid(row=3, column=2, padx=(8, 0), pady=(8, 0))

        ttk.Label(outer, text="Target tier").grid(row=4, column=0, sticky="w", padx=(0, 10), pady=(12, 0))
        self.target_box = ttk.Combobox(outer, textvariable=self.target_var, state="readonly")
        self.target_box.grid(row=4, column=1, sticky="w", pady=(12, 0))
        ttk.Button(outer, text="Import tier reference…", command=self._import_reference).grid(
            row=4, column=2, padx=(8, 0), pady=(12, 0)
        )

        availability = ttk.LabelFrame(outer, text="Optional game content", padding=8)
        availability.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        ttk.Checkbutton(
            availability,
            text="Include Shifting Sands DLC Sets",
            variable=self.include_dlc_var,
            command=self._refresh_tiers,
        ).pack(side="left")
        ttk.Checkbutton(
            availability,
            text="Include Public Test Beta Sets",
            variable=self.include_beta_var,
            command=self._refresh_tiers,
        ).pack(side="left", padx=(24, 0))

        modes = ttk.LabelFrame(outer, text="Conversions", padding=8)
        modes.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        ttk.Checkbutton(
            modes,
            text="Convert structural material tier",
            variable=self.convert_structures_var,
            command=self._toggle_structures,
        ).grid(row=0, column=0, sticky="w")
        for row, pair, label, var in (
                (1, "small", "Thatch Box ↔ Small Wooden Chest →", self.small_chest_var),
                (2, "large", "Wooden Chest ↔ Metal Chest →", self.large_chest_var)):
            ttk.Label(modes, text=label).grid(row=row, column=0, sticky="w", pady=4)
            ttk.Combobox(modes, textvariable=var, state="readonly", width=26,
                         values=tuple(self.chest_labels[pair])).grid(row=row, column=1, sticky="w", padx=(24, 0))
        ttk.Label(modes, text="Change all Statues of God to →").grid(row=3, column=0, sticky="w", pady=6)
        ttk.Combobox(modes, textvariable=self.statue_var, state="readonly",
                     values=("Unchanged", "Level 1", "Level 2", "Level 3", "Level 4", "Level 5"),
                     width=26).grid(row=3, column=1, sticky="w", padx=(24, 0))
        ttk.Label(modes, text="Change all bonfire ranks to →").grid(row=4, column=0, sticky="w")
        ttk.Combobox(modes, textvariable=self.bonfire_var, state="readonly",
                     values=("Unchanged", *(item[2] for item in BONFIRES.values())),
                     width=26).grid(row=4, column=1, sticky="w", padx=(24, 0))
        ttk.Label(modes, text="Selected ranks apply to all matching objects, upgrading or downgrading. Unchanged leaves that family alone.").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))

        options = ttk.Frame(outer)
        options.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(12, 12))
        ttk.Checkbutton(
            options,
            text="Remove accidentally captured Monkey Storage Nest objects",
            variable=self.remove_monkey_var,
        ).pack(side="left")
        ttk.Label(options, text="Unsupported tier pieces:").pack(side="left", padx=(24, 6))
        self.unsupported_box = ttk.Combobox(
            options,
            textvariable=self.unsupported_policy_var,
            state="readonly",
            width=28,
            values=(
                "Keep unchanged (recommended)",
                "Remove unsupported pieces",
                "Cancel if any are unsupported",
            ),
        )
        self.unsupported_box.pack(side="left")

        actions = ttk.Frame(outer)
        actions.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(0, 12))
        ttk.Button(actions, text="Analyze", command=self._analyze).pack(side="left")
        ttk.Button(actions, text="Convert and validate", command=self._convert).pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="Open output folder", command=self._open_output_folder).pack(side="left", padx=(8, 0))

        log_frame = ttk.LabelFrame(outer, text="Analysis and conversion report", padding=8)
        log_frame.grid(row=9, column=0, columnspan=3, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = tk.Text(log_frame, wrap="word", font=("Consolas", 10), state="disabled")
        self.log.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(log_frame, command=self.log.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=scroll.set)

        ttk.Label(outer, textvariable=self.status_var, relief="sunken", anchor="w").grid(
            row=10, column=0, columnspan=3, sticky="ew", pady=(10, 0)
        )

    def _refresh_tiers(self) -> None:
        tiers = [tier for tier in self.catalog.tiers if tier not in {"Sandstone", "Carvestone"}]
        if self.include_dlc_var.get():
            if "Sandstone" in self.catalog.tiers:
                tiers.append("Sandstone")
            if self.include_beta_var.get() and "Carvestone" in self.catalog.tiers:
                tiers.append("Carvestone")
        self.target_box["values"] = tiers
        if self.target_var.get() not in tiers and tiers:
            self.target_var.set("Wood" if "Wood" in tiers else tiers[0])

    def _toggle_structures(self) -> None:
        enabled = self.convert_structures_var.get()
        self.target_box.configure(state="readonly" if enabled else "disabled")
        self.unsupported_box.configure(state="readonly" if enabled else "disabled")

    def _qol_targets(self):
        statue = None if self.statue_var.get() == "Unchanged" else int(self.statue_var.get().split()[-1])
        bonfire = next((level for level, item in BONFIRES.items() if item[2] == self.bonfire_var.get()), None)
        return statue, bonfire

    def _chest_targets(self):
        return (self.chest_labels["small"][self.small_chest_var.get()],
                self.chest_labels["large"][self.large_chest_var.get()])

    def _write_log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("1.0", text)
        self.log.configure(state="disabled")

    def _browse_input(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Soulmask building-transfer INI",
            filetypes=[("INI files", "*.ini"), ("All files", "*.*")],
        )
        if not path:
            return
        source = Path(path)
        self.input_var.set(str(source))
        target = self.target_var.get() or "Converted"
        self.output_var.set(str(source.with_name(f"{source.stem}-to-{target}{source.suffix}")))
        self._analyze()

    def _browse_output(self) -> None:
        source = Path(self.input_var.get()) if self.input_var.get() else Path("Converted.ini")
        path = filedialog.asksaveasfilename(
            title="Save converted INI",
            initialdir=str(source.parent),
            initialfile=self.output_var.get() and Path(self.output_var.get()).name or f"{source.stem}-Converted.ini",
            defaultextension=".ini",
            filetypes=[("INI files", "*.ini"), ("All files", "*.*")],
        )
        if path:
            self.output_var.set(path)

    def _source_path(self) -> Path:
        if not self.input_var.get():
            raise ConverterError("Select a source INI first.")
        path = Path(self.input_var.get())
        if not path.is_file():
            raise ConverterError("The selected source INI does not exist.")
        return path

    def _analyze(self) -> None:
        try:
            source = self._source_path()
            document = IniDocument.load(source)
            reverse = self.catalog.reverse_lookup()
            tiers: Counter[str] = Counter()
            recognized: Counter[str] = Counter()
            unknown: Counter[str] = Counter()
            neutral: Counter[str] = Counter()
            ignored: Counter[str] = Counter()
            qol_objects: Counter[str] = Counter()
            upgrades: Counter[str] = Counter()
            chest_changes: Counter[str] = Counter()
            small_target, large_target = self._chest_targets()
            statue_level, bonfire_level = self._qol_targets()
            wooden_chests = 0
            metal_chests = 0
            for record in document.records():
                item = record.fields()
                class_name = item.get("JianZhuClassName", "")
                display = item.get("JianZhuDisplayName") or class_name
                match = reverse.get(class_name)
                if class_name in IGNORED_OBJECTS:
                    ignored[IGNORED_OBJECTS[class_name]] += 1
                elif class_name in QOL_OBJECTS:
                    qol_objects[QOL_OBJECTS[class_name]] += 1
                elif class_name == MONKEY_NEST_CLASS:
                    pass  # Known optional cleanup, not an unidentified structure.
                elif class_name in self.storage_catalog.classes:
                    pass  # Editable storage, not an uncatalogued building.
                elif match:
                    tier, shape = match
                    tiers[tier] += 1
                    recognized[shape] += 1
                elif class_name.startswith(("BP_JianZhu_", "BP_XianJingShuangMen")):
                    unknown[display] += 1
                if class_name == MONKEY_NEST_CLASS:
                    neutral[display] += 1
                if class_name == WOODEN_CHEST_CLASS:
                    wooden_chests += 1
                elif class_name == METAL_CHEST_CLASS:
                    metal_chests += 1
                change = upgrade_target(class_name, statue_level, bonfire_level)
                if change:
                    upgrades[f"{change[0][2]} → {change[1][2]}"] += 1
                chest_change = self.storage_catalog.chest_change(class_name, small_target, large_target)
                if chest_change:
                    chest_changes[f"{chest_change[1]} → {chest_change[2]}"] += 1

            overview = document.overview().fields()
            lines = [
                f"File: {source}",
                f"Objects: {len(document.records())}",
                f"Normal / instanced: {overview.get('NormJianZhuNumber', '?')} / {overview.get('InstJianZhuNumber', '?')}",
                f"Recognized tier structures: {sum(tiers.values())}",
            ]
            lines.extend(f"  {tier}: {count}" for tier, count in sorted(tiers.items()))
            lines.append(f"Recognized shapes: {len(recognized)}")
            lines.append(f"Uncatalogued structure classes: {sum(unknown.values())}")
            lines.append(f"Known objects intentionally unchanged: {sum(ignored.values())}")
            lines.extend(f"  {name}: {count}" for name, count in sorted(ignored.items()))
            if qol_objects:
                lines.append("Recognized statues / bonfires (unchanged unless selected):")
                lines.extend(f"  {name}: {count}" for name, count in sorted(qol_objects.items()))
            if upgrades:
                lines.append("Statue / bonfire rank-change preview:")
                lines.extend(f"  {name}: {count}" for name, count in sorted(upgrades.items()))
            if neutral:
                lines.append(f"Monkey Storage Nest objects detected: {sum(neutral.values())}")
            lines.append(f"Wooden / Metal Chests: {wooden_chests} / {metal_chests}")
            if chest_changes:
                lines.append("Chest-pair conversion preview (stored indices preserved):")
                lines.extend(f"  {name}: {count}" for name, count in sorted(chest_changes.items()))
            lines.extend(("", "A conversion changes only catalogued structures with a verified target."))
            if unknown:
                lines.extend(("", "Uncatalogued structure names (left unchanged):"))
                lines.extend(f"  {name}: {count}" for name, count in sorted(unknown.items()))
            target_tier = self.target_var.get() if self.convert_structures_var.get() else None
            if target_tier is not None:
                compatibility = analyze_compatibility(source, self.catalog, target_tier)
                lines.extend(
                    (
                        "",
                        f"Target-tier preview: {target_tier}",
                        f"Convertible structures: {sum(compatibility.convertible.values())}",
                        f"Unsupported recognized structures: {sum(compatibility.unsupported.values())}",
                    )
                )
                lines.extend(
                    f"  {shape}: {count}"
                    for shape, count in sorted(compatibility.unsupported.items())
                )
            self._write_log("\n".join(lines))
            self.status_var.set("Analysis complete.")
        except (OSError, ValueError, ConverterError) as exc:
            self.status_var.set("Analysis failed.")
            messagebox.showerror(APP_NAME, str(exc), parent=self)

    def _convert(self) -> None:
        try:
            source = self._source_path()
            statue_level, bonfire_level = self._qol_targets()
            small_target, large_target = self._chest_targets()
            target_tier = self.target_var.get() if self.convert_structures_var.get() else None
            if self.convert_structures_var.get() and not target_tier:
                raise ConverterError("Choose a target tier.")
            if (
                target_tier is None
                and small_target is None
                and large_target is None
                and not self.remove_monkey_var.get()
                and statue_level is None
                and bonfire_level is None
            ):
                raise ConverterError("Select at least one conversion or cleanup operation.")
            if not self.output_var.get():
                suffix = f"to-{target_tier}" if target_tier else "QOL"
                self.output_var.set(str(source.with_name(f"{source.stem}-{suffix}.ini")))
            output = Path(self.output_var.get())
            if output.exists() and not messagebox.askyesno(
                APP_NAME,
                f"The output file already exists:\n\n{output}\n\nReplace it?",
                parent=self,
            ):
                return
            policy_labels = {
                "Keep unchanged (recommended)": "keep",
                "Remove unsupported pieces": "remove",
                "Cancel if any are unsupported": "cancel",
            }
            unsupported_policy = policy_labels[self.unsupported_policy_var.get()]
            remove_shapes: set[str] = set()
            compatibility = (
                analyze_compatibility(source, self.catalog, target_tier)
                if target_tier is not None
                else None
            )
            if (
                compatibility is not None
                and
                unsupported_policy == "keep"
                and target_tier == "Wood"
                and compatibility.unsupported.get("barrier pillar", 0)
            ):
                pillar_count = compatibility.unsupported["barrier pillar"]
                choice = messagebox.askyesnocancel(
                    APP_NAME,
                    f"This base contains {pillar_count} Stone/Blackstone barrier pillar "
                    "piece(s), but the Wooden Barrier set has no pillar equivalent.\n\n"
                    "Yes — remove the pillars safely\n"
                    "No — keep them unchanged for manual removal\n"
                    "Cancel — stop the conversion",
                    parent=self,
                )
                if choice is None:
                    return
                if choice:
                    remove_shapes.add("barrier pillar")

            remove = {MONKEY_NEST_CLASS} if self.remove_monkey_var.get() else set()
            if statue_level is not None and not messagebox.askyesno(
                APP_NAME,
                f"Change all Statues of God to level {statue_level}?\n\n"
                "This upgrades or downgrades every statue at a different rank. Levels 2–5 are mode-specific variants. "
                "Test the exported base in a backup world before live use.", parent=self,
            ):
                return
            report = convert_file(
                source,
                output,
                self.catalog,
                target_tier,
                remove,
                unsupported_policy=unsupported_policy,
                remove_unsupported_shapes=remove_shapes,
                small_chest_target=small_target,
                large_chest_target=large_target,
                storage_catalog=self.storage_catalog,
                statue_level=statue_level,
                bonfire_level=bonfire_level,
            )
            report_path = output.with_suffix(".report.txt")
            report_text = report.as_text()
            report_path.write_text(report_text, encoding="utf-8")
            self._write_log(report_text)
            self.status_var.set(f"Conversion complete: {output.name}")
            messagebox.showinfo(
                APP_NAME,
                f"Conversion complete and validated.\n\nINI: {output}\nReport: {report_path}",
                parent=self,
            )
        except (OSError, ValueError, ConverterError) as exc:
            self.status_var.set("Conversion failed; no successful output was produced.")
            messagebox.showerror(APP_NAME, str(exc), parent=self)

    def _import_reference(self) -> None:
        path = filedialog.askopenfilename(
            title="Select one-of-each-piece reference INI",
            filetypes=[("INI files", "*.ini"), ("All files", "*.*")],
        )
        if not path:
            return
        tier = simpledialog.askstring(
            APP_NAME,
            "Enter the material tier exactly as displayed in game\n(example: Stone, Blackstone, Sandstone):",
            parent=self,
        )
        if not tier or not tier.strip():
            return
        tier = tier.strip()
        try:
            count, skipped = self.catalog.import_reference(Path(path), tier)
            self.catalog.save_user_catalog(self.catalog_file)
            self._refresh_tiers()
            message = f"Imported {count} verified {tier} mappings."
            if skipped:
                message += f"\n\n{len(skipped)} ambiguous duplicates were skipped."
            self._write_log(message + ("\n\n" + "\n".join(skipped) if skipped else ""))
            self.status_var.set(message)
            messagebox.showinfo(APP_NAME, message, parent=self)
        except (OSError, ValueError, ConverterError) as exc:
            messagebox.showerror(APP_NAME, str(exc), parent=self)

    def _open_output_folder(self) -> None:
        path_text = self.output_var.get() or self.input_var.get()
        if not path_text:
            messagebox.showinfo(APP_NAME, "Select a file first.", parent=self)
            return
        folder = Path(path_text).resolve().parent
        try:
            if sys.platform == "win32":
                os.startfile(folder)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                os.system(f'open "{folder}"')
            else:
                os.system(f'xdg-open "{folder}"')
        except OSError as exc:
            messagebox.showerror(APP_NAME, str(exc), parent=self)


if __name__ == "__main__":
    try:
        App().mainloop()
    except (OSError, ValueError, ConverterError) as exc:
        messagebox.showerror(APP_NAME, f"Could not start the editor:\n\n{exc}")
    finally:
        # A PyInstaller one-file build has a bootloader parent plus the app
        # child.  Once Tk's event loop ends, terminate the child decisively so
        # the bootloader cannot remain visible in Task Manager.
        if getattr(sys, "frozen", False):
            os._exit(0)
