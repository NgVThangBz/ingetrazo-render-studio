"""The outlines in the PSD: the window adds them as the top layer «Outlines» (psd_append.add_layer) and saves them as an SVG beside it
(outlines.strokes_svg). Offscreen, no Blender: the PSD is written by the very write_psd of studio_scene.py, taken out of its source.
argv: <ingetrazo-src> <render-studio repo> [<out dir>]"""
import ast, os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
OUT = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else tempfile.mkdtemp()
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from pathlib import Path
import numpy as np
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QImage
from render_studio import outlines, psd_append
import psd_reader

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

# write_psd and its helpers, from the Blender script's own source (it cannot be imported without bpy)
tree = ast.parse(open(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), encoding="utf-8").read())
want = {"_psd_channel", "_psd_name_blocks", "write_psd"}
ns = {"np": np}
exec(compile(ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want], []), "studio_scene", "exec"), ns)
write_psd = ns["write_psd"]

Path(OUT).mkdir(parents=True, exist_ok=True)
H, W = 90, 120
pic = np.zeros((H, W, 3), np.uint16); pic[...] = (20000, 30000, 40000)
layers = [{"name": "Sky", "rgb": pic, "mode": "norm"}, {"name": "Direct light", "rgb": (pic // 4).astype(np.uint16), "mode": "lddg"},
          {"name": "Depth", "rgb": pic, "mode": "norm", "visible": False}]
total = np.clip(pic.astype(np.int64) + pic // 4, 0, 65535).astype(np.uint16)

lsx = outlines.LineSet(np.array([[10.0, 10.0, 110.0, 80.0]]), np.array([False]), np.ones(1), W, H)
sty = {"mode": "none", "width": 3.0, "color": [0, 0, 0], "hand": 0.0}
img = outlines.strokes_image(lsx, sty).convertToFormat(QImage.Format_RGBA8888)
rgba = np.frombuffer(img.constBits(), dtype=np.uint8, count=img.bytesPerLine() * H).reshape(H, img.bytesPerLine())[:, :4 * W].reshape(H, W, 4).copy()
ok(int((rgba[..., 3] > 200).sum()) > 50, "the strokes have ink")

for with_alpha in (False, True):
    p = os.path.join(OUT, f"o_{int(with_alpha)}.psd")
    alpha = np.full((H, W), 65535, np.uint16) if with_alpha else None
    write_psd(p, layers, total, alpha)
    before = psd_reader.read(p)
    ok(psd_append.add_layer(p, "Contorns", rgba), f"alpha={with_alpha}: the layer goes in")
    got = psd_reader.read(p)
    names = [l["name"] for l in got["layers"]]
    ok(names == ["Sky", "Direct light", "Depth", "Contorns"], f"…on top, the others as they were ({names})")
    ok(all(np.array_equal(a["rgb"], b["rgb"]) and a["mode"] == b["mode"] and a["flags"] == b["flags"] for a, b in zip(before["layers"], got["layers"])), "…none of them changed")
    top = got["layers"][-1]
    ok(top["mode"] == "norm" and not top["flags"] & 2 and top["alpha"] is not None, "…Normal, visible, with its own transparency")
    a8 = rgba[..., 3].astype(np.int64)
    ok(np.array_equal(np.rint(top["alpha"] / 257.0).astype(np.int64), a8), "…its transparency is the strokes'")
    ink = rgba[..., 3] > 250
    ok(bool(ink.any()) and np.all(top["rgb"][ink] == rgba[..., :3][ink].astype(np.uint16) * 257), "…and its colour")
    m0, m1 = before["merged"].astype(np.int64), got["merged"].astype(np.int64)
    ok(np.array_equal(m0[~(rgba[..., 3] > 0)], m1[~(rgba[..., 3] > 0)]), "the merged picture is the same where there is no ink")
    ok(bool(ink.any()) and int(np.abs(m1[ink] - 0).max()) < 600, "…and the ink is in it (black strokes)")
    if with_alpha:
        ok(got["merged_alpha"] is not None and int(got["merged_alpha"].min()) == 65535, "…its transparency kept")
    ok(psd_append.add_layer(p, "Again", rgba, visible=False) and psd_reader.read(p)["layers"][-1]["flags"] & 2, "a hidden one can go on top too")

ok(psd_append.add_layer(os.path.join(OUT, "nothing.psd"), "x", rgba) is False, "no file: False, no error")
bad = os.path.join(OUT, "o_0.psd")
ok(psd_append.add_layer(bad, "x", rgba[:10]) is False, "a layer of another size: False")

svg = outlines.strokes_svg(lsx, sty)
ok(svg.startswith("<svg") and f'width="{W}"' in svg and 'id="outlines"' in svg and "<polygon" in svg and svg.rstrip().endswith("</svg>"), "the SVG: the picture's size, a group of lines, polygons")
import xml.dom.minidom
xml.dom.minidom.parseString(svg)
ok(True, "…and it is well-formed XML")

# the window: Save image… with a PSD beside the render and the outlines still vectors
from render_studio.preview import ImageWindow
from render_studio import depth_fx
src = os.path.join(OUT, "render.png"); dest = os.path.join(OUT, "saved.png")
rgb8 = np.zeros((H, W, 3), np.uint8); rgb8[...] = (78, 117, 156)
QImage(rgb8.data, W, H, 3 * W, QImage.Format_RGB888).copy().save(src)
write_psd(depth_fx.layers_file(src), layers, total, None)
for old in (dest, depth_fx.layers_file(dest), os.path.join(OUT, "saved.svg")):
    if os.path.exists(old): os.remove(old)
w = ImageWindow(); w.set_image(src); w.set_outlines(lsx, outlines.window_style(sty), src); qa.processEvents()
ok(w.save_to(dest), "Save image… with the outlines as vectors")
got = psd_reader.read(depth_fx.layers_file(dest))
ok([l["name"] for l in got["layers"]][-1] == "Outlines" and os.path.isfile(os.path.join(OUT, "saved.svg")), "…the PSD has «Outlines» on top and the SVG is beside it")
ink = psd_reader.read(depth_fx.layers_file(dest))["layers"][-1]["alpha"]
ok(int((ink > 60000).sum()) > 50, "…with the window's ink")
w.lines_on.setChecked(False); qa.processEvents()
for old in (dest, depth_fx.layers_file(dest), os.path.join(OUT, "saved.svg")):
    if os.path.exists(old): os.remove(old)
w.save_to(dest)
ok([l["name"] for l in psd_reader.read(depth_fx.layers_file(dest))["layers"]][-1] == "Depth" and not os.path.exists(os.path.join(OUT, "saved.svg")), "outlines switched off in the window: no layer and no SVG")

w.lines_on.setChecked(True); qa.processEvents()
for old in (dest, depth_fx.layers_file(dest), os.path.join(OUT, "saved.svg")):
    if os.path.exists(old): os.remove(old)
os.replace(depth_fx.layers_file(src), depth_fx.layers_file(src) + ".off")
w.save_to(dest)
ok(os.path.isfile(os.path.join(OUT, "saved.svg")) and not os.path.exists(depth_fx.layers_file(dest)), "no PSD: the SVG is saved all the same")
os.remove(os.path.join(OUT, "saved.svg")); w.outline_files = False
w.save_to(dest)
ok(not os.path.exists(os.path.join(OUT, "saved.svg")), "Output ▸ Layers ▸ Outlines off: no SVG")
print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
