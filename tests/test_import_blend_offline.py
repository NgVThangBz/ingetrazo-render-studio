"""«Load…» with a .blend in the material editor, with a stand-in for Blender: the choice, what the drawing gets, the
size of its pictures, replacing, and a big one through a material file.
argv: <ingetrazo-src> <render-studio repo>"""
import base64, json, os, sys, tempfile, time, types, zipfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QImage, QVector3D
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QWidget
qa = QApplication.instance() or QApplication([])
tmp = Path(tempfile.mkdtemp())
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp / "settings"))
qa.setOrganizationName("RenderStudioTest"); qa.setApplicationName("importblend")
from core.camera import OrbitCamera
from core.history import History
from core.materials import Material
from core.scene import Scene
from render_studio import blend_import as BI, material_editor as ME, material_tools as MT

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

FAKE = tmp / "fake.py"
FAKE.write_text('''
import json, os, sys
from pathlib import Path
a = sys.argv[sys.argv.index("--") + 1:]
Path(__file__).with_name("args.txt").write_text(" ".join(sys.argv[1:]))
kind, out = Path(a[0]).stem, a[1]
def item(name, **kw):
    pic = os.path.join(os.path.dirname(out), "picture.jpg")
    Path(pic).write_bytes(Path(__file__).with_name("pic.jpg").read_bytes())
    d = {"name": name, "roughness": 0.25, "metallic": 0.0, "glow": 0.0, "color": [0.2, 0.4, 0.6], "picture": pic, "ratio": 0.5,
         "transmission": 0.0, "alpha": 1.0, "missing": [], "drivers": 0, "reduced": False, "uvs": True,
         "package": {"v": 1, "material": name, "group": None, "tuft": None, "blend": "QUJD"}}
    d.update(kw); return d
if kind == "bad": ans = {"error": "not a blend"}
elif kind == "none": ans = {"materials": []}
elif kind == "one": ans = {"materials": ["Clear"], "taken": [item("Clear", picture=None, uvs=False, transmission=1.0)], "failed": []}
elif kind == "silent": sys.exit(3)
elif len(a) > 2: ans = {"materials": ["Oak", "Bumpy", "Steel"], "failed": [], "taken": [
    item(n, picture=None, reduced=True) if n == "Bumpy" else item(n, missing=["lost.png"]) for n in json.load(open(a[2]))]}
else: ans = {"materials": ["Oak", "Bumpy", "Steel"]}
json.dump(ans, open(out, "w"))
''')
img = QImage(8, 4, QImage.Format_RGB32); img.fill(QColor(120, 90, 60)); img.save(str(tmp / "pic.jpg"))

class VP:
    def __init__(self, scene): self.scene = scene; self.history = History(scene); self.camera = OrbitCamera()
    def notify_scene_changed(self): pass
    def update(self): pass
class App:
    def __init__(self): self.scene = Scene(); self.viewport = VP(self.scene); self.key = "render_studio"; self.window = None
    def document_data(self, default=None):
        d = (self.scene.plugin_data or {}).get(self.key)
        return json.loads(json.dumps(d)) if d is not None else default
    def on_document_changed(self, fn): pass
class Owner(QWidget):
    found = types.SimpleNamespace(command=[sys.executable, str(FAKE)])
    def blender_or_none(self): return self.found

app, owner = App(), Owner()
app.scene.materials["Oak"] = Material("Oak", color=(0.5, 0.4, 0.3))
face = app.scene.loose_mesh.add_face([QVector3D(0, 0, 0), QVector3D(1, 0, 0), QVector3D(1, 1, 0)]) if hasattr(app.scene, "loose_mesh") and not callable(app.scene.loose_mesh) \
    else app.scene.mesh.add_face([QVector3D(0, 0, 0), QVector3D(1, 0, 0), QVector3D(1, 1, 0)])
face.attrs["mat"] = "Oak"
ed = ME.MaterialEditor(app, "en", owner) if ME.MaterialEditor.__init__.__code__.co_argcount > 3 else ME.MaterialEditor(app, "en")
if ed.parent() is None: ed.parent = lambda: owner
ed._request_sample = lambda: None
ed.show(); qa.processEvents()

def load(kind, choose=None, call=None):
    path = tmp / (kind + ".blend"); path.write_bytes(b"x")
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(path), ""))
    BI.BlendImport._ask = lambda self, names: (asked.append((names, self.several)), choose or [])[1]
    asked.clear(); (call or ed.load_from_file)()
    busy = (ed.load_btn.isEnabled(), ed.hint.text())
    t = time.time()
    while ed._import is not None and time.time() - t < 20: qa.processEvents(); time.sleep(.01)
    return busy
asked = []
specs = lambda: (app.document_data({}) or {}).get("materials") or {}
steps = lambda: len(app.viewport.history.undo_stack) if hasattr(app.viewport.history, "undo_stack") else None

ok(all("*.blend" in f for f in (MT.open_filter().split(";;")[0], MT.open_filter().split(";;")[-1])) and ".blend" not in MT.save_filter(), "«Load…» offers .blend files; «Save…» does not")
on, said = load("many", ["Oak", "Bumpy"])
args = (tmp / "args.txt").read_text()
ok(not on and "many.blend" in said and ed.load_btn.isEnabled(), f"it says what it is doing meanwhile, and the button waits ({said!r})")
ok("--factory-startup" in args and "--disable-autoexec" in args and "-b" in args.split() and args.index("many.blend") > args.index(" -- "), "Blender never opens the file itself, and runs no script of it")
ok(asked == [(["Oak", "Bumpy", "Steel"], True)], "it asks which, once")
m = app.scene.materials
ok("Oak (2)" in m and "Bumpy" in m and "Steel" not in m, f"those chosen are in the drawing, under names of their own ({list(m)})")
t = m["Oak (2)"].texture
ok(t and Path(t["path"]).is_file() and (t["sw"], t["sh"]) == (1.0, 0.5), "…with the picture IngeTrazo shows, in its proportions")
ok(m["Bumpy"].texture and QImage(m["Bumpy"].texture["path"]).pixelColor(3, 3).blue() == 153, "…one with only a normal map gets a picture of its flat colour, so the faces have coordinates")
s = specs().get("Oak (2)", {})
ok(s.get("blender", {}).get("blend") == "QUJD" and s["roughness"] == 0.25 and "Oak" not in specs(), "…kept as a material edited in Blender; the Oak there was is not touched")
ok("2" in ed.hint.text() and "lost.png" in ed.hint.text() and "2048" in ed.hint.text(), f"…and it says what is not as it was ({ed.hint.text()!r})")
ok(ed.current_name() == "Oak (2)" and ed.lock_box.isVisibleTo(ed), "the first one is chosen, with the notice of a material edited in Blender")
app.viewport.history.undo(); app.viewport.history.undo()
ok("Bumpy" not in app.scene.materials and "Oak (2)" not in app.scene.materials and not specs(), "one undo step each, settings included")

load("one")
c = app.scene.materials.get("Clear")
ok(not asked and c is not None and c.texture is None and c.opacity < 0.3 and specs()["Clear"]["type"] == "glass", "a file with one material does not ask; a glass is see-through in IngeTrazo too")
n = len(app.scene.materials)
load("many", [])
ok(len(app.scene.materials) == n and ed.load_btn.isEnabled() and ed.hint.text() == "", "choosing none loads none")
for kind, word in (("bad", "bad.blend"), ("silent", "silent.blend"), ("none", "no materials")):
    load(kind); ok(len(app.scene.materials) == n and word in ed.hint.text(), f"{kind}: said, nothing loaded ({ed.hint.text()!r})")
owner.found = None
load("one"); ok("Blender was not found" in ed.hint.text(), "without Blender it says so")
owner.found = Owner.found

# the size on the model of a material made in Blender
load("many", ["Oak"]); name = ed.current_name(); qa.processEvents()
ok(ed.tile_w.isVisibleTo(ed) and ed.tile_w.isEnabled() and not any(w.isVisibleTo(ed) for w in (ed.pic_btn, ed.edit_btn, ed.mode_colour, ed.kind, ed.sliders["roughness"])),
   "of its settings, only the size of its pictures on the model is shown")
ed.tile_w.setValue(2.4); ed._apply_tile(); t = app.scene.materials[name].texture
ok((round(t["sw"], 2), round(t["sh"], 2)) == (2.4, 1.2) and specs()[name]["blender"]["blend"] == "QUJD", "…and changes, the material kept")
ed.select("Clear"); qa.processEvents()
ok(not ed.tile_w.isVisibleTo(ed) and ed.lock_box.isVisibleTo(ed), "one without pictures shows no size")
ed.select("Oak"); qa.processEvents()
ok(ed.mode_colour.isVisibleTo(ed) and ed.blocks["source"].name.isVisibleTo(ed) and not ed.lock_box.isVisibleTo(ed), "an ordinary material has everything back")

# replace a material by one of a .blend
load("many", ["Steel"], lambda: ed.replace_from_file("Oak"))
ok(asked == [(["Oak", "Bumpy", "Steel"], False)] and face.attrs["mat"] == "Steel" and "Oak" not in app.scene.materials and specs()["Steel"]["blender"], f"«Replace with» takes one of a .blend ({face.attrs.get('mat')})")
app.viewport.history.undo(); ok(face.attrs["mat"] == "Oak" and "Steel" not in specs(), "…one undo step")

# a big one, in a material file and back
blob = base64.b64encode(os.urandom(7 << 20)).decode()
data = app.document_data({}); data["materials"]["Clear"]["blender"]["blend"] = blob; app.scene.plugin_data["render_studio"] = data
done = MT.save_material(app, "Clear", tmp / "clear")
with zipfile.ZipFile(done) as z: size = z.getinfo("material.json").file_size
other = App(); names = MT.load_materials(other, done)
ok(size < 1 << 20 and names == ["Clear"] and other.document_data({})["materials"]["Clear"]["blender"] == data["materials"]["Clear"]["blender"],
   f"a big one goes through an .igmat whole (material.json: {size} bytes)")
ok(app.document_data({})["materials"]["Clear"]["blender"]["blend"] == blob, "…and the drawing keeps its own")

# the choice
dlg = BI.ChooseDialog(None, "x.blend", ["steel", "Oak", "Bumpy"]); okb = dlg.buttons.button(dlg.buttons.StandardButton.Ok)
ok(dlg.chosen() == ["Bumpy"] and okb.isEnabled(), "the choice starts with the first name")
dlg.search.setText("st"); ok(dlg.chosen() == [] and not okb.isEnabled(), "what the search hides is not loaded")
dlg.list.selectAll(); ok("steel" in dlg.chosen(), "…what it leaves can be chosen")
ed.load_from_file(); ed.hide(); qa.processEvents()
ok(ed._import is None and ed.load_btn.isEnabled(), "closing the window forgets the file being read")
print("FAILED" if fails else "ALL PASSED", len(fails)); sys.exit(1 if fails else 0)
