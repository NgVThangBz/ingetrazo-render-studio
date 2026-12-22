"""Woven threads as a relief source, with their thread size, and the Natural fabric preset. Offscreen, no Blender.
argv: <ingetrazo-src> <render-studio repo>"""
import copy, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from PySide6.QtCore import QCoreApplication, QSettings
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
QCoreApplication.setOrganizationName("rs-test")
QCoreApplication.setApplicationName(f"weave-{os.getpid()}")
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
from PySide6.QtGui import QVector3D
from core.group import Group
from core.materials import Material
from core.mesh import Mesh
from core.scene import Scene
from render_studio import material_editor as ME, material_view as MV, materials as M

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

ok("weave_size" in M.shown_controls("generic", relief_source="weave")
   and "relief_height" not in M.shown_controls("generic", relief_source="weave"),
   "woven threads: the thread size, not the height in millimetres")
ok("weave_size" not in M.shown_controls("generic") and "weave_size" not in M.shown_controls("water", relief_source="weave"),
   "…and only with them")
ok(M.preset_label("fabric", "ca") == "Teixit (vellut)" and M.preset_label("fabric") == "Fabric (velvet)",
   "the velvety preset says so")
src = open(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), encoding="utf-8").read()
ok(f"WEAVE_SIZE = {MV.OPTIONAL['weave_size'][3]}" in src, "the thread size by itself is the same in the editor and in the render")

scene = Scene()
scene.materials["Sofa"] = Material("Sofa", color=(0.7, 0.6, 0.5))
m = Mesh()
f = m.add_face([QVector3D(0, 0, 0), QVector3D(1, 0, 0), QVector3D(1, 1, 0), QVector3D(0, 1, 0)])
f.attrs["mat"] = "Sofa"
scene.groups.append(Group(m, name="g"))

class App:
    def __init__(self): self.scene = scene; self.viewport = None; self.data = {}
    def document_data(self, d=None): return copy.deepcopy(self.data) if self.data else d
    def set_document_data(self, v): self.data = copy.deepcopy(v)

app = App()
ed = ME.MaterialEditor(app, "en")
ed.select("Sofa")
seen = lambda key: ed.blocks[key].isVisibleTo(ed)
spec = lambda: (app.data.get("materials") or {}).get("Sofa") or {}
row = ed.maps["bump"]
def shape(kind):
    row.source.setCurrentIndex(row.source.findData(kind)); row._source_chosen(0)
def preset(key):
    ed.preset.setCurrentIndex(ed.preset.findData(key)); ed._preset(0); ed._flush()

ok(not seen("weave_size"), "no thread size before")
shape("weave"); ed._flush()
ok(spec()["maps"]["bump"] == {"source": "weave"} and ed._get("bump") == 0.5 and seen("weave_size"),
   "Woven threads: the displacement is woven threads, at 0.5, and its thread size is in view")
ok("weave_size" not in spec(), "…by itself until chosen")
ed.sliders["weave_size"].setValue(ed.sliders["weave_size"].value() + 20); ed._flush()
ok(spec().get("weave_size", 0) > 3.0, "…and kept once chosen")
preset("paint")
ok("maps" not in spec() and not seen("weave_size"), "another preset takes the threads away")
preset("fabric_natural")
ok(spec()["preset"] == "fabric_natural" and spec()["maps"]["bump"] == {"source": "weave"} and "sheen" not in spec()
   and seen("weave_size"), "Natural fabric: woven threads and no velvet sheen")
ed._show(ed.list.currentItem())
ok(row.source.currentData() == "weave" and ed.preset.currentData() == "fabric_natural", "it comes back as it was kept")
preset("fabric")
ok("maps" not in spec() and spec()["sheen"] == 0.6, "Fabric (velvet) as it always was")
shape("grain"); ed._flush(); preset("concrete")
ok(spec()["maps"]["bump"] == {"source": "grain"}, "a preset still leaves a relief chosen by hand (other than threads)")

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
