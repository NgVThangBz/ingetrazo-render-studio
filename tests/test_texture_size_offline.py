"""The size of a material's picture reaches the faces that wear it at that size, those with a map of their own (moved,
turned, imported) too; a face with a scale of its own keeps it. And the file the render reads; and the editor's sample. argv: <ingetrazo-src> <repo>"""
import copy, json, os, struct, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QColor, QImage, QMatrix4x4, QVector3D as V
from core.scene import Scene
from core.mesh import Mesh
from core.group import Group, _remap_uvws
from core.materials import Material
from core.history import History
from core.texture import affine_uv, placement_of
from formats import gltf
from render_studio import material_editor as ME, material_tools as MT

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)
near = lambda a, b, e=1e-4: all(abs(x - y) < e for x, y in zip(a, b))

tmp = Path(tempfile.mkdtemp())
pic = tmp / "p.png"
im = QImage(40, 20, QImage.Format_RGB32); im.fill(QColor("#336699")); im.save(str(pic))
TEX = {"path": str(pic), "sw": 2.0, "sh": 1.0}
scene = Scene()
scene.materials["Brick"] = Material("Brick", texture=dict(TEX))

def quad(mesh, pts, **tex):
    f = mesh.add_face([V(*p) for p in pts])
    f.attrs.update(mat="Brick", texture={**TEX, **tex})
    return f

SQ = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
plain_m, turned_m, big_m, bent_m = Mesh(), Mesh(), Mesh(), Mesh()
plain = quad(plain_m, SQ, rot=30.0)
t = QMatrix4x4(); t.translate(3, 0, 0); t.rotate(40, 0, 0, 1)
turned = quad(turned_m, [t.map(V(*p)).toTuple() for p in SQ])
_remap_uvws(turned_m, t)
big = quad(big_m, SQ, uvw=[0.25, 0, 0, 0.1, 0, 0.5, 0, 0.2])                  # scaled by hand: shows 4 x 2 m
own = quad(big_m, [(5, 0, 0), (6, 0, 0), (6, 1, 0), (5, 1, 0)], sw=0.7, sh=0.7)  # a size of its own, no map
# a picture that runs round a corner
b1 = quad(bent_m, [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], uvw=[0.5, 0, 0, 0, 0, 0, 1.0, 0])
b2 = quad(bent_m, [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], uvw=[0, 0.5, 0, 0.5, 0, 0, 1.0, 0])
for n, m in (("plain", plain_m), ("turned", turned_m), ("big", big_m), ("bent", bent_m)):
    scene.groups.append(Group(m, name=n))

class VP:
    def __init__(self): self.history = History(scene)
    def update(self): pass
class App:
    def __init__(self): self.scene = scene; self.viewport = VP(); self.data = {}
    def document_data(self, d=None): return copy.deepcopy(self.data) if self.data else d
    def set_document_data(self, v): self.data = copy.deepcopy(v)
app = App()
shown = lambda f: placement_of(f.attrs["texture"], f.normal())
def uvs_of(name):
    """The coordinates the render's file gives the faces of a group, as (width, height) of what they span."""
    keep, scene.groups[:] = list(scene.groups), [g for g in scene.groups if g.name == name]
    path = tmp / "m.glb"
    gltf.save_glb(scene, str(path))
    scene.groups[:] = keep
    data = path.read_bytes()
    n = struct.unpack("<I", data[12:16])[0]
    doc, blob = json.loads(data[20:20 + n]), data[28 + n:]
    acc = doc["accessors"][doc["meshes"][0]["primitives"][0]["attributes"]["TEXCOORD_0"]]
    at = doc["bufferViews"][acc["bufferView"]].get("byteOffset", 0) + acc.get("byteOffset", 0)
    v = struct.unpack(f"<{acc['count'] * 2}f", blob[at:at + acc["count"] * 8])
    return max(v[::2]) - min(v[::2]), max(v[1::2]) - min(v[1::2])

before = [copy.deepcopy(f.attrs["texture"]) for f in (plain, turned, big, own, b1, b2)]
rot0, span0 = shown(turned)[2], {n: uvs_of(n) for n in ("plain", "turned")}
ok(MT.set_texture_size(app, "Brick", 1.0, 0.5), "the size is changed")
ok(near((plain.attrs["texture"]["sw"], plain.attrs["texture"]["sh"], plain.attrs["texture"]["rot"]), (1, 0.5, 30)),
   "a face without a map of its own takes it and keeps its turn")
ok(near(shown(turned)[:2], (1, 0.5)) and abs(shown(turned)[2] - rot0) < 1e-3, "one with its own map shows it, turned as it was")
ok(near(shown(big)[:2], (4, 2)) and big.attrs["texture"]["uvw"] == before[2]["uvw"], "one scaled by hand stays exactly as it was")
ok(own.attrs["texture"] == before[3], "…and so does one with a size of its own and no map")
e = [V(1, 0, 0), V(1, 0, 1)]
ok(all(near(a, b) for a, b in zip(affine_uv(b1.attrs["texture"]["uvw"], e), affine_uv(b2.attrs["texture"]["uvw"], e))),
   "a picture that runs round a corner still does")
span1 = {n: uvs_of(n) for n in span0}
ok(near(span1["turned"], [2 * x for x in span0["turned"]]),
   f"the render's file repeats the picture as many times more ({span0} -> {span1})")
after = [copy.deepcopy(f.attrs["texture"]) for f in (plain, turned, big, own, b1, b2)]
app.viewport.history.undo()
ok([f.attrs["texture"] for f in (plain, turned, big, own, b1, b2)] == before, "one undo step brings all back")
app.viewport.history.redo()
ok([f.attrs["texture"] for f in (plain, turned, big, own, b1, b2)] == after, "and redo")

ed = ME.MaterialEditor(app, "en"); ed.select("Brick")
asked = []
ed._request_sample = lambda: asked.append(scene.materials["Brick"].texture["sw"])
ed.tile_w.setValue(3.0); ed._tile_timer.stop(); ed._apply_tile()
ok(asked == [3.0], "the editor's sample is asked for again, with the new size")
asked.clear(); app.viewport.history.undo(); ed.refresh()
ok(abs(ed.tile_w.value() - 1.0) < 1e-6 and asked == [1.0], "a size changed elsewhere (an undo, Properties) shows in the editor and its sample")
ed.refresh()
ok(asked == [1.0], "…once")
from tools.paint import PaintTool
from types import SimpleNamespace as NS
synced = []
app.window = NS(tray=NS(materials=NS(sync_from_paint=lambda: synced.append(PaintTool.current_texture["sw"]))))
PaintTool.current_material = scene.materials["Brick"]; PaintTool.current_texture = dict(scene.materials["Brick"].texture)
MT.set_texture_size(app, "Brick", 5.0, 2.5)
ok(synced == [5.0] and PaintTool.current_material is scene.materials["Brick"], "Properties and the Paint tool take the size set here")
print("FAILED" if fails else "ALL PASS")
sys.exit(1 if fails else 0)
