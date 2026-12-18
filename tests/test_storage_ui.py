"""Headless callback tests; these do not claim native Windows visual coverage."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace, MethodType
from unittest.mock import patch
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from storage_core import StorageCatalog, StorageSession
from storage_ui import StorageEditor, ItemTooltip


class Var:
    def __init__(self, value=""): self.value = value
    def get(self): return self.value
    def set(self, value): self.value = value


class Tree:
    def __init__(self): self.rows = {}; self.chosen = ()
    def get_children(self): return tuple(self.rows)
    def delete(self, *keys):
        for key in keys: self.rows.pop(key, None)
        self.chosen = ()
    def insert(self, parent, where, iid, text, values): self.rows[iid] = text
    def selection_set(self, key): self.chosen = (key,)
    def selection(self): return self.chosen
    def exists(self, key): return key in self.rows
    def item(self, key, text): self.rows[key] = text


class StorageCallbackTests(unittest.TestCase):
    def setUp(self):
        catalog = StorageCatalog.load(ROOT / "storage_catalog.json")
        session = StorageSession(ROOT / "tests/fixtures/ChestTest2.ini", catalog)
        self.errors = []
        self.ui = SimpleNamespace(catalog=catalog, session=session, selected=None, schema=None,
                                  loading=False, tree=Tree(), search_var=Var(), name_var=Var(),
                                  status_var=Var(), count_var=Var(), category_var=Var(),
                                  input_var=Var(str(session.source)), output_var=Var(),
                                  category_labels={k:f"{k} — {v['name']}" for k,v in catalog.categories.items()},
                                  error=lambda exc:self.errors.append(str(exc)))
        for method in ("pending_name","apply_name","refresh_list","on_select","on_search","on_category","can_discard","export"):
            setattr(self.ui, method, MethodType(getattr(StorageEditor,method), self.ui))
        def show():
            self.ui.name_var.set(session.fields(self.ui.selected)["JianZhuDisplayName"])
            self.ui.category_var.set(self.ui.category_labels[session.category(self.ui.selected)])
        self.ui.show_detail=show
        self.ui.clear_detail=lambda:self.ui.name_var.set("")
        self.ui.refresh_list()

    def select(self,key):
        self.ui.tree.selection_set(key)
        self.ui.on_select()

    def test_switch_commits_name_to_correct_section(self):
        self.select("45")
        self.ui.name_var.set("A custom box")
        self.select("46")
        self.assertEqual(self.ui.session.fields("45")["JianZhuDisplayName"],"A custom box")
        self.assertEqual(self.ui.session.fields("46")["JianZhuDisplayName"],"Wooden Chest")
        self.assertEqual(self.ui.selected,"46")

    def test_invalid_name_prevents_switch(self):
        self.select("45")
        self.ui.name_var.set("a"*61)
        self.select("46")
        self.assertEqual(self.ui.selected,"45")
        self.assertEqual(self.ui.tree.selection(),("45",))
        self.assertTrue(self.errors)

    def test_search_commits_then_hides_without_reordering(self):
        self.select("45")
        self.ui.name_var.set("New")
        self.ui.search_var.set("wooden")
        self.ui.on_search()
        self.assertEqual(tuple(self.ui.tree.rows),("46",))
        self.assertIsNone(self.ui.selected)
        self.assertEqual(self.ui.session.fields("45")["JianZhuDisplayName"],"New")

    def test_category_confirm_reset_and_unused_rejection(self):
        self.select("5")
        self.ui.category_var.set(self.ui.category_labels[2])
        with patch("storage_ui.messagebox.askyesno", return_value=False): self.ui.on_category()
        self.assertEqual(self.ui.session.category("5"),1)
        self.ui.category_var.set(self.ui.category_labels[2])
        with patch("storage_ui.messagebox.askyesno", return_value=True): self.ui.on_category()
        self.assertEqual(self.ui.session.category("5"),2)
        self.assertEqual(self.ui.session.restrictions("5"),set())
        self.ui.category_var.set(self.ui.category_labels[8])
        self.ui.on_category()
        self.assertEqual(self.ui.session.category("5"),2)
        self.assertTrue(self.errors)

    def test_export_applies_pending_name_and_blocks_changed_source_field(self):
        self.select("45")
        self.ui.name_var.set("Ready for export")
        with TemporaryDirectory() as td:
            out=Path(td)/"edited.ini"
            self.ui.output_var.set(str(out))
            with patch("storage_ui.messagebox.showinfo"):
                self.ui.export()
            self.assertTrue(out.exists())
            self.assertFalse(self.ui.session.dirty)
            self.ui.input_var.set(str(Path(td)/"another.ini"))
            self.ui.export()
            self.assertIn("Source INI field changed",self.errors[-1])

    def test_full_setup_copy_paste_callback_name_and_confirmation(self):
        class Button:
            def __init__(self):self.state=None
            def configure(self, **kwargs):self.state=kwargs.get('state')
        self.ui.profile=None
        self.ui.paste_profile_button=Button()
        self.ui.copy_profile=MethodType(StorageEditor.copy_profile,self.ui)
        self.ui.paste_profile=MethodType(StorageEditor.paste_profile,self.ui)
        self.select('5')
        self.ui.name_var.set('Copied Planks')
        self.ui.copy_profile()
        self.assertEqual(self.ui.profile.name,'Copied Planks')
        self.assertEqual(self.ui.paste_profile_button.state,'normal')
        self.select('45')
        before=dict(self.ui.session.fields('45'))
        with patch('storage_ui.messagebox.askyesno',return_value=False):
            self.ui.paste_profile()
        self.assertEqual(self.ui.session.fields('45'),before)
        with patch('storage_ui.messagebox.askyesno',return_value=True):
            self.ui.paste_profile()
        self.assertEqual(self.ui.session.fields('45')['JianZhuDisplayName'],'Copied Planks')
        self.assertEqual(self.ui.tree.rows['45'],'Copied Planks')

    def test_tooltip_two_second_schedule_and_cancel(self):
        owner = SimpleNamespace(after_cancel=lambda timer: setattr(owner, "cancelled", timer))
        widget = SimpleNamespace(after=lambda delay, callback: (setattr(widget, "delay", delay) or "tooltip-timer"))
        tooltip = ItemTooltip(owner, cache=None)
        tooltip.schedule(widget, 4, 0, SimpleNamespace(), Path("icon.webp"))
        self.assertEqual(widget.delay, 2000)
        tooltip.cancel()
        self.assertEqual(owner.cancelled, "tooltip-timer")

    def test_shutdown_cancels_thumbnail_job_and_queue(self):
        cancelled = []
        ui = SimpleNamespace(closing=False, render_generation=4, thumbnail_job="thumb-job",
                             thumbnail_queue=[1, 2, 3], tooltip=SimpleNamespace(cancel=lambda: cancelled.append("tooltip")),
                             after_cancel=lambda job: cancelled.append(job))
        ui.cancel_thumbnail_loading = MethodType(StorageEditor.cancel_thumbnail_loading, ui)
        ui.shutdown = MethodType(StorageEditor.shutdown, ui)
        ui.shutdown()
        self.assertTrue(ui.closing)
        self.assertEqual(ui.render_generation, 5)
        self.assertIsNone(ui.thumbnail_job)
        self.assertEqual(ui.thumbnail_queue, [])
        self.assertEqual(cancelled, ["tooltip", "thumb-job"])


if __name__ == "__main__":
    unittest.main()
