"""The outlines are drawn through panes of glass (outlines.glass_triangles, segments' glass buffer): the lines of what is behind a pane
show, fainter, and the pane keeps its own edges. Offscreen, no Blender. argv: <ingetrazo-src> <render-studio repo>  [optional 3rd: folder for pictures]"""
import math, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
import numpy as np
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QColor, QImage, QPainter, QVector3D as V
from core.camera import OrbitCamera
from core.group import Group
from core.mesh import Mesh
from core.scene import Scene
from render_studio import outlines, output as O

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

def box(x0, y0, z0, x1, y1, z1, opacity=None):
    m = Mesh()
    faces = ([V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1)], [V(x1, y0, z0), V(x1, y1, z0), V(x1, y1, z1), V(x1, y0, z1)],
             [V(x1, y1, z0), V(x0, y1, z0), V(x0, y1, z1), V(x1, y1, z1)], [V(x0, y1, z0), V(x0, y0, z0), V(x0, y0, z1), V(x0, y1, z1)],
             [V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)], [V(x0, y1, z0), V(x1, y1, z0), V(x1, y0, z0), V(x0, y0, z0)])
    for q in faces:
        f = m.add_face(q)
        if opacity is not None:
            f.attrs["opacity"] = opacity
    return m

def scene_with(glass_opacity):
    s = Scene()
    s.groups.append(Group(box(-1.5, 2, 0, 1.5, 3.5, 2), name="box"))
    s.groups.append(Group(box(-3, 0.5, 0, -2.2, 1.2, 0.8), name="table"))
    s.groups.append(Group(box(-2, 0, 0.2, 2, 0.05, 2.6, opacity=glass_opacity), name="pane"))
    return s
cam = OrbitCamera(); cam.target = V(0, 1.5, 1); cam.distance = 9; cam.yaw = math.radians(-25); cam.pitch = math.radians(12)
class VP:
    def __init__(self, scene): self.scene = scene
W, H = 1280, 720
STYLE = {"mode": "none", "width": 2.0, "color": [0.0, 0.0, 0.0]}

scene = scene_with(0.3)
gl = outlines.glass_triangles(scene)
ok(gl is not None and len(gl[0]) == 12 and np.allclose(gl[1], 0.3), "the faces with an opacity under 99 % are the glass (12 triangles of the pane, opacity 0.3)")
ok(outlines.glass_triangles(scene_with(None)) is None and outlines.glass_triangles(scene_with(1.0)) is None, "no glass, none found")

closed = outlines.lineset(VP(scene), cam, W, H)
opened = outlines.lineset(VP(scene), cam, W, H, through_glass=True)
ok(len(opened.segs) > len(closed.segs), f"with the glass out of the way more lines show ({len(closed.segs)} → {len(opened.segs)})")
ok(closed.fade is None or np.all(closed.fade == 1.0), "by default (glass hides) nothing is faded")
ok(opened.fade is not None and len(opened.fade) == len(opened.segs) and opened.fade.min() < 0.95 and opened.fade.min() >= outlines.GLASS_FADE_MIN - 1e-9,
   f"the lines behind the pane keep only part of their ink (down to {opened.fade.min():.2f})")
ok((opened.fade == 1.0).sum() >= 8, "the lines in front of the glass (the pane's border, the box beside) keep all of it")
faint = scene_with(0.9)
o2 = outlines.lineset(VP(faint), cam, W, H, through_glass=True)
ok(o2.fade.min() < opened.fade.min(), "the more opaque the glass, the fainter what is behind it")
# the same fast and slow geometry path: the 3D view hands its triangles in 32 bits
g = outlines.scene_geometry(scene)
g32 = (g[0].astype(np.float32).astype(np.float64),) + tuple(g[1:])
o3 = outlines.lineset(VP(scene), cam, W, H, geom=g32, through_glass=True)
ok(abs(len(o3.segs) - len(opened.segs)) <= 2, f"…and the same with the triangles as 32-bit numbers ({len(o3.segs)} lines)")
# nothing to see through: the same lines as ever
plain = scene_with(None)
a, b = outlines.lineset(VP(plain), cam, W, H), outlines.lineset(VP(plain), cam, W, H, through_glass=True)
ok(len(a.segs) == len(b.segs) and np.allclose(a.segs, b.segs), "a model with no glass draws exactly as before")
ink = outlines.strokes_image(opened, STYLE)
ink0 = outlines.strokes_image(closed, STYLE)
def alpha_sum(img):
    return sum(img.pixelColor(x, y).alpha() for y in range(0, img.height(), 3) for x in range(0, img.width(), 3))
ok(alpha_sum(ink) > alpha_sum(ink0), "the picture of the lines has more ink with the glass see-through")
from render_studio import look_model, params, settings_store
ok(settings_store.style({})["through_glass"] is True and params.defaults()["outline.through_glass"] is True, "the Style ▸ Outline setting is on by default")
ok(look_model.style_of({"outline.through_glass": False})["through_glass"] is False
   and look_model.from_v1({"style": settings_store.style({"through_glass": False})}).get("outline.through_glass") is False, "…it can be turned off and comes back from the style")
ok(O.clean({})["outlines"] is True and O.clean({"outlines": False})["outlines"] is False and O.clean({"projection": "360"})["outlines"] is False,
   "Output ▸ Layers ▸ Outlines: on by default, off, and not for a panorama")
if len(sys.argv) > 3:
    out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    for name, ls in (("before", closed), ("after", opened)):
        img = QImage(W, H, QImage.Format_ARGB32_Premultiplied); img.fill(QColor(215, 232, 245))
        outlines.composite(img, ls, STYLE).save(str(out / f"glass_{name}.png"))
print("FAILED" if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
