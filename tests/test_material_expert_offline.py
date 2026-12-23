"""The material editor's two tabs: the finer settings are hidden until Expert mode, an eye puts one in the
Material tab, and they are kept in a material only once chosen. Offscreen, no Blender.
argv: <ingetrazo-src> <render-studio repo>"""
import copy, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from PySide6.QtCore import QCoreApplication, QSettings
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
QCoreApplication.setOrganizationName("rs-test")
QCoreApplication.setApplicationName(f"material-expert-{os.getpid()}")
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
from PySide6.QtGui import QVector3D
from core.group import Group
from core.materials import Material
from core.mesh import Mesh
from core.scene import Scene
from render_studio import material_editor as ME

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

scene = Scene()
scene.materials["Wall"] = Material("Wall", color=(0.7, 0.7, 0.7))
m = Mesh()
f = m.add_face([QVector3D(0, 0, 0), QVector3D(1, 0, 0), QVector3D(1, 1, 0), QVector3D(0, 1, 0)])
f.attrs["mat"] = "Wall"
scene.groups.append(Group(m, name="g"))

class App:
    def __init__(self): self.scene = scene; self.viewport = None; self.data = {}
    def document_data(self, d=None): return copy.deepcopy(self.data) if self.data else d
    def set_document_data(self, v): self.data = copy.deepcopy(v)

app = App()
ed = ME.MaterialEditor(app, "en")
ed.select("Wall")
seen = lambda key: ed.blocks[key].isVisibleTo(ed)
spec = lambda: (app.data.get("materials") or {}).get("Wall") or {}
fine = ("ior", "coat", "coat_roughness", "sheen", "relief_height")

ok(not ed.tabs.isTabVisible(1) and not ed.expert_view(), "expert mode off: only the Material tab")
ok(not any(seen(k) for k in fine) and seen("roughness") and seen("bump") and seen("map:bump"),
   "the Material tab: relief and roughness in view, the finer settings not")
ok(not ed.blocks["roughness"].eye.isVisibleTo(ed), "no eyes in the Material tab")
ed.set_expert(True)
ok(ed.expert_view() and all(seen(k) for k in fine) and ed.blocks["ior"].eye.isVisibleTo(ed),
   "the Expert tab shows every setting that applies, each with its eye")
ok(not seen("grass_height") and not seen("glow"), "…and none of another type's")
ed.expert_search.setText("varnish")
ok(seen("coat") and seen("coat_roughness") and not seen("roughness") and not seen("ior"), "the search finds by name")
ed.expert_search.setText("")
ed.blocks["coat"].eye.click()
ed.tabs.setCurrentIndex(0)
ok(seen("coat") and not seen("sheen"), "an opened eye puts the setting in the Material tab")
ed.sliders["roughness"].setValue(70); ed._flush()
ok(not any(k in spec() for k in fine + ("set_relief",)), f"untouched finer settings are not kept ({sorted(spec())})")
ed.sliders["coat"].setValue(40); ed._flush()
ok(abs(spec().get("coat", 0) - 0.4) < 1e-6 and "ior" not in spec(), "a chosen one is kept, alone")
ok(ed.blocks["coat"].reset.isVisibleTo(ed), "…with its way back to automatic")
ed.blocks["coat"].reset.click(); ed._flush()
ok("coat" not in spec() and ed.values["coat"].text() == "Automatic", "back to automatic: not kept")
ed.sliders["coat"].setValue(0); ed.sliders["coat"].setValue(1); ed.sliders["coat"].setValue(0); ed._flush()
ok(spec().get("coat") == 0.0, "a varnish of 0 chosen by hand is kept (it takes a finish's varnish away)")
ed._default_view()
ok(not seen("coat"), "Default view closes the eyes again; the value stays")
ok(spec().get("coat") == 0.0, "…no value changed")

ok(ed._get("bump") == 0.0, "relief starts at 0")
nrm = os.path.join(tempfile.mkdtemp(), "wall_normal.png")
from PySide6.QtGui import QColor, QImage
im = QImage(8, 8, QImage.Format_RGB32); im.fill(QColor("#8080ff")); im.save(nrm)
row = ed.maps["normal"]
row.set_file(nrm); ed._flush()
ok(spec()["maps"] == {"normal": {"source": "file", "path": nrm, "size": 1.0}} and ed._get("bump") == 0.0,
   "a normal map of one's own: its own setting, the displacement as it was")
ok(ed.sliders["set_relief"].isVisibleTo(ed) and not row.flip.isVisibleTo(ed), "…with its amount; OpenGL or DirectX waits in Expert")
ed.set_expert(True)
ok(row.flip.isVisibleTo(ed) and row.flip.currentData() is False, "…OpenGL by itself")
row.flip.setCurrentIndex(1); row._flip_chosen(1); ed._flush()
ok(spec()["maps"]["normal"].get("flip_green") is True, "a DirectX normal map is kept as such")
ed.set_expert(False)
dx = nrm.replace("wall_normal", "wall_NormalDX"); im.save(dx)
row.set_file(dx); ed._flush()
ok(spec()["maps"]["normal"].get("flip_green") is True, "…and known by its file's name")
row.set_file(nrm); ed._flush()
ok("flip_green" not in spec()["maps"]["normal"], "…another file: guessed again")
ed.maps["bump"].source.setCurrentIndex(ed.maps["bump"].source.findData("grain")); ed.maps["bump"]._source_chosen(0); ed._flush()
ok(ed._get("bump") == 0.5 and set(spec()["maps"]) == {"normal", "bump"}, "a displacement chosen at 0 goes to 0.5, with the normals")
ed.sliders["bump"].setValue(0); ed._flush()
ok(ed._get("bump") == 0.0, "…and can still be put back to 0")
ok(not seen("untile") and not seen("rough_min") and not seen("ao_strength"),
   "no picture, no map, no occlusion map: their settings are not offered")
ed.set_expert(True)
ok(seen("variation") and seen("translucency") and not seen("untile") and not seen("rough_min"),
   "Expert, a flat colour: tone variation and translucency")
rough = nrm
ed.maps["roughness"].set_file(rough, "file"); ed._flush()
ok(seen("rough_min") and seen("rough_max"), "a roughness map brings its lowest and highest")
ed.sliders["rough_max"].setValue(60); ed._flush()
ok(abs(spec().get("rough_max", 0) - 0.6) < 1e-6 and "rough_min" not in spec(), "…kept only the one chosen")
ed.set_expert(False)
ok(not seen("translucency"), "translucency starts hidden on a generic material")
ed.kind.setCurrentIndex(ed.kind.findData("foliage")); ed._flush()
ok(spec()["type"] == "foliage" and seen("translucency") and not seen("metallic") and "translucency" not in spec()
   and ed._get("translucency") == 0.5, "Foliage: translucency in view, by itself at 50 %, no metal")
ed.sliders["translucency"].setValue(80); ed._flush()
ed.kind.setCurrentIndex(ed.kind.findData("glass")); ed._flush()
ok(not seen("translucency") and not seen("glass_translucency") and "glass_translucency" not in spec()
   and ed._get("glass_translucency") == 0.0, "Glass: its own translucency, hidden, at 0 whatever the type before had")
ed.set_expert(True)
ok(seen("glass_translucency") and not seen("translucency"), "…in view in Expert")
ed.sliders["glass_translucency"].setValue(70); ed._flush()
ok(spec().get("glass_translucency") == 0.7, "…kept once chosen")
ok(seen("double_sided") and spec().get("double_sided") is True, "a new glass: double-sided by itself")
ed._show(ed.list.currentItem())
ok(ed.double_sided.isChecked(), "…and read back")
ed.double_sided.setChecked(False); ed._flush()
ok("double_sided" not in spec(), "…and not when not")
ed._show(ed.list.currentItem())
ed.sliders["roughness"].setValue(20); ed._flush()
ok(spec()["type"] == "glass" and "double_sided" not in spec(), "a glass there was without it: another change does not tick it")
glass_preset = lambda: (ed.preset.setCurrentIndex(ed.preset.findData("glass_frosted")), ed._preset(0), ed._flush())
glass_preset()
ok("double_sided" not in spec(), "…nor does a ready-made glass")
ed.kind.setCurrentIndex(ed.kind.findData("generic")); ed._flush(); glass_preset()
ok(spec().get("double_sided") is True, "a ready-made glass on another type: a new glass, double-sided")
ed.kind.setCurrentIndex(ed.kind.findData("foliage")); ed._flush(); ed.kind.setCurrentIndex(ed.kind.findData("glass")); ed._flush()
ed._reset_one("glass_translucency"); ed._reset_one("translucency"); ed._flush()
ok("glass_translucency" not in spec(), "…and back to automatic")
ed.set_expert(False)
ok(seen("double_sided"), "double-sided is in the simple view")
ed.kind.setCurrentIndex(ed.kind.findData("generic")); ed._flush()
ok(not seen("double_sided"), "…for a glass alone")
scene.materials["Wall"].texture = {"path": nrm, "sw": 1.0, "sh": 1.0}
ed._show(ed.list.currentItem()); ed.set_expert(True)
ok(seen("untile"), "with a picture: the repetition can be broken")
ed.untile.setChecked(True); ed._flush()
ok(spec().get("untile") is True, "…kept when ticked")
ed.untile.setChecked(False); ed._flush()
ok("untile" not in spec(), "…and not when not")
ed.search.setText("zzz")
ok(ed.list.item(0).isHidden(), "the list's search hides what does not match")
ed.search.setText("wal")
ok(not ed.list.item(0).isHidden(), "…and finds by part of the name")
ed.set_expert(False)
ok(not ed.tabs.isTabVisible(1) and ed.tabs.currentIndex() == 0, "expert mode off again")
ok(not hasattr(ed, "sel_btn") and not ed.del_btn.isVisibleTo(ed), "no «Selection» button; no «Delete» for a painted material")
scene.materials["Spare"] = Material("Spare", color=(0.2, 0.3, 0.4))
other = Mesh()
g = other.add_face([QVector3D(2, 0, 0), QVector3D(3, 0, 0), QVector3D(3, 1, 0), QVector3D(2, 1, 0)])
g.attrs["mat"] = "Spare"
scene.groups.append(Group(other, name="spare"))
from render_studio import materials as M2
M2._USED_CACHE.update(out=None)      # (the test changes the model without telling it)
ed.search.setText(""); ed.refresh(force=True); ed.select("Wall")
scene.selection.clear(); scene.selection.add(scene.groups[-1])
ed.show(); qa.processEvents()
ok(ed.current_name() == "Spare", f"the window opens on the material of what is selected ({ed.current_name()})")
ed.hide(); scene.selection.clear(); ed.show(); qa.processEvents()
ok(ed.current_name() == "Spare", "with nothing selected, the chosen one stays")
del scene.groups[-1]; M2._USED_CACHE.update(out=None); ed.refresh(force=True); ed.select("Spare")
ok(ed.current_name() == "Spare" and ed.del_btn.isVisibleTo(ed),
   "a material painted on nothing offers «Delete»")

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
