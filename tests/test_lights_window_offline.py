"""The lights window: the same ways as the materials one. The finer settings are out of the Light tab until
their eye is opened, buttons with icons only do what the chosen light can, and a light edited in Blender
shows only its name and place. Offscreen, no Blender. argv: <ingetrazo-src> <render-studio repo>"""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["RENDER_STUDIO_HOME"] = tempfile.mkdtemp()
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from PySide6.QtCore import QCoreApplication, QSettings
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
QCoreApplication.setOrganizationName("rs-test")
QCoreApplication.setApplicationName(f"lights-window-{os.getpid()}")
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
import reference_cases as R
from render_studio import light_ops as ops, lights as L

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

panel = R.panel()
tab, win = panel.lights_tab, panel.lights_window
from core.history import History                  # (the reference panel has no undo history of its own)
panel.app.viewport.history = History(panel.app.scene)
win.show()
tab.sampler.ask = lambda *a, **k: None         # (a computer with Blender: none is started)
tab.refresh(); qa.processEvents()
seen = lambda key: tab.blocks[key].isVisibleTo(tab)
ok(not tab.del_btn.isVisibleTo(tab) and not tab.dup_btn.isEnabled() and not any(c.isVisibleTo(tab) for c, _k in tab.cards.values()) and not seen("name"),
   "nothing chosen: no settings and no Duplicate or Delete")
ok(all(not b.icon().isNull() for b in (*tab.add_btns.values(), tab.dup_btn, tab.del_btn, tab.move_btn, tab.aim_btn,
                                       tab.blender_btn, tab.unlock_btn, tab.expert_btn, tab.help_btn, tab.colour_btn)),
   "every button has its icon")
spot = L.new_light("spot", pos=(0, 0, 2.5), name="Spot", dir=[0.0, 0.0, -1.0])
key = ops.add_free(tab.app, spot)
tab.refresh(select=key); qa.processEvents()
ok(tab.selected_key() == key and seen("kind") and seen("power") and seen("colour") and seen("spot_angle")
   and not seen("shape") and tab.dup_btn.isEnabled() and tab.del_btn.isVisibleTo(tab), "a spot: its own settings")
fine = ("spot_blend", "radius", "aim", "pos", "ies", "attach")
ok(not any(seen(k) for k in fine), "the finer ones are not in the Light tab")
tab.set_expert(True); qa.processEvents()
ok(all(seen(k) for k in fine) and not seen("shape") and tab.blocks["radius"].eye.isVisibleTo(tab),
   "Expert: all the spot has, each with its eye; none of another kind's")
tab.expert_search.setText("bulb")
ok(seen("radius") and not seen("power"), "the search finds by name")
tab.expert_search.setText("")
tab.blocks["radius"].eye.click()
tab.tabs.setCurrentIndex(0); qa.processEvents()
ok(seen("radius") and not seen("aim"), "an opened eye puts the setting in the Light tab")
tab._default_view()
ok(not seen("radius"), "Default view closes it again")
tab.set_expert(False)
win.resize(820, 700); qa.processEvents()
ok(tab.unit.isVisibleTo(tab) and tab.unit.geometry().right() <= tab.power_row.width(), "the power's unit is inside its row, in sight")
tab.kind.setCurrentIndex(tab.kind.findData("area")); tab._flush(); tab.refresh(); qa.processEvents()
ok(ops.entry(tab.app.scene, tab.selected_key())["light"]["type"] == "area" and seen("shape") and seen("size")
   and not seen("spot_angle"), "the kind's big buttons change the light")

# a light edited in Blender
e = ops.entry(tab.app.scene, tab.selected_key())
proxy = dict(e["world"], blender={"v": 1, "object": "Spot", "blend": "AAAA"})
new = ops.update(tab.app, tab.selected_key(), proxy)
tab.refresh(select=new); qa.processEvents()
ok(tab.lock_box.isVisibleTo(tab) and tab.editor_title.text() == "Spot" and seen("pick") and not seen("kind") and not seen("power")
   and not seen("colour") and not seen("shape") and not tab.preview.isVisibleTo(tab),
   "edited in Blender: only its name and place, and Unlock in plain view")
tab.set_expert(True); qa.processEvents()
ok(not seen("power") and seen("pos"), "…in the Expert tab too")
tab.set_expert(False)
tab.unlock(); qa.processEvents()
ok(not tab.lock_box.isVisibleTo(tab) and seen("power") and seen("kind"), "unlocked: its settings are back")
# the light in a file of its own
from pathlib import Path
from PySide6.QtWidgets import QFileDialog
from render_studio import light_file
folder = Path(tempfile.mkdtemp()); (folder / "src").mkdir()
(folder / "src" / "beam.ies").write_text("IESNA:LM-63-1995\n"); (folder / "beam.ies").write_text("another one")
ok([a.text() for a in tab.save_btn.menu().actions()] == ["Save to the Library", "Save to disk…"], "Save has its two places")
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(folder / "mine"), ""))
tab.save_to_disk()
back = light_file.read(folder / "mine.iglight"); now = ops.entry(tab.app.scene, tab.selected_key())["world"]
ok(back is not None and all(back[k] == now[k] for k in now if k not in ("id", "pos", "on", "name")), "saved to disk and read back the same")
light_file.profiles_dir = lambda: folder / "kept"
done = light_file.write(folder / "p.iglight", dict(now, ies=str(folder / "src" / "beam.ies")), "P")
(folder / "moved").mkdir(); done = done.rename(folder / "moved" / "p.iglight"); (folder / "src" / "beam.ies").unlink()
one, two = light_file.read(done), light_file.read(done)
ok(Path(one["ies"]).read_text().startswith("IESNA") and one["ies"] == two["ies"] and (folder / "beam.ies").read_text() == "another one",
   "its profile travels inside the file, and is kept once")
import json, zipfile
(folder / "old.rslight").write_text(json.dumps({"format": "render-studio-light", "version": 1, "name": "Old",
                                                "light": {"type": "spot", "power": 55, "ies": "beam.ies"}}))
old = light_file.read(folder / "old.rslight")
ok(old["name"] == "Old" and old["power"] == 55 and Path(old["ies"]) == folder / "beam.ies", "an .rslight of before still opens")
(folder / "bad.iglight").write_text("{}")
with zipfile.ZipFile(folder / "zip.iglight", "w") as zf: zf.writestr("x.txt", "x")
with zipfile.ZipFile(folder / "new.iglight", "w") as zf: zf.writestr("light.json", json.dumps({"format": 99, "light": {"type": "spot"}}))
with zipfile.ZipFile(folder / "out.iglight", "w") as zf:
    zf.writestr("light.json", json.dumps({"format": 1, "light": {"type": "spot", "ies": "../../x.ies"}})); zf.writestr("../../x.ies", "x")
ok(all(light_file.read(folder / f"{n}.iglight") is None for n in ("bad", "zip", "new", "missing")), "a file that is not a light is refused")
ok(light_file.read(folder / "out.iglight")["ies"] == "", "a profile from outside its folder is left out")
picked = []; tab.begin_pick = lambda purpose, what=None: picked.append((purpose, what))
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(folder / "mine.iglight"), ""))
tab.load_btn.click()
ok(len(picked) == 1 and picked[0][0] == "new" and picked[0][1]["type"] == now["type"], "Load…: the next click places it")

# the sample stays above the settings, at the height it is given
ok(tab.split.pane.isVisibleTo(tab) and (tab.sample if tab._can_render() else tab.preview).isVisibleTo(tab)
   and not any(tab.scroll.widget().isAncestorOf(w) for w in (tab.sample, tab.preview)),
   "the sample is not in what scrolls")
tab.split.set_height(300); qa.processEvents()
ok(abs(tab.split.pane.height() - 300) <= 1, f"it can be made taller ({tab.split.pane.height()})")
win.resize(820, 560); qa.processEvents(); ok(tab.scroll.height() >= 150, "…and leaves room for the settings in a low window")
win.resize(820, 900); qa.processEvents(); ok(abs(tab.split.pane.height() - 300) <= 1, "…its height comes back")

# the list's right click
menu = tab.list_menu(); texts = [a.text() for a in menu.actions() if a.text()]
ok(texts == ["Switched on", "Move…", "Aim…", "Rename…", "Duplicate", "Save to the Library", "Save to disk…",
             "Make it an object of the drawing", "Put on selected object",
             "Free it", "Delete"], f"the right click has the quick tools ({texts})")
act = {a.text(): a for a in menu.actions()}
ok(act["Move…"].isEnabled() and not act["Put on selected object"].isEnabled() and not act["Free it"].isEnabled(), "…only what can be done")
def run(a): a.trigger(); qa.processEvents(); qa.processEvents()
run(act["Switched on"])
now = lambda: ops.entry(tab.app.scene, tab.selected_key())["world"]
ok(now()["on"] is False, "…switches it off")
from PySide6.QtWidgets import QInputDialog
QInputDialog.getText = staticmethod(lambda *a, **k: ("Kitchen", True))
tab.rename_current(); qa.processEvents()
ok(now()["name"] == "Kitchen" and tab.editor_title.text() == "Kitchen", "Rename… names it, and the title says it")
tab.search.setText("kit"); shown = not tab._item(tab.selected_key()).isHidden()
tab.search.setText("bath"); ok(shown and tab._item(tab.selected_key()).isHidden(), "the search finds lights by name"); tab.search.setText("")
tab.power.setValue(123); tab._flush(); place = now()["pos"]
tab.reset_btn.click(); qa.processEvents()
ok(now()["power"] == L.new_light(now()["type"])["power"] and now()["name"] == "Kitchen" and now()["pos"] == place, "Default values: its name and place stay")
tab.app.viewport.history.undo(); tab.refresh(); ok(now()["power"] == 123, "…in one undo step")
print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
