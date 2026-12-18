"""Storage editor tab. The session owns data; widgets only issue explicit edits."""
from pathlib import Path
from collections import OrderedDict
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

from converter_core import ConverterError
from storage_core import StorageSession


class ItemImageCache:
    """Small LRU of Tk images; source WebPs remain untouched."""
    def __init__(self, limit=700):
        self.limit = limit
        self.images = OrderedDict()

    def get(self, key, path, size):
        cache_key = (key, size)
        if cache_key in self.images:
            self.images.move_to_end(cache_key)
            return self.images[cache_key]
        with Image.open(path) as source:
            image = source.convert("RGBA")
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
        square = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        square.alpha_composite(image, ((size - image.width) // 2, (size - image.height) // 2))
        photo = ImageTk.PhotoImage(square)
        self.images[cache_key] = photo
        while len(self.images) > self.limit:
            self.images.popitem(last=False)
        return photo


class ItemTooltip:
    def __init__(self, owner, cache, delay=2000):
        self.owner = owner
        self.cache = cache
        self.delay = delay
        self.timer = None
        self.window = None

    def schedule(self, widget, category, index, asset, icon_path):
        self.cancel()
        self.timer = widget.after(self.delay, lambda: self.show(widget, category, index, asset, icon_path))

    def cancel(self):
        if self.timer is not None:
            try:
                self.owner.after_cancel(self.timer)
            except tk.TclError:
                pass
            self.timer = None
        if self.window is not None:
            try:
                self.window.destroy()
            except tk.TclError:
                pass
            self.window = None

    def show(self, widget, category, index, asset, icon_path):
        self.timer = None
        if not widget.winfo_exists():
            return
        popup = tk.Toplevel(self.owner)
        self.window = popup
        popup.wm_overrideredirect(True)
        popup.attributes("-topmost", True)
        frame = ttk.Frame(popup, padding=10, relief="solid", borderwidth=1)
        frame.pack(fill="both", expand=True)
        image = self.cache.get((category, index, asset.source_icon_filename), icon_path, 96)
        icon = ttk.Label(frame, image=image)
        icon.image = image
        icon.grid(row=0, column=0, rowspan=5, sticky="n", padx=(0, 10))
        ttk.Label(frame, text=asset.display_name, font=("Segoe UI", 10, "bold"), wraplength=420).grid(row=0, column=1, sticky="w")
        row = 1
        if asset.native_name and asset.native_name != asset.display_name:
            ttk.Label(frame, text=asset.native_name, foreground="#777777").grid(row=row, column=1, sticky="w")
            row += 1
        ttk.Label(frame, text=asset.description or "No description available.", wraplength=420, justify="left").grid(row=row, column=1, sticky="w", pady=(5, 0))
        row += 1
        ttk.Label(frame, text=f"{asset.category} position {index}", foreground="#666666").grid(row=row, column=1, sticky="w", pady=(6, 0))
        row += 1
        if asset.unreal_class:
            ttk.Label(frame, text=asset.unreal_class, wraplength=420, justify="left", foreground="#777777", font=("Consolas", 8)).grid(row=row, column=1, sticky="w")
        popup.update_idletasks()
        x, y = widget.winfo_pointerx() + 18, widget.winfo_pointery() + 18
        width, height = popup.winfo_reqwidth(), popup.winfo_reqheight()
        x = min(x, popup.winfo_screenwidth() - width - 8)
        y = min(y, popup.winfo_screenheight() - height - 8)
        popup.geometry(f"+{max(0, x)}+{max(0, y)}")


class StorageEditor(ttk.Frame):
    def __init__(self, parent, catalog, item_assets, converter_source):
        super().__init__(parent, padding=12)
        self.catalog = catalog
        self.item_assets = item_assets
        self.converter_source = converter_source
        self.session = None
        self.selected = None
        self.schema = None
        self.profile = None
        self.loading = False
        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Choose a source INI, then Scan / load. Nothing is written until Export.")
        self.count_var = tk.StringVar()
        self.identity_var = tk.StringVar(value="Select storage on the left.")
        self.item_status_var = tk.StringVar()
        self.name_count_var = tk.StringVar()
        self.item_vars = {}
        self.item_images = ItemImageCache()
        self.tooltip = ItemTooltip(self, self.item_images)
        self.render_generation = 0
        self.thumbnail_job = None
        self.thumbnail_queue = []
        self.closing = False
        self.category_labels = {key: f"{key} — {value['name']}" for key, value in catalog.categories.items()}
        self.columnconfigure(1, weight=1)
        self.rowconfigure(3, weight=1)
        for row, (label, var, browse) in enumerate((
                ("Source INI", self.input_var, self.browse_source),
                ("Edited INI", self.output_var, self.browse_output))):
            ttk.Label(self, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
            ttk.Entry(self, textvariable=var).grid(row=row, column=1, sticky="ew", pady=4)
            ttk.Button(self, text="Browse…", command=browse).grid(row=row, column=2, padx=(8, 0))
        toolbar = ttk.Frame(self)
        toolbar.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 10))
        ttk.Button(toolbar, text="Scan / load", command=self.load_source).pack(side="left")
        ttk.Button(toolbar, text="Use conversion source", command=self.use_converter_source).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Export edited INI", command=self.export).pack(side="left")
        ttk.Label(toolbar, textvariable=self.count_var).pack(side="right")

        panes = ttk.Panedwindow(self, orient="horizontal")
        panes.grid(row=3, column=0, columnspan=3, sticky="nsew")
        left = ttk.Frame(panes, padding=(0, 0, 8, 0), width=280)
        right = ttk.Frame(panes, padding=(8, 0, 0, 0))
        panes.add(left, weight=1)
        panes.add(right, weight=3)
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="Storage • original INI order").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.tree = ttk.Treeview(left, columns=("section",), selectmode="browse", show="tree headings")
        self.tree.heading("#0", text="Name")
        self.tree.heading("section", text="Section")
        self.tree.column("#0", width=205, minwidth=110)
        self.tree.column("section", width=60, minwidth=50, stretch=False)
        self.tree.grid(row=1, column=0, sticky="nsew")
        ttk.Scrollbar(left, orient="vertical", command=self.tree.yview).grid(row=1, column=1, sticky="ns")
        scroll = left.grid_slaves(row=1, column=1)[0]
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        ttk.Label(left, text="Filter by stored name").grid(row=2, column=0, sticky="w", pady=(8, 2))
        ttk.Entry(left, textvariable=self.search_var).grid(row=3, column=0, columnspan=2, sticky="ew")
        self.search_var.trace_add("write", self.on_search)

        right.columnconfigure(0, weight=1)
        right.rowconfigure(2, weight=1)
        ttk.Label(right, textvariable=self.identity_var, wraplength=650).grid(row=0, column=0, sticky="ew", pady=(0, 8))
        settings = ttk.LabelFrame(right, text="Selected storage", padding=8)
        settings.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text="Sorting category").grid(row=0, column=0, sticky="w")
        ttk.Label(settings, text=f"Name • up to {catalog.name_limit} characters").grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.category_box = ttk.Combobox(settings, textvariable=self.category_var, state="disabled", width=24,
                                       values=tuple(self.category_labels[k] for k in sorted(catalog.categories)))
        self.category_box.grid(row=1, column=0, sticky="ew")
        self.category_box.bind("<<ComboboxSelected>>", self.on_category)
        self.name_entry = ttk.Entry(settings, textvariable=self.name_var, state="disabled")
        self.name_entry.grid(row=1, column=1, sticky="ew", padx=(12, 0))
        self.name_var.trace_add("write", self.name_changed)
        ttk.Label(settings, textvariable=self.name_count_var).grid(row=2, column=1, sticky="e")
        buttons = ttk.Frame(settings)
        buttons.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.apply_button = ttk.Button(buttons, text="Apply name", command=self.apply_name, state="disabled")
        self.apply_button.pack(side="left")
        self.auto_button = ttk.Button(buttons, text="Auto assign name", command=self.auto_name, state="disabled")
        self.auto_button.pack(side="left", padx=5)
        self.copy_button = ttk.Button(buttons, text="Copy schema", command=self.copy_schema, state="disabled")
        self.copy_button.pack(side="left")
        self.paste_button = ttk.Button(buttons, text="Paste schema", command=self.paste_schema, state="disabled")
        self.paste_button.pack(side="left", padx=5)
        profile_buttons = ttk.Frame(settings)
        profile_buttons.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        self.copy_profile_button = ttk.Button(profile_buttons, text="Copy full setup", command=self.copy_profile, state="disabled")
        self.copy_profile_button.pack(side="left")
        self.paste_profile_button = ttk.Button(profile_buttons, text="Paste full setup", command=self.paste_profile, state="disabled")
        self.paste_profile_button.pack(side="left", padx=5)
        ttk.Label(profile_buttons, text="Name + category + allowed items; storage class & placement unchanged.", wraplength=410).pack(side="left", padx=8)
        ttk.Label(settings, text="8 — Unused is unavailable. Tables and Ice Cellars have locked categories and separate copy/paste families.",
                  wraplength=650).grid(row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))

        item_frame = ttk.LabelFrame(right, text="Allowed items • checked = allowed", padding=8)
        item_frame.grid(row=2, column=0, sticky="nsew")
        item_frame.rowconfigure(1, weight=1)
        item_frame.columnconfigure(0, weight=1)
        item_toolbar = ttk.Frame(item_frame)
        item_toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        self.allow_button = ttk.Button(item_toolbar, text="Allow all", command=lambda: self.set_all(True), state="disabled")
        self.allow_button.pack(side="left")
        self.block_button = ttk.Button(item_toolbar, text="Disallow all", command=lambda: self.set_all(False), state="disabled")
        self.block_button.pack(side="left", padx=5)
        self.canvas = tk.Canvas(item_frame, highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(item_frame, orient="vertical", command=self.canvas.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.grid_frame = ttk.Frame(self.canvas)
        self.grid_window = self.canvas.create_window(0, 0, anchor="nw", window=self.grid_frame)
        self.grid_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.grid_window, width=e.width))
        self.bind_wheel(self.canvas)
        self.bind_wheel(self.grid_frame)
        ttk.Label(item_frame, textvariable=self.item_status_var, wraplength=650).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Label(self, textvariable=self.status_var, anchor="w", wraplength=1100).grid(row=4, column=0, columnspan=3, sticky="ew", pady=(10, 0))

    def bind_wheel(self, widget):
        def scroll(event):
            self.tooltip.cancel()
            step = -1 if getattr(event, "num", 0) == 4 else 1 if getattr(event, "num", 0) == 5 else (-1 if event.delta > 0 else 1)
            self.canvas.yview_scroll(step * 3, "units")
            return "break"
        for name in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(name, scroll)

    def error(self, exc):
        self.status_var.set(str(exc))
        messagebox.showerror("Storage editor", str(exc), parent=self)

    def pending_name(self):
        return bool(self.session and self.selected is not None and
                    self.name_var.get() != self.session.fields(self.selected)["JianZhuDisplayName"])

    def can_discard(self):
        if self.session and (self.session.dirty or self.pending_name()):
            return messagebox.askyesno("Unsaved storage edits", "Discard unsaved storage edits? Export first if you want to keep them.", parent=self)
        return True

    def browse_source(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("INI files", "*.ini"), ("All files", "*.*")])
        if path:
            self.input_var.set(path)
            self.output_var.set(str(Path(path).with_name(Path(path).stem + "-Edited.ini")))

    def browse_output(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".ini", filetypes=[("INI files", "*.ini")],
                                          initialfile=Path(self.output_var.get() or "Edited.ini").name)
        if path:
            self.output_var.set(path)

    def use_converter_source(self):
        path = self.converter_source()
        if not path:
            self.error(ConverterError("Choose a source in the conversion tab first."))
            return
        self.input_var.set(path)
        self.output_var.set(str(Path(path).with_name(Path(path).stem + "-Edited.ini")))
        self.load_source()

    def load_source(self):
        if not self.can_discard():
            return
        try:
            if not self.input_var.get():
                raise ConverterError("Select a source INI first.")
            loaded = StorageSession(Path(self.input_var.get()), self.catalog)
            self.session = loaded
            self.selected = None
            self.schema = None
            self.profile = None
            self.loading = True
            self.search_var.set("")
            self.loading = False
            self.output_var.set(str(loaded.source.with_name(loaded.source.stem + "-Edited.ini")))
            self.refresh_list()
            self.clear_detail()
            self.status_var.set(f"Loaded {len(loaded.records)} editable storage objects. All changes stay in memory until Export.")
        except (OSError, ValueError, ConverterError) as exc:
            self.error(exc)

    def refresh_list(self):
        self.loading = True
        self.tree.delete(*self.tree.get_children())
        keys = self.session.visible(self.search_var.get()) if self.session else []
        for key in keys:
            self.tree.insert("", "end", iid=key, text=self.session.fields(key)["JianZhuDisplayName"] or "(unnamed)", values=(key,))
        if self.selected in keys:
            self.tree.selection_set(self.selected)
        else:
            self.selected = None
        self.count_var.set(f"{len(keys)} / {len(self.session.records) if self.session else 0} storage objects")
        self.loading = False

    def on_search(self, *args):
        if self.loading or not self.session:
            return
        if not self.apply_name(refresh=False):
            return
        self.refresh_list()
        if self.selected is None:
            self.clear_detail()

    def on_select(self, event=None):
        if self.loading or not self.session:
            return
        selection = self.tree.selection()
        incoming = selection[0] if selection else None
        if incoming == self.selected:
            return
        if not self.apply_name(refresh=False):
            if self.selected is not None and self.tree.exists(self.selected):
                self.tree.selection_set(self.selected)
            return
        self.selected = incoming
        self.refresh_list()
        if self.selected is None:
            self.clear_detail()
        else:
            self.show_detail()

    def clear_detail(self):
        self.tooltip.cancel()
        self.render_generation += 1
        self.cancel_thumbnail_loading()
        self.loading = True
        self.name_var.set("")
        self.category_var.set("")
        self.loading = False
        self.identity_var.set("Select storage on the left.")
        self.item_status_var.set("")
        self.name_count_var.set("")
        for widget in (self.name_entry, self.category_box, self.apply_button, self.auto_button,
                       self.copy_button, self.paste_button, self.copy_profile_button, self.paste_profile_button,
                       self.allow_button, self.block_button):
            widget.configure(state="disabled")
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        self.item_vars.clear()

    def show_detail(self):
        fields = self.session.fields(self.selected)
        self.loading = True
        self.name_var.set(fields["JianZhuDisplayName"])
        self.category_var.set(self.category_labels.get(int(fields["JianZhuFilterType"]),
                              "Unknown — " + fields["JianZhuFilterType"]) if fields["JianZhuFilterType"].isdigit() else "Unknown — " + fields["JianZhuFilterType"])
        self.loading = False
        self.name_count_var.set(f"{len(self.name_var.get())} / {self.catalog.name_limit}")
        self.identity_var.set(f"Section [{self.selected}] • {fields['JianZhuClassName']}\nOriginal index {fields['JianZhuIndex']} • Location {fields.get('RelativeLocation', '?')}")
        self.name_entry.configure(state="normal")
        self.category_box.configure(state="disabled" if self.session.fixed_filter(self.selected) is not None else "readonly")
        for button in (self.apply_button, self.auto_button, self.copy_button, self.copy_profile_button):
            button.configure(state="normal")
        self.paste_button.configure(state="normal" if self.schema else "disabled")
        self.paste_profile_button.configure(state="normal" if self.profile else "disabled")
        self.render_items()

    def name_changed(self, *args):
        self.name_count_var.set(f"{len(self.name_var.get())} / {self.catalog.name_limit}")
        if not self.loading and self.selected is not None:
            self.status_var.set("Name is staged; Apply, selecting another chest, or Export commits it to memory.")

    def apply_name(self, refresh=True):
        if not self.session or self.selected is None:
            return True
        try:
            changed = self.pending_name()
            self.session.rename(self.selected, self.name_var.get())
            if self.tree.exists(self.selected):
                self.tree.item(self.selected, text=self.name_var.get() or "(unnamed)")
            if refresh:
                self.refresh_list()
                if self.selected is None:
                    self.clear_detail()
            if changed:
                self.status_var.set("Name applied in memory. Export to save the edited INI.")
            return True
        except ConverterError as exc:
            self.error(exc)
            return False

    def on_category(self, event=None):
        if self.loading or self.selected is None:
            return
        try:
            if not self.apply_name(refresh=False):
                raw = self.session.fields(self.selected)["JianZhuFilterType"]
                self.category_var.set(self.category_labels.get(int(raw), "Unknown — " + raw) if raw.isdigit() else "Unknown — " + raw)
                return
            category = int(self.category_var.get().split(" — ", 1)[0])
            if not self.catalog.categories[category]["selectable"]:
                raise ConverterError("8 — Unused is disabled in the current catalog.")
            if self.session.fields(self.selected)["JianZhuFilterType"] != str(category):
                if not messagebox.askyesno("Reset restrictions", "Changing category clears the old disallowed list and allows all items in the new category. Continue?", parent=self):
                    self.show_detail()
                    return
                self.session.change_category(self.selected, category)
                self.status_var.set("Category changed; restrictions reset. Export to save.")
        except (ValueError, ConverterError) as exc:
            self.error(exc)
        self.show_detail()

    def render_items(self):
        self.tooltip.cancel()
        self.render_generation += 1
        self.cancel_thumbnail_loading()
        generation = self.render_generation
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        self.item_vars.clear()
        self.canvas.yview_moveto(0)
        try:
            items = self.session.editable_items(self.selected)
            disabled = self.session.restrictions(self.selected)
            for button in (self.copy_button, self.auto_button, self.copy_profile_button):
                button.configure(state="normal")
            for button in (self.allow_button, self.block_button):
                button.configure(state="normal" if items else "disabled")
            for column in range(4):
                self.grid_frame.columnconfigure(column, weight=1, uniform="items")
            for position, (index, label) in enumerate(sorted(items.items())):
                cell = ttk.Frame(self.grid_frame, padding=4)
                cell.grid(row=position // 4, column=position % 4, sticky="nsew")
                var = tk.BooleanVar(value=index not in disabled)
                self.item_vars[index] = var
                checkbox = ttk.Checkbutton(cell, variable=var, command=lambda i=index: self.toggle_item(i))
                checkbox.grid(row=0, column=0, rowspan=2, sticky="w")
                asset = self.item_assets.get(self.session.category(self.selected), index)
                icon = ttk.Label(cell, width=7, anchor="center")
                icon.grid(row=0, column=1, rowspan=2, padx=(2, 5))
                text = ttk.Label(cell, text=f"{index}: {asset.display_name}", wraplength=145, anchor="w", justify="left", font=("Segoe UI", 9))
                text.grid(row=0, column=2, sticky="w")
                native = None
                if asset.native_name and asset.native_name != asset.display_name:
                    native = ttk.Label(cell, text=asset.native_name, foreground="#777777", font=("Segoe UI", 8))
                    native.grid(row=1, column=2, sticky="w")
                icon_path = self.item_assets.icon_path(self.session.category(self.selected), index)
                widgets = [cell, checkbox, icon, text] + ([native] if native else [])
                for widget in widgets:
                    self.bind_wheel(widget)
                    widget.bind("<Enter>", lambda e, w=cell, c=self.session.category(self.selected), i=index, a=asset, p=icon_path:
                                self.tooltip.schedule(w, c, i, a, p), add="+")
                    widget.bind("<Leave>", lambda e: self.tooltip.cancel(), add="+")
                self.thumbnail_queue.append((icon, self.session.category(self.selected), index, asset, icon_path, generation))
            if self.thumbnail_queue and not self.closing:
                self.thumbnail_job = self.after_idle(self.load_thumbnail_batch)
            self.update_item_status()
        except ConverterError as exc:
            self.item_status_var.set(str(exc))
            for button in (self.allow_button, self.block_button, self.copy_button, self.auto_button, self.copy_profile_button):
                button.configure(state="disabled")

    def update_item_status(self):
        items = self.session.editable_items(self.selected)
        disabled = self.session.restrictions(self.selected)
        current_disabled = disabled & items.keys()
        obsolete = disabled - items.keys()
        summary = f"{len(items) - len(current_disabled)} allowed / {len(items)} items"
        if obsolete:
            summary += f" • {len(obsolete)} obsolete out-of-range restrictions preserved"
        self.item_status_var.set(summary if items else
                                 "Unsorted: no category-specific restrictions. Auto name uses the storage's default name.")

    def load_thumbnail(self, widget, category, index, asset, icon_path, generation):
        if self.closing or generation != self.render_generation or not widget.winfo_exists():
            return
        try:
            image = self.item_images.get((category, index, asset.source_icon_filename), icon_path, 48)
            widget.configure(image=image)
            widget.image = image
        except (OSError, tk.TclError):
            pass

    def load_thumbnail_batch(self):
        self.thumbnail_job = None
        if self.closing:
            self.thumbnail_queue.clear()
            return
        for _ in range(min(8, len(self.thumbnail_queue))):
            task = self.thumbnail_queue.pop(0)
            self.load_thumbnail(*task)
        if self.thumbnail_queue and not self.closing:
            self.thumbnail_job = self.after(1, self.load_thumbnail_batch)

    def cancel_thumbnail_loading(self):
        if self.thumbnail_job is not None:
            try:
                self.after_cancel(self.thumbnail_job)
            except tk.TclError:
                pass
            self.thumbnail_job = None
        self.thumbnail_queue.clear()

    def shutdown(self):
        """Stop queued Tk work before the root begins destroying widgets."""
        self.closing = True
        self.render_generation += 1
        self.tooltip.cancel()
        self.cancel_thumbnail_loading()

    def toggle_item(self, index):
        try:
            self.session.set_allowed(self.selected, index, self.item_vars[index].get())
            self.update_item_status()
            self.status_var.set("Item restriction updated in memory. Export to save.")
        except ConverterError as exc:
            self.error(exc)
            self.render_items()

    def set_all(self, allowed):
        try:
            self.session.set_all_allowed(self.selected, allowed)
            for var in self.item_vars.values():
                var.set(allowed)
            self.update_item_status()
            self.status_var.set("Category item restrictions updated in memory. Export to save.")
        except ConverterError as exc:
            self.error(exc)

    def auto_name(self):
        try:
            proposed = self.session.auto_name(self.selected)
            if len(proposed) > self.catalog.name_limit:
                raise ConverterError("The catalog label exceeds the name limit; enter a shorter name manually.")
            self.name_var.set(proposed)
            self.apply_name()
        except ConverterError as exc:
            self.error(exc)

    def copy_schema(self):
        try:
            if not self.apply_name(refresh=False):
                return
            self.schema = self.session.copy_schema(self.selected)
            self.paste_button.configure(state="normal")
            self.status_var.set(f"Copied {self.category_labels[self.schema.category]} and {len(self.schema.disabled)} disallowed positions. Names are not copied.")
        except ConverterError as exc:
            self.error(exc)

    def paste_schema(self):
        if self.schema is None:
            return
        try:
            if not self.apply_name(refresh=False):
                return
            self.session.paste_schema(self.selected, self.schema)
            self.show_detail()
            self.status_var.set("Pasted sorting category and restrictions. Name and identity preserved.")
        except ConverterError as exc:
            self.error(exc)

    def copy_profile(self):
        try:
            if not self.apply_name(refresh=False):
                return
            self.profile = self.session.copy_profile(self.selected)
            self.paste_profile_button.configure(state="normal")
            self.status_var.set("Copied full storage setup: name, category and allowed/disallowed items. Paste only within the same storage family.")
        except ConverterError as exc:
            self.error(exc)

    def paste_profile(self):
        if self.profile is None:
            return
        try:
            if not self.apply_name(refresh=False):
                return
            # Changing a name as well as filters is deliberate and requires confirmation.
            if not messagebox.askyesno("Replace storage setup",
                    "Replace the selected storage's name, sorting category and item restrictions?\n\n"
                    "The physical storage type, placement and blueprint identity will not change.", parent=self):
                return
            self.session.paste_profile(self.selected, self.profile)
            if self.tree.exists(self.selected):
                self.tree.item(self.selected, text=self.profile.name or "(unnamed)")
            self.show_detail()
            self.status_var.set("Full storage setup pasted in memory. Export to save. Physical identity preserved.")
        except ConverterError as exc:
            self.error(exc)

    def export(self):
        try:
            if not self.session:
                raise ConverterError("Scan / load a source INI first.")
            if Path(self.input_var.get()).resolve() != self.session.source:
                raise ConverterError("The Source INI field changed. Scan / load it before exporting, or restore the loaded source path.")
            if not self.apply_name(refresh=False):
                return
            if not self.output_var.get():
                self.browse_output()
                if not self.output_var.get():
                    return
            output = Path(self.output_var.get())
            overwrite = output.exists()
            if overwrite and not messagebox.askyesno("Replace output", f"Replace this output file?\n{output}", parent=self):
                return
            count = self.session.save(output, overwrite=overwrite)
            self.status_var.set(f"Saved and validated {count} edited storage records: {output}")
            messagebox.showinfo("Storage editor", f"Saved {count} edited storage records.\n\n{output}\n\nSource INI and all indices are unchanged.", parent=self)
        except (OSError, ValueError, ConverterError) as exc:
            self.error(exc)
