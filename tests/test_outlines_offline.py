"""The outlines of a render are drawn by the app (outlines.py, Croquis' engine), not by Blender's Freestyle: a transparent layer from the
model's geometry and the render's camera. Offscreen, no Blender. argv: <ingetrazo-src> <render-studio repo>"""
import math, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QImage, QVector3D
from core.camera import OrbitCamera
from core.group import Group
from core.mesh import Mesh
from core.scene import Scene
from render_studio import outlines, settings_store, panel as P

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

scene = Scene()
m = Mesh(); V = QVector3D
x0, y0, x1, y1, z1 = -2, -1.5, 2, 1.5, 2
for q in ([V(x0, y0, 0), V(x1, y0, 0), V(x1, y0, z1), V(x0, y0, z1)], [V(x1, y0, 0), V(x1, y1, 0), V(x1, y1, z1), V(x1, y0, z1)],
          [V(x1, y1, 0), V(x0, y1, 0), V(x0, y1, z1), V(x1, y1, z1)], [V(x0, y1, 0), V(x0, y0, 0), V(x0, y0, z1), V(x0, y1, z1)],
          [V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)]):
    m.add_face(q)
scene.groups.append(Group(m, name="box"))
cam = OrbitCamera(); cam.target = V(0, 0, 1); cam.distance = 9; cam.yaw = math.radians(-40); cam.pitch = math.radians(25)
class VP:                                         # no 3D view: the scene's own geometry
    def __init__(self): self.scene = scene
tmp = Path(tempfile.mkdtemp())
st = lambda **kw: settings_store.style({"mode": "none", "width": 2.0, "color": [0.0, 0.0, 0.0], **kw})

ok(not outlines.wanted({"mode": "none", "width": 0}) and outlines.wanted({"mode": "none", "width": 1}) and outlines.wanted({"mode": "sketch", "width": 0}),
   "outlines are wanted with a width, and always in a sketch")
ok(outlines.write_layer(VP(), cam, 640, 360, st(width=0.0), tmp / "none.png") is None, "no width, no layer")
p = outlines.write_layer(VP(), cam, 640, 360, st(), tmp / "a.png")
img = QImage(p)
ok(p and img.width() == 640 and img.height() == 360 and img.hasAlphaChannel(), "the layer is a transparent picture of the render's size")
ink = sum(1 for y in range(0, 360, 2) for x in range(0, 640, 2) if img.pixelColor(x, y).alpha() > 128)
ok(60 < ink < 6000, f"…with ink on the box's edges and nothing elsewhere ({ink} sampled pixels)")
ok(img.pixelColor(2, 2).alpha() == 0, "…transparent where there is no line")
thick = QImage(outlines.write_layer(VP(), cam, 640, 360, st(width=6.0), tmp / "b.png"))
ink2 = sum(1 for y in range(0, 360, 2) for x in range(0, 640, 2) if thick.pixelColor(x, y).alpha() > 128)
ok(ink2 > ink * 1.5, f"a thicker width inks more ({ink} → {ink2})")
red = QImage(outlines.write_layer(VP(), cam, 640, 360, st(color=[1.0, 0.0, 0.0]), tmp / "c.png"))
px = next(red.pixelColor(x, y) for y in range(360) for x in range(640) if red.pixelColor(x, y).alpha() > 200)
ok(px.red() > 200 and px.green() < 40 and px.blue() < 40, "…in the colour chosen")
ls0, ls1 = outlines.line_style({"mode": "sketch", "width": 1.5, "noise": 0.0, "extend": 0.0}, 360), outlines.line_style({"mode": "sketch", "width": 1.5, "noise": 1.0, "extend": 1.0}, 360)
ok(ls0.hand == 0.0 and ls0.overshoot == 0.0 and ls1.hand == 1.0 and ls1.overshoot == 2.0, "the sketch's two sliders are the hand and the overshoot")
ok(abs(ls0.width * 360 / 1000 - 1.5) < 1e-9, "the width stays in pixels of the picture, whatever its size")
loose = QImage(outlines.write_layer(VP(), cam, 640, 360, st(mode="sketch", noise=1.0, extend=1.0), tmp / "d.png"))
tidy = QImage(outlines.write_layer(VP(), cam, 640, 360, st(mode="sketch", noise=0.0, extend=0.0), tmp / "e.png"))
diff = sum(1 for y in range(0, 360, 2) for x in range(0, 640, 2) if (loose.pixelColor(x, y).alpha() > 128) != (tidy.pixelColor(x, y).alpha() > 128))
ok(diff > 40, f"a loose hand draws other lines than a ruler ({diff} pixels differ)")
again = QImage(outlines.write_layer(VP(), cam, 640, 360, st(mode="sketch", noise=1.0, extend=1.0), tmp / "f.png"))
ok(again == loose, "…and the same view always gives the same drawing")
# ---- edges from a triangle soup (an original that comes without its edge list)
import numpy as np
def cube_tris(h=1.0):
    P = np.array([[x, y, z] for z in (0, h) for y in (0, 1) for x in (0, 1)], dtype=float)
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return np.array([[P[a], P[b], P[c]] for q in quads for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
hard, soft, sn = outlines.edges_from_triangles(cube_tris())
ok(len(hard) == 12 and len(soft) == 0, f"a cube's triangles give its 12 edges, and no line for the diagonals of its faces ({len(hard)} hard, {len(soft)} soft)")
ang = np.linspace(0, 2 * math.pi, 25)[:-1]
ring = [(math.cos(a), math.sin(a)) for a in ang]
side = np.array([t for i in range(24) for t in (
    [(*ring[i], 0), (*ring[(i + 1) % 24], 0), (*ring[(i + 1) % 24], 1)], [(*ring[i], 0), (*ring[(i + 1) % 24], 1), (*ring[i], 1)])], dtype=float)
hard, soft, sn = outlines.edges_from_triangles(side)
ok(len(soft) == 24 and len(hard) == 48 and np.isfinite(sn).all(), f"a smooth tube: its sides are soft edges with two normals, its open rims hard ({len(hard)} hard, {len(soft)} soft)")
ok(len(outlines.edges_from_triangles(np.empty((0, 3, 3)))[0]) == 0, "no triangles, no lines")
# ---- the render window: the outlines stay vectors until the picture is saved
from PySide6.QtGui import QColor
from render_studio import preview
base_png = tmp / "base.png"
bimg = QImage(640, 360, QImage.Format_RGB32); bimg.fill(QColor(200, 210, 220)); bimg.save(str(base_png))
ls = outlines.lineset(VP(), cam, 640, 360)
ok(ls is not None and len(ls) > 8 and ls.width == 640 and ls.height == 360, f"the lines are found once, apart from how they are drawn ({len(ls)} of them)")
win = preview.ImageWindow()
win.set_image(base_png)
ok(not win.lines_box.isVisibleTo(win) and win.lines is None, "a picture without outlines shows no outline controls")
style0 = outlines.window_style({"mode": "none", "width": 2.0, "color": [0.0, 0.0, 0.0]})
win.set_outlines(ls, style0, base_png)
dark = lambda a: int((a.astype(int).sum(axis=2) < 300).sum())
ok(win.lines_box.isVisibleTo(win) and dark(win.shown) > 150, f"…with them, the controls show and the lines are in the picture ({dark(win.shown)} dark pixels)")
d0 = dark(win.shown)
win.lines_width.setValue(6.0); win._recompose()
ok(dark(win.shown) > d0 * 1.5, f"thickness restyles the lines at once ({d0} → {dark(win.shown)})")
win.lines_width.setValue(2.0); win.lines_hand.setValue(1.0); win.lines_extend.setValue(1.0); win._recompose()
ok(dark(win.shown) != d0 and win.lines_style()["hand"] == 1.0, "…the hand and the extension too")
win.lines_hand.setValue(0.0); win.lines_extend.setValue(0.0); win.lines_width.setValue(2.0); win._recompose()
win.lines_colour.set_rgb([1.0, 0.0, 0.0]); win._recompose()
red = ((win.shown[..., 0].astype(int) - win.shown[..., 1]) > 120).sum()
ok(red > 100, f"…and the colour ({red} red pixels)")
win.lines_on.setChecked(False); win._recompose()
ok(np.array_equal(win.shown, win.original) and dark(win.shown) == 0, "Show off: the picture as Blender rendered it")
win.lines_on.setChecked(True); win.lines_colour.set_rgb([0.0, 0.0, 0.0]); win._recompose()
out_png = tmp / "saved_flat.png"
ok(win.save_to(str(out_png)) and dark(np.asarray(QImage(str(out_png)).convertToFormat(QImage.Format_RGB888).constBits()).reshape(-1)[: 640 * 360 * 3].reshape(360, 640, 3)) > 100,
   "saving puts the lines in the file")
win._lines_to_initial()
ok(abs(win.lines_width.value() - 2.0) < 0.06 and win.lines_hand.value() == 0.0, "«As rendered» puts the controls back")
win.set_image(base_png)
ok(win.lines is None and not win.lines_box.isVisibleTo(win), "a new picture forgets the outlines")
# ---- a slider whose label changes its text must not change its size while it is dragged
from render_studio import widgets as W
ns = W.NumberSlider(0.0, 4.0, 0.1, "{:.1f} px", special="No outlines")
ns.resize(300, 30); ns.show(); qa.processEvents()
w0, t0 = ns.label.width(), ns.label.text()
ns.setValue(1.5); qa.processEvents()
ok(ns.label.text() != t0 and ns.label.width() == w0 and ns.slider.width() == ns.slider.width(), f"the value label keeps its width when «{t0}» becomes «{ns.label.text()}» ({w0} px)")
widths = set()
for v in (0.0, 0.1, 2.5, 4.0):
    ns.setValue(v); qa.processEvents(); widths.add((ns.label.width(), ns.slider.width()))
ok(len(widths) == 1, f"…and so does the slider, along the whole range ({widths})")
# the side panel: its buttons are inside it, every retouch slider is in view, a handle on its edge hides and shows it
win = preview.ImageWindow(); win.resize(1100, 700); win.set_image(base_png); win.show(); qa.processEvents()
ok(win.side.isAncestorOf(win.reset_btn) and not win.side.isAncestorOf(win.back_btn) and not win.side.isAncestorOf(win.save_btn),
   "Reset retouch is in the side panel; Back to preview and Save image… are not")
ok(all(win.adj_rows[k].isVisibleTo(win) for k in win.adj_rows) and len(win.adj_rows) == 5, "every retouch slider is in view (none folded away)")
ok(win.side.isVisibleTo(win) and win.side_handle.isVisibleTo(win), "the panel and its handle show with the finished picture")
ok(win.bar_final.isAncestorOf(win.back_btn) and win.bar_final.isAncestorOf(win.save_btn) and win.save_btn.isVisibleTo(win), "Back to preview and Save image… are in the bottom bar, in view (Back only shows with the panel of the plug-in)")
win.side_handle.click(); qa.processEvents()
ok(not win.side.isVisibleTo(win) and win.side_handle.isVisibleTo(win), "the handle hides the panel and stays to show it again")
ok(win.save_btn.isVisibleTo(win), "…and with the side panel folded Save image… is still in view")
win.side_handle.click(); qa.processEvents()
ok(win.side.isVisibleTo(win), "…and shows it")
win.set_mode("preview"); qa.processEvents()
ok(not win.side.isVisibleTo(win) and not win.side_handle.isVisibleTo(win) and not win.save_btn.isVisibleTo(win), "in the live preview there is neither panel, handle nor Save")
# ---- the section: no line of what its planes cut away
geom_box = (cube_tris(2.0) * np.array([2.0, 2.0, 1.0]), np.empty((0, 2, 3)), np.empty((0, 2, 3)), np.empty((0, 2, 3)))
half = [(np.array([1.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]))]             # the plane x = 1; what has x > 1 goes
c = outlines.clip_geometry(geom_box, half)
ok(len(c[0]) > 0 and c[0][:, :, 0].max() <= 1.0 + 1e-5 and c[0][:, :, 0].min() >= -1e-9, f"triangles are cut at the plane: nothing beyond it, the rest kept ({len(geom_box[0])} → {len(c[0])})")
areas = lambda T: 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
ok(abs(areas(c[0]).sum() - 12.0) < 1e-3, f"…the area that stays is the cube's half, open at the cut ({areas(c[0]).sum():.3f} of 24, the cut face not there: 12 expected)")
n_out = np.cross(c[0][:, 1] - c[0][:, 0], c[0][:, 2] - c[0][:, 0]); orig = np.cross(geom_box[0][:, 1] - geom_box[0][:, 0], geom_box[0][:, 2] - geom_box[0][:, 0])
ok(np.all(np.linalg.norm(n_out, axis=1) > 0) and (c[0][:, :, 0].mean(axis=1) < 1.0).all(), "…and each piece lies on the kept side")
H = np.array([[[0.0, 0, 0], [2.0, 0, 0]], [[1.5, 0, 0], [3.0, 0, 0]], [[1.2, 1, 0], [2.0, 1, 0]], [[0.0, 2, 0], [0.5, 2, 0]]])
SN = np.full((4, 2, 3), np.nan); SN[:, 0] = (0, 0, 1)
cc = outlines.clip_geometry((np.empty((0, 3, 3)), H, H.copy(), SN), half)
ok(len(cc[1]) == 2 and abs(cc[1][:, :, 0].max() - 1.0) < 1e-5 and np.allclose(sorted(cc[1][:, 1, 0]), [0.5, 1.0]), "edges are cut at the plane or dropped when wholly beyond it")
ok(len(cc[2]) == len(cc[3]) == 2 and np.isnan(cc[3][:, 1]).all(), "…soft edges keep their normals with them")
two_planes = half + [(np.array([0.0, 1.0, 0.0]), np.array([0.0, 1.0, 0.0]))]    # a box's two faces: x > 1 and y > 1 go
c2 = outlines.clip_geometry(geom_box, two_planes)
ok(c2[0][:, :, 0].max() <= 1.0 + 1e-5 and c2[0][:, :, 1].max() <= 1.0 + 1e-5, "several planes (a section box) cut one after the other")
ok(outlines.clip_geometry(geom_box, []) is geom_box, "no plane, nothing changes")
from core import section as ISEC
scene.groups.clear(); scene.groups.append(Group(cube_mesh := Mesh(), name="cube"))
for q in ([V(0,0,0),V(2,0,0),V(2,0,2),V(0,0,2)],[V(2,0,0),V(2,2,0),V(2,2,2),V(2,0,2)],[V(2,2,0),V(0,2,0),V(0,2,2),V(2,2,2)],[V(0,2,0),V(0,0,0),V(0,0,2),V(0,2,2)],[V(0,0,2),V(2,0,2),V(2,2,2),V(0,2,2)],[V(0,0,0),V(0,2,0),V(2,2,0),V(2,0,0)]):
    cube_mesh.add_face(q)
cam2 = OrbitCamera(); cam2.target = V(0, 0, 1); cam2.distance = 12; cam2.yaw = math.radians(-35); cam2.pitch = math.radians(25)
whole = outlines.lineset(VP(), cam2, 640, 360)
plane = ISEC.SectionPlane(V(1, 0, 0), V(1, 0, 0)); scene.section_planes.append(plane); scene.set_active_section(plane)
ok(len(outlines.cut_planes(scene)) == 1, "the active section plane is read")
cut = outlines.lineset(VP(), cam2, 640, 360)
ok(cut is not None and cut.segs.shape != whole.segs.shape or (cut is not None and not np.array_equal(cut.segs, whole.segs)), "with a section on, the lines are not the whole model's")
scene.show_section_cuts = False
ok(outlines.cut_planes(scene) == [], "Section Cuts off: nothing cuts")
scene.show_section_cuts = True
scene.section_planes.clear()
# ---- S2: the rim of the cap, the cap in the depth buffer, the lines where two cuts meet
from render_studio import section as RSEC
from render_studio.croquis_engine import visibility as _vis
scene.groups.clear()
big = Mesh(); scene.groups.append(Group(big, name="big"))
for q in ([V(0,0,0),V(4,0,0),V(4,0,3),V(0,0,3)],[V(4,0,0),V(4,3,0),V(4,3,3),V(4,0,3)],[V(4,3,0),V(0,3,0),V(0,3,3),V(4,3,3)],[V(0,3,0),V(0,0,0),V(0,0,3),V(0,3,3)],[V(0,0,3),V(4,0,3),V(4,3,3),V(0,3,3)],[V(0,3,0),V(4,3,0),V(4,0,0),V(0,0,0)]):
    big.add_face(q)
tr_big = outlines.scene_geometry(scene)[0]
pl_x = (np.array([2.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]))
ch = outlines.plane_chords(tr_big, *pl_x)
ok(len(ch) > 0 and np.allclose(ch[:, :, 0], 2.0, atol=1e-5) and abs(np.linalg.norm(ch[:, 1] - ch[:, 0], axis=1).sum() - 12.0) < 1e-3,
   f"the chords of a plane lie in it and run round the section, 3 × 3 m: 12 m of them ({np.linalg.norm(ch[:, 1] - ch[:, 0], axis=1).sum():.3f})")
lines1, chords1 = outlines.cut_lines(tr_big, [pl_x])
ok(len(lines1) == len(ch), "one cut: its whole rim is the cut's line")
pl_y = (np.array([0.0, 1.5, 0.0]), np.array([0.0, 1.0, 0.0]))
lines2, _c2 = outlines.cut_lines(tr_big, [pl_x, pl_y])
corner = ((np.abs(lines2[:, :, 0] - 2.0) < 1e-5) & (np.abs(lines2[:, :, 1] - 1.5) < 1e-5)).all(axis=1)
ok(corner.any() and abs(np.linalg.norm(lines2[corner][:, 1] - lines2[corner][:, 0], axis=1).sum() - 3.0) < 1e-3,
   "two cuts (a section box's corner): the line where they meet is there, 3 m high")
ok(lines2[:, :, 0].max() <= 2.0 + 1e-5 and lines2[:, :, 1].max() <= 1.5 + 1e-5, "…and no rim lies on the removed side of the other cut")
cam3 = OrbitCamera(); cam3.target = V(2, 1.5, 1.5); cam3.distance = 11; cam3.yaw = math.radians(-40); cam3.pitch = math.radians(22)
cam3.aspect = 640 / 360
M3 = _vis.clip_matrix(cam3)
mask = outlines.cap_mask(chords1[0], M3, 640, 360, True)
cx = M3 @ np.array([2.0, 1.5, 1.5, 1.0]) if False else None
c4 = _vis.to_clip(np.array([[2.0, 1.5, 1.5]]), M3)[0]
px, py = int((c4[0] / c4[3] * 0.5 + 0.5) * 640), int((0.5 - c4[1] / c4[3] * 0.5) * 360)
ok(mask[py, px] and not mask[2, 2] and 2000 < mask.sum() < 40000, f"the cap's picture is filled inside its rim and only there ({int(mask.sum())} pixels)")
class SV:
    def __init__(self): self.scene = scene
with_cap = outlines.lineset(SV(), cam3, 640, 360, planes=[pl_x], cut_outline=True, cap=True)
no_cap = outlines.lineset(SV(), cam3, 640, 360, planes=[pl_x], cut_outline=True, cap=False)
ok(len(with_cap.segs) < len(no_cap.segs), f"the cap hides the model's lines behind it ({len(no_cap.segs)} lines without it, {len(with_cap.segs)} with it)")
ok(len(with_cap.cut) >= 4 and len(outlines.lineset(SV(), cam3, 640, 360, planes=[pl_x], cut_outline=False).cut) == 0,
   "the rim of the cap comes apart from the model's lines, and not when it is not wanted")
style_cut = {"mode": "none", "width": 1.5, "color": [0.0, 0.0, 0.0], "cut": {"on": True, "color": [1.0, 0.0, 0.0], "width": 4.0, "opacity": 1.0, "cap": True, "srgb": True}}
img_cut = outlines.strokes_image(with_cap, style_cut)
_rgba = img_cut.convertToFormat(QImage.Format_RGBA8888)          # (kept: the array points into it)
buf = np.frombuffer(_rgba.constBits(), dtype=np.uint8, count=_rgba.width() * _rgba.height() * 4).reshape(_rgba.height(), _rgba.width(), 4)
red = int(((buf[..., 0] > 180) & (buf[..., 1] < 60) & (buf[..., 3] > 128)).sum()); darkpx = int(((buf[..., 0] < 60) & (buf[..., 3] > 128)).sum())
ok(red > 100 and darkpx > 100, f"the rim has its own colour apart from the model's lines ({red} red, {darkpx} dark pixels)")
style_cut["cut"]["on"] = False
img_off = outlines.strokes_image(with_cap, style_cut)
_rgba2 = img_off.convertToFormat(QImage.Format_RGBA8888)
buf2 = np.frombuffer(_rgba2.constBits(), dtype=np.uint8, count=_rgba2.width() * _rgba2.height() * 4).reshape(_rgba2.height(), _rgba2.width(), 4)
ok(int(((buf2[..., 0] > 180) & (buf2[..., 1] < 60) & (buf2[..., 3] > 128)).sum()) == 0, "…and it is not drawn when switched off")
ok(outlines.wanted({"width": 0, "cut": {"on": True, "width": 2.0}}) and not outlines.wanted({"width": 0, "cut": {"on": False, "width": 2.0}}) and not outlines.wanted({"width": 0}),
   "lines are wanted for the cap's rim even with no outlines for the model; not when both are off")
d = RSEC.clean({"outline": False, "outline_color": [1, 0, 0], "outline_width": 99})
ok(d["outline"] is False and d["outline_color"] == [1.0, 0.0, 0.0] and d["outline_width"] == 20.0 and RSEC.clean(None)["outline"] is True and RSEC.clean(None)["outline_width"] == 2.4,
   "the section options keep the cap's outline (on by default, 2.4 px), held to a sensible range")
# the window restyles it
lw = outlines.lineset(SV(), cam3, 640, 360, planes=[pl_x], cut_outline=True, cap=True)
win3 = preview.ImageWindow(); win3.resize(1100, 700); win3.set_image(base_png)
win3.set_outlines(lw, outlines.window_style(style_cut | {"cut": {"on": True, "color": [0.8, 0.1, 0.1], "width": 3.0, "opacity": 1.0, "cap": True, "srgb": True}}), base_png)
win3.show(); qa.processEvents()
ok(win3.cut_row.isVisibleTo(win3) and win3.cut_width.isVisibleTo(win3), "the render window shows the cut outline's controls when a section cuts")
redw = lambda a: int(((a[..., 0].astype(int) - a[..., 1]) > 90).sum())
r0 = redw(win3.shown)
win3.cut_width.setValue(8.0); win3._recompose()
ok(redw(win3.shown) > r0 * 1.4, f"…thickness restyles the rim at once ({r0} → {redw(win3.shown)} red pixels)")
win3.cut_on.setChecked(False); win3._recompose()
ok(redw(win3.shown) == 0, "…and it can be switched off")
win4 = preview.ImageWindow(); win4.set_image(base_png); win4.set_outlines(ls, style0, base_png); win4.show(); qa.processEvents()
ok(not win4.cut_row.isVisibleTo(win4), "with no section there is no cut outline row")
# ---- a line with no hand is a ruled line: straight, the same width all along; the cut's rim is always straight
from render_studio.croquis_engine import strokes as _st
long_seg = np.array([[20.0, 50.0, 420.0, 90.0]])
def stroke_of(hand, straight=False, width=3.0, seg=long_seg):
    ls_ = _st.LineStyle(hand=hand, width=width, profile_scale=1.0, overshoot=0.0, double_stroke=False, breaks=False, opacity=1.0)
    out = _st.strokes_for(seg, None, ls_, 1000.0, None, straight=straight)
    return out[0].outline, ls_
def centre_and_widths(outline):
    k = len(outline) // 2
    left, right = outline[:k], outline[k:][::-1]
    return (left + right) / 2.0, np.linalg.norm(left - right, axis=1)
def off_line(points, seg):
    a, b = seg[0, :2], seg[0, 2:]
    d = (b - a) / np.linalg.norm(b - a)
    rel = points - a
    return np.abs(rel[:, 0] * d[1] - rel[:, 1] * d[0])
o0, _l = stroke_of(0.0)
c0, w0 = centre_and_widths(o0)
ok(off_line(c0, long_seg).max() < 1e-6, "hand 0: the line is straight (it keeps to the segment)")
ok(np.ptp(w0) < 1e-9 and abs(w0[0] - 3.0) < 1e-9, f"…and the same width all along ({w0.min():.3f} to {w0.max():.3f} px, as asked: 3)")
o1, _l = stroke_of(1.0)
c1, w1 = centre_and_widths(o1)
ok(off_line(c1, long_seg).max() > 0.3 and np.ptp(w1) > 0.2, f"a loose hand still bows, wavers and swells ({off_line(c1, long_seg).max():.2f} px off the line, width {w1.min():.2f}–{w1.max():.2f})")
o2, _l = stroke_of(1.0, straight=True)
c2, w2 = centre_and_widths(o2)
ok(off_line(c2, long_seg).max() < 1e-6, "…but a straight one (the cut's rim) is straight whatever the hand")
ok(len(w2) == len(w1), "(the same pen, only its path is ruled)")
# the whole drawing: with no hand, the strokes of a style are ruled
lsx = outlines.LineSet(np.array([[30.0, 40.0, 300.0, 200.0]]), np.array([False]), np.ones(1), 640, 360,
                       cut=np.array([[300.0, 200.0, 300.0, 40.0], [40.0, 330.0, 280.0, 300.0]]))
sty = {"mode": "none", "width": 3.0, "color": [0, 0, 0], "hand": 0.0, "cut": {"on": True, "color": [1, 0, 0], "width": 5.0, "srgb": True, "opacity": 1.0, "cap": True}}
img_s = outlines.strokes_image(lsx, sty)
_rg = img_s.convertToFormat(QImage.Format_RGBA8888)
arr_s = np.frombuffer(_rg.constBits(), dtype=np.uint8, count=_rg.width() * _rg.height() * 4).reshape(_rg.height(), _rg.width(), 4)
col = (arr_s[..., 0] > 200) & (arr_s[..., 3] > 200)
ys = [int(col[y, 290:311].sum()) for y in (60, 100, 150, 190)]
ok(max(ys) - min(ys) <= 1, f"a vertical rim of 5 px is 5 px wide all along it ({ys})")
# ---- the line extension is a length of the model, in centimetres
ppm = outlines._px_per_m(tr_big, cam3, 640, 360)
ok(ppm is not None and 25 < ppm < 60, f"a metre of the model at its own distance is some {ppm:.0f} px in the picture (perspective, 11 m away)")
lsx2 = outlines.lineset(SV(), cam3, 640, 360, planes=[], cut_outline=False)
ok(lsx2.px_per_m is not None and abs(lsx2.px_per_m - ppm) / ppm < 0.4, f"the line set remembers it (measured where the lines are: near the box middle's, a little nearer), to turn centimetres into pixels ({lsx2.px_per_m:.1f} vs {ppm:.1f})")
corner_segs = np.array([[100.0, 200.0, 300.0, 200.0], [300.0, 200.0, 300.0, 80.0]])           # two lines meeting at a right angle
def reach_past_corner(extend_cm, hand=0.0, px_per_m=40.0, height=360):
    stl = outlines.line_style({"mode": "none", "width": 2.0, "hand": hand, "extend_cm": extend_cm}, height, px_per_m)
    out = _st.strokes_for(corner_segs, None, stl, height, None)
    xs = np.concatenate([o.outline[:, 0] for o in out])
    return float(xs.max() - 300.0), stl
r0, st0 = reach_past_corner(0.0)
r20, st20 = reach_past_corner(20.0)
r50, st50 = reach_past_corner(50.0)
ok(abs(st20.extend_px - 8.0) < 1e-9 and abs(st50.extend_px - 20.0) < 1e-9, f"20 cm at 40 px a metre is 8 px, 50 cm 20 px ({st20.extend_px:.1f}, {st50.extend_px:.1f})")
ok(r0 < 1.5 and abs(r20 - 8.0) < 1.0 and abs(r50 - 20.0) < 1.0, f"a ruler goes exactly as far as asked past its corner: 0, 20 and 50 cm reach {r0:.1f}, {r20:.1f}, {r50:.1f} px")
rh, _s = reach_past_corner(50.0, hand=1.0)
ok(10.0 < rh <= 21.0, f"a loose hand goes a little less or as far ({rh:.1f} px for 20)")
ok(outlines.line_style({"mode": "sketch", "width": 1.5, "noise": 0.5, "extend": 1.0}, 360, 40.0).extend_px > 19.9, "the panel's 100 % is 50 cm (it kept a fraction)")
# the window: the model's lines and the cut's, each with its own switch; a control does what it shows
win5 = preview.ImageWindow(); win5.resize(1100, 700); win5.set_image(base_png)
style_off = outlines.window_style({"mode": "none", "width": 0.0, "color": [0, 0, 0], "cut": {"on": True, "color": [1, 0, 0], "width": 3.0, "opacity": 1.0, "cap": True, "srgb": True}})
win5.set_outlines(lw, style_off, base_png); win5.show(); qa.processEvents()
ok(not win5.lines_on.isChecked() and win5.lines_width.value() == 0.0 and "No outlines" in win5.lines_width.label.text(), "no model outlines in the render: the thickness says «No outlines», the box is off")
ok(not win5.lines_hand.isEnabled() and not win5.lines_extend.isEnabled() and win5.cut_width.isEnabled(), "…the model's hand and extension wait, the cut's thickness works")
darkw = lambda a: int((a.astype(int).sum(axis=2) < 250).sum())
d_start = darkw(win5.shown)
win5.lines_width.setValue(3.0); win5._recompose(); qa.processEvents()
ok(win5.lines_on.isChecked() and darkw(win5.shown) > d_start + 100 and win5.lines_hand.isEnabled(), "moving the thickness from 0 turns the model's outlines on, and they appear")
win5.lines_on.setChecked(False); win5._recompose()
ok(darkw(win5.shown) <= d_start + 5 and redw(win5.shown) > 100, "the model's outlines off: only the cut's rim is left, in its colour")
win5.lines_on.setChecked(True)
ok(win5.lines_width.value() > 0.0, "turning them on again with no thickness gives them a thin one")
r_full = redw(win5.shown)
win5.lines_opacity.setValue(0.3); win5._recompose()
ok(redw(win5.shown) < r_full * 0.8, f"the ink applies to the cut's rim as well ({r_full} → {redw(win5.shown)} red pixels)")
win5.lines_extend.setValue(30.0)
ok(win5.lines_style()["extend_cm"] == 30.0 and "extend" not in win5.lines_style(), "the extension goes out in centimetres")
empty = Scene()
ok(outlines.write_layer(type("E", (), {"scene": empty})(), cam, 640, 360, st(), tmp / "g.png") is None, "an empty view gives no layer (and no error)")
blk = P.apply_style_block({}, scene, {"mode": "none", "width": 3}, lines=str(tmp / "a.png"))
ok(blk["style"]["lines"] == str(tmp / "a.png") and P.apply_style_block({}, scene, {"mode": "none", "width": 3})["style"].get("lines") is None, "the job carries the layer's path")
# the extension in centimetres is measured where the lines are, not at the middle of the model's box: a long row of pillars to the horizon
# (its box's middle far off) must not shrink it
def _cube(x0, y0, z0, x1, y1, z1):
    m = Mesh()
    for q in ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
              [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
              [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]):
        m.add_face([QVector3D(*p) for p in q])
    return m
def _scene_with_row(row):
    s_ = Scene(); s_.groups.append(Group(_cube(0, 0, 0, 2, 2, 1.5), name="near"))
    for i in range(1, 40 if row else 1):
        s_.groups.append(Group(_cube(0.5, -3 * i, 0, 1.5, -3 * i + 1, 2), name=f"p{i}"))
    return s_
cam_r = OrbitCamera(); cam_r.target = QVector3D(1, 0, 1); cam_r.distance = 7; cam_r.yaw = math.radians(-20); cam_r.pitch = math.radians(15)
ls_a = outlines.lineset(type("V", (), {"scene": _scene_with_row(False)})(), cam_r, 960, 531)
ls_b = outlines.lineset(type("V", (), {"scene": _scene_with_row(True)})(), cam_r, 960, 531)
ok(ls_a.px_per_m and ls_b.px_per_m and 0.7 < ls_b.px_per_m / ls_a.px_per_m < 1.4 and ls_a.px_per_m > 60,
   f"the length of an extension is the same with or without a long row behind ({ls_a.px_per_m:.0f} / {ls_b.px_per_m:.0f} px per metre)")
print("FAILED: %s" % fails if fails else "ALL PASS")
sys.exit(1 if fails else 0)
