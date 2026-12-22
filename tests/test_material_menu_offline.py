"""The right click on a material of the editor's list: «Select all» (what wears this material) (in the current
editing context, as IngeTrazo's own Select ▸ All with Same Material), paint, rename (settings with it, one
undo step), duplicate, save and delete. Offscreen, with IngeTrazo's own commands and history.
argv: <ingetrazo-src> <render-studio repo>"""
import json, os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QAction, QVector3D
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox
qa = QApplication.instance() or QApplication([])
from core.group import Group
from core.history import History
from core.materials import Material
from core.mesh import Mesh
from core.scene import Scene
from render_studio import material_editor as ME, material_tools as MT

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

class VP:
    def __init__(self, scene):
        self.scene = scene; self.history = History(scene); self.changes = 0
    def notify_scene_changed(self): self.changes += 1
    def update(self): pass
class Win:
    def __init__(self):
        self._act_eyedropper = QAction("eyedropper"); self._act_eyedropper.setCheckable(True)
    def _activate_tool(self, key): pass
class App:
    def __init__(self):
        self.scene = Scene(); self.viewport = VP(self.scene); self.key = "render_studio"; self.window = Win()
    def document_data(self, default=None):
        d = (self.scene.plugin_data or {}).get(self.key)
        return json.loads(json.dumps(d)) if d is not None else default
    def set_document_data(self, v): raise AssertionError("the plain call is its own, separate undo step")

def square(mesh, x):
    return mesh.add_face([QVector3D(x, 0, 0), QVector3D(x + 1, 0, 0), QVector3D(x + 1, 1, 0), QVector3D(x, 1, 0)])

app = App(); scene = app.scene; hist = app.viewport.history
for n, c in (("Oak", (0.5, 0.3, 0.1)), ("Steel", (0.6, 0.6, 0.6)), ("Glass", (0.8, 0.9, 1.0)), ("Spare", (0.1, 0.1, 0.1))):
    scene.materials[n] = Material(n, color=c)
f1, f2, f3 = square(scene.mesh, 0), square(scene.mesh, 2), square(scene.mesh, 4)
f1.attrs["mat"] = f3.attrs["mat"] = "Oak"
f2.attrs["mat"] = "Steel"
m = Mesh(); g_face = square(m, 0); g_face.attrs["mat"] = "Glass"
box = Group(m, name="box"); scene.groups.append(box)                # Glass only inside
table = Group(Mesh(), name="table"); table.material = {"mat": "Oak"}; scene.groups.append(table)  # painted whole
scene.plugin_data["render_studio"] = {"materials": {"Oak": {"type": "generic", "roughness": 0.4}}}

# -- the tools ------------------------------------------------------------------------------------------
w, h = MT.with_material(scene, "Oak")
ok(set(map(id, w)) == {id(f1), id(f3), id(table)} and not h, "Oak: its two faces and the object painted whole with it")
scene.select([f2])
ok(MT.select_with_material(app, "Oak") == (3, 0) and scene.selection == {f1, f3, table},
   "selecting Oak replaces the selection with the three")
ok(app.viewport.changes >= 1, "…and the view is told")
ok(MT.select_with_material(app, "Glass") == (0, 1) and scene.selection == {box},
   "Glass is only inside a group: the group is selected")
ok(MT.select_with_material(app, "Spare") == (0, 0) and scene.selection == {box}, "nothing wears Spare: the selection stays")
scene.begin_group_edit(box)
ok(MT.with_material(scene, "Glass")[0] == [g_face] and MT.with_material(scene, "Oak") == ([], []),
   "inside the open group: its own face wears Glass, and the Oak outside is not looked at")
scene.end_group_edit()
ok(MT.with_material(scene, "Oak")[0], "…closed again, the model's Oak is back")
hidden = getattr(scene, "entity_selectable", None)
if callable(hidden):
    scene.entity_selectable = lambda e: e is not f3
    ok(f3 not in MT.with_material(scene, "Oak")[0], "what cannot be selected (hidden, locked) is left out")
    del scene.entity_selectable

# -- rename --------------------------------------------------------------------------------------------
if MT.can_rename():
    steps = len(hist.undo_stack) if hasattr(hist, "undo_stack") else None
    ok(MT.rename_material(app, "Oak", "Steel") is None, "a name already taken is refused")
    ok(MT.rename_material(app, "Oak", "  ") is None, "an empty name is refused")
    ok(MT.rename_material(app, "Oak", "Walnut") == "Walnut", "Oak renamed to Walnut")
    specs = app.document_data({})["materials"]
    ok("Walnut" in scene.materials and "Oak" not in scene.materials and f1.attrs.get("mat") == "Walnut"
       and f3.attrs.get("mat") == "Walnut", "…the faces wear the new name")
    ok(specs.get("Walnut", {}).get("roughness") == 0.4 and "Oak" not in specs, "…its Render Studio settings follow it")
    if steps is not None:
        ok(len(hist.undo_stack) == steps + 1, "…in one undo step")
    hist.undo()
    ok("Oak" in scene.materials and f1.attrs.get("mat") == "Oak"
       and app.document_data({})["materials"].get("Oak", {}).get("roughness") == 0.4
       and "Walnut" not in app.document_data({})["materials"], "ONE undo gives back the name and its settings")
else:
    print("SKIP rename: this IngeTrazo has no RenameMaterialCommand")

# -- the editor's right click ---------------------------------------------------------------------------
ed = ME.MaterialEditor(app, "en"); ed.resize(900, 650); ed.show(); qa.processEvents()
ok(ed.list.contextMenuPolicy() == Qt.CustomContextMenu, "the list has a right-click menu")
ed.select("Oak"); item = ed.list.currentItem()
menu = ed.list_menu(item)
acts = {a.text(): a for a in menu.actions() if not a.isSeparator()}
want = ["Select all", "Where it is used", "Paint", "Rename…", "Duplicate", "Save to the Library", "Save to disk…", "Replace with", "Merge copies",
        "Delete"]
ok(list(acts) == want, f"the menu's entries: {list(acts)}")
ok(all(not a.icon().isNull() for a in acts.values()), "every entry has its icon")
ok(not acts["Delete"].isEnabled(), "Delete is off for a material that is worn")
ok(acts["Rename…"].isEnabled() == MT.can_rename(), "Rename is there when IngeTrazo can rename")
scene.clear_selection()
acts["Select all"].trigger(); qa.processEvents()
ok(scene.selection == {f1, f3, table} and "3" in ed.hint.text(), f"«Select all» selects them and says how many ({ed.hint.text()!r})")
ed.select("Spare")
spare = {a.text(): a for a in ed.list_menu(ed.list.currentItem()).actions()}
ok(spare["Delete"].isEnabled(), "Delete is on for a material nothing wears")
ed.select_wearers("Spare")
ok("Nothing" in ed.hint.text(), "nothing wears it: the line says so")

# the right click itself makes its row the chosen one
ed.select("Steel")
oak_row = next(i for i in range(ed.list.count()) if ed.list.item(i).data(Qt.UserRole) == "Oak")
pos = ed.list.visualItemRect(ed.list.item(oak_row)).center()
QTimer.singleShot(50, lambda: QApplication.activePopupWidget() and QApplication.activePopupWidget().close())
ed._list_menu(pos)
ok(ed.current_name() == "Oak", "the right click chooses the row it is on")

if MT.can_rename():
    orig = QInputDialog.getText
    QInputDialog.getText = staticmethod(lambda *a, **k: ("Maple", True))
    try:
        ok(ed.rename_current("Oak") == "Maple" and ed.current_name() == "Maple", "Rename… from the editor: the row follows")
    finally:
        QInputDialog.getText = orig
    hist.undo()

# -- replace ----------------------------------------------------------------------------------------------
import tempfile
ed.refresh(force=True); ed.select("Oak")
def sub(text, name=None):
    if name:
        ed.select(name)
    return next(a.menu() for a in ed.list_menu(ed.list.currentItem()).actions() if a.text() == text)
rep = sub("Replace with")
items = [a.text() for a in rep.actions() if not a.isSeparator()]
ok(items == ["Glass", "Spare", "Steel", "From a file…"] and rep.isEnabled(),
   f"«Replace with» lists the other materials and «From a file…» ({items})")
ok(not sub("Replace with", "Spare").isEnabled(), "…and is off for a material nothing wears")
steps = len(hist.undo_stack)
ok(ed.replace_current("Oak", "Steel") == 3, "Oak replaced by Steel: the three that wore it")
ok(f1.attrs.get("mat") == f3.attrs.get("mat") == "Steel" and table.material.get("mat") == "Steel"
   and tuple(f1.attrs["color"]) == (0.6, 0.6, 0.6), "…the faces and the object painted whole wear Steel, its colour too")
ok("Oak" not in scene.materials and ed.current_name() == "Steel" and "Oak" in ed.hint.text(),
   f"…Oak leaves the drawing, Steel is chosen and the line says so ({ed.hint.text()!r})")
ok(len(hist.undo_stack) == steps + 1, "…in one undo step")
hist.undo()
ok("Oak" in scene.materials and f1.attrs.get("mat") == "Oak" and "color" not in f1.attrs
   and table.material.get("mat") == "Oak", "ONE undo gives Oak back, everywhere")
# nested: Glass inside the group is replaced too (the whole model)
ok(MT.replace_material(app, "Glass", "Spare") == 1 and g_face.attrs.get("mat") == "Spare",
   "a material inside a group is replaced too")
hist.undo()
# from a file: a saved material comes in under a name of its own, with its settings
folder = tempfile.mkdtemp()
scene.plugin_data["render_studio"]["materials"]["Steel"] = {"type": "generic", "metallic": 1.0}
saved = MT.save_material(app, "Steel", os.path.join(folder, "steel" + MT.extension()))
ok(bool(saved), "a material saved to a file (to bring back)")
steps = len(hist.undo_stack)
new, worn = MT.replace_from_file(app, "Oak", saved)
ok(new == "Steel (2)" and worn == 3 and f1.attrs.get("mat") == new and "Oak" not in scene.materials,
   f"Oak replaced by the file's material, under a name of its own ({new}, {worn})")
ok(app.document_data({})["materials"].get(new, {}).get("metallic") == 1.0, "…its settings come with it")
ok(len(hist.undo_stack) == steps + 1, "…in one undo step")
hist.undo()
ok("Oak" in scene.materials and new not in scene.materials and f1.attrs.get("mat") == "Oak"
   and new not in app.document_data({})["materials"], "…and one undo takes it all back")
ok(MT.replace_from_file(app, "Oak", os.path.join(folder, "nothing.txt")) == (None, 0), "a file that is not a material: nothing")

# -- where it is used ------------------------------------------------------------------------------------
cm = Mesh(); c_face = square(cm, 0); c_face.attrs["mat"] = "Oak"
chairs = [Group(cm, name="chair"), Group(cm, name="chair")]          # two copies of one component
scene.groups.extend(chairs)
places = MT.material_places(scene, "Oak")
ok([(p[0], p[1], p[2], len(p[3])) for p in places] == [(None, 2, 0, 0), ("chair", 1, 0, 2), ("table", 0, 1, 1)],
   f"Oak is used on the loose faces, in the two chairs (their face once) and on the table painted whole ({places})")
ed.refresh(force=True)
where = sub("Where it is used", "Oak")
items = [a.text() for a in where.actions()]
ok(where.isEnabled() and items == ["Loose geometry: 2 faces", "chair ×2: 1 face", "table: 1 painted whole"],
   f"«Where it is used» says so ({items})")
next(a for a in where.actions() if a.text().startswith("chair")).trigger()
ok(scene.selection == set(chairs) and "2 selected" in ed.hint.text(), "choosing a place selects it")
next(a for a in where.actions() if a.text().startswith("Loose")).trigger()
ok(scene.selection == {f1, f3}, "…the loose geometry: its faces that wear it")
ok(not sub("Where it is used", "Spare").isEnabled(), "…and it is off for a material nothing wears")
ok([p[0] for p in MT.material_places(scene, "Glass")] == ["box"], "a material only inside a group: that group")
scene.begin_group_edit(box)
ok(not any(a.isEnabled() for a in sub("Where it is used", "Oak").actions()), "with a group open, nothing to select there")
scene.end_group_edit()

# -- merge copies ---------------------------------------------------------------------------------------
oak = scene.materials["Oak"]
specs = scene.plugin_data["render_studio"]["materials"]
for n, mat, spec in (("Oak (2)", Material("Oak (2)", color=oak.color), {"type": "generic", "roughness": 0.4}),
                     ("Oak.001", Material("Oak.001", color=oak.color), None),          # other settings: not a copy
                     ("Walnut", Material("Walnut", color=oak.color), {"type": "generic", "roughness": 0.4}),  # same colour only
                     ("Oak#1", Material("Oak#1", color=(0.5, 0.3, 0.2)), {"type": "generic", "roughness": 0.4}),
                     ("Steel#1", Material("Steel#1", color=(0.6, 0.6, 0.6)), {"type": "generic", "metallic": 1.0})):
    scene.materials[n] = mat
    if spec:
        specs[n] = spec
g2 = square(m, 3); g2.attrs.update(mat="Oak (2)", color=oak.color)
f4 = square(scene.mesh, 8); f4.attrs.update(mat="Oak.001", color=oak.color)
ok(MT.duplicate_sets(app) == [["Oak", "Oak (2)"], ["Steel", "Steel#1"]],
   f"copies: the same name but a number AND the same look and settings ({MT.duplicate_sets(app)})")
ok(MT.merge_materials(app, "Oak", ["Oak.001"]) is None and MT.merge_materials(app, "Oak", ["Walnut"]) is None,
   "never merged: another setting, or only the same colour")
ed.refresh(force=True)
row = next(ed.list.item(i) for i in range(ed.list.count()) if ed.list.item(i).data(Qt.UserRole) == "Oak (2)")
ok("A copy of Oak" in row.toolTip(), f"the list says which are copies ({row.toolTip()!r})")
mm = sub("Merge copies", "Oak")
items = [a.text() for a in mm.actions() if not a.isSeparator()]
ok(mm.isEnabled() and items == ["All its copies (1)", "Oak (2)", "Every copy in the drawing (2)…"],
   f"«Merge copies» lists its copies and every copy of the drawing ({items})")
ok(all(not a.icon().isNull() for a in mm.actions() if not a.isSeparator()), "…each with its icon")
ok([a.text() for a in sub("Merge copies", "Walnut").actions() if not a.isSeparator()]
   == ["Every copy in the drawing (2)…"], "a material with no copies: only the drawing's")
steps = len(hist.undo_stack)
ok(ed.merge_into("Oak") == 1, "Oak (2) merged into Oak: the one face that wore it")
ok(g2.attrs.get("mat") == "Oak" and "Oak (2)" not in scene.materials
   and "Oak (2)" not in app.document_data({})["materials"] and app.document_data({})["materials"]["Oak"]["roughness"] == 0.4,
   "…the face wears Oak, the copy and its settings leave, Oak keeps its own")
ok(ed.current_name() == "Oak" and "Merged into Oak: Oak (2)" in ed.hint.text(), f"…and the line says so ({ed.hint.text()!r})")
ok(len(hist.undo_stack) == steps + 1, "…in one undo step")
hist.undo()
ok("Oak (2)" in scene.materials and g2.attrs.get("mat") == "Oak (2)"
   and app.document_data({})["materials"].get("Oak (2)", {}).get("roughness") == 0.4, "ONE undo gives the copy back, settings too")
orig = QMessageBox.question
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.No)
try:
    ok(ed.merge_all() == (0, 0) and "Oak (2)" in scene.materials, "every copy: it asks first, and No does nothing")
finally:
    QMessageBox.question = orig
steps = len(hist.undo_stack)
ok(ed.merge_all(ask=False) == (2, 1) and set(scene.materials) >= {"Oak", "Steel", "Oak.001", "Walnut"}
   and not {"Oak (2)", "Steel#1"} & set(scene.materials), "every copy of the drawing merged")
ok(len(hist.undo_stack) == steps + 1 and MT.duplicate_sets(app) == [], "…in one undo step, and none is left")
hist.undo()
ok(MT.duplicate_sets(app) == [["Oak", "Oak (2)"], ["Steel", "Steel#1"]], "…and one undo brings them all back")

# -- a model whose one picture holds several materials (an atlas, as the furniture imports name them) ------
tex = {"path": "atlas.png", "sw": 1.0, "sh": 1.0}
for n in ("Chair · 1 beige", "Chair · 2 grey", "Chair · 1 beige (2)", "Chair · 3", "Chair · 4"):
    scene.materials[n] = Material(n, texture=dict(tex))
ok(not [names for names in MT.duplicate_sets(app) if "Chair · 2 grey" in names or "Chair · 4" in names],
   f"the parts of one picture are never copies, though they share it ({MT.duplicate_sets(app)})")
ok(MT.duplicates_of(app, "Chair · 1 beige") == ["Chair · 1 beige (2)"], "…the same part brought in twice is")
uvw = [1.0, 0.0, 0.0, 0.25, 0.0, 1.0, 0.0, 0.5]
fa = square(scene.mesh, 12); fa.attrs.update(mat="Chair · 1 beige (2)", texture={**tex, "uvw": list(uvw)})
ok(MT.merge_materials(app, "Chair · 1 beige") == 1 and fa.attrs["mat"] == "Chair · 1 beige"
   and fa.attrs["texture"].get("uvw") == uvw, "merged, the face keeps its own place in the picture")
hist.undo()
ok(fa.attrs["mat"] == "Chair · 1 beige (2)" and "Chair · 1 beige (2)" in scene.materials, "…and undo gives it back")

# «Replace with» inside the same picture keeps each face's place in it; another picture takes its own tiling
fb = square(scene.mesh, 14); fb.attrs.update(mat="Chair · 2 grey", texture={**tex, "uvw": list(uvw)})
ok(MT.replace_material(app, "Chair · 2 grey", "Chair · 1 beige") == 1 and fb.attrs["mat"] == "Chair · 1 beige"
   and fb.attrs["texture"].get("uvw") == uvw, "replaced by a part of the same picture: the face keeps its place in it")
hist.undo()
ok(fb.attrs["mat"] == "Chair · 2 grey" and fb.attrs["texture"].get("uvw") == uvw, "…undo gives it back")
scene.materials["Tiles"] = Material("Tiles", texture={"path": "tiles.png", "sw": 0.3, "sh": 0.3})
ok(MT.replace_material(app, "Chair · 2 grey", "Tiles") == 1 and fb.attrs["texture"] == {"path": "tiles.png", "sw": 0.3, "sh": 0.3},
   "replaced by another picture: the material's own tiling")
hist.undo()
ok(fb.attrs["texture"].get("uvw") == uvw and fb.attrs["texture"]["path"] == "atlas.png", "…and undo gives the old one back")

shot = os.environ.get("MENU_SHOT")
if shot:
    ed.select("Oak")
    menu = ed.list_menu(ed.list.currentItem())
    menu.popup(ed.list.viewport().mapToGlobal(ed.list.visualItemRect(ed.list.currentItem()).center()))
    qa.processEvents()
    from PySide6.QtGui import QPainter, QPixmap
    a, b = ed.grab(), menu.grab()
    out = QPixmap(a.width(), a.height()); out.fill(Qt.white)
    p = QPainter(out); p.drawPixmap(0, 0, a)
    at = ed.mapFromGlobal(menu.pos()); p.drawPixmap(at, b); p.end()
    out.save(shot)
    menu.close()

print("FAILED:" if fails else "ALL PASS", fails if fails else "")
sys.exit(1 if fails else 0)
