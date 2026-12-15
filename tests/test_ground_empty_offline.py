"""The generated ground of a drawing with nothing drawn: IngeTrazo's job has none (it measures the model), Render Studio puts
one at Z = 0. A drawing with geometry keeps IngeTrazo's own ground, untouched.
argv: <ingetrazo-src> <render-studio repo>"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from PySide6.QtGui import QVector3D as V
from core.group import Group
from core.mesh import Mesh
from core.scene import Scene
from render_studio import ground

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

empty = Scene()
g = ground.empty_scene_ground(empty, {"ground": None})
ok(g is not None and g["z"] < 0.0 and abs(g["z"]) < 0.01 and g["size"] >= 1000 and len(g["color"]) == 3, f"an empty drawing gets a ground at Z=0 ({g})")
ok(ground.empty_scene_ground(empty, {"ground": None, "panorama": {"path": "x"}})["shadows_only"] is True, "over a panorama only the shadows show")
ok(ground.empty_scene_ground(empty, {"ground": None, "transparent": True})["shadows_only"] is True, "over a transparent background only the shadows show")
ok(ground.empty_scene_ground(empty, {"ground": None, "style_sky": {"ground": [0.1, 0.2, 0.3]}})["color"] == [0.1, 0.2, 0.3], "the style's ground colour is taken")
ok(ground.empty_scene_ground(empty, {"ground": {"z": 1}}) is None, "a job that has a ground is left alone")

box = Scene()
m = Mesh()
m.add_face([V(0, 0, 0), V(1, 0, 0), V(1, 1, 0), V(0, 1, 0)])
box.groups.append(Group(m, name="plate"))
ok(ground.empty_scene_ground(box, {"ground": None}) is None, "a drawing with geometry: nothing added (IngeTrazo's ground stands)")
print("FAILED" if fails else "ALL OK"); sys.exit(1 if fails else 0)
