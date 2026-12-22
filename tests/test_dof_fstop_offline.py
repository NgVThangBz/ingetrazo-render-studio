"""«Depth of field» in f-numbers: the slider says the lens's f-number its blur means for this camera, the same Blender is given
(``view_camera.dof_fstop`` is ``studio_scene.dof_fstop``); with the Aperture set (Expert: an f-number of its own) the slider says
that f-number and is greyed.
argv: <ingetrazo-src> <render-studio repo>"""
import math, os, re, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["RENDER_STUDIO_HOME"] = tempfile.mkdtemp()
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
import reference_cases as R
from render_studio import params, view_camera as VC, widgets

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

# -- the same maths as Blender's script (which cannot be imported here: it is read as text)
src = open(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), encoding="utf-8").read()
body = re.search(r"\ndef dof_fstop\(.*?\n    return max\(0\.1, min\(32\.0, n\)\)\n", src, re.S).group(0)
share = float(re.search(r"\nDOF_SHARE = ([0-9.]+)", src).group(1))
blender = {"DOF_SHARE": share}
exec(body, blender)
for args in ((35.0, 36.0, 10.0, 0.6, 1600, 900, "VERTICAL"), (50.0, 36.0, 4.0, 0.2, 1000, 1000, "VERTICAL"),
             (24.0, 36.0, 30.0, 1.0, 900, 1600, "HORIZONTAL"), (35.0, 36.0, 200.0, 1.0, 1600, 900, "AUTO")):
    ok(abs(VC.dof_fstop(*args, share=share) - blender["dof_fstop"](*args)) < 1e-9, f"the panel's f-number is Blender's {args}")

cam = {"eye": [0, -10, 2], "target": [0, 0, 2], "fov_deg": 40.0, "perspective": True}
n = VC.equivalent_fstop(cam, 0.6, 0.0, 16 / 9)
lens = 24.0 / (2.0 * math.tan(math.radians(20.0)))                 # Blender's angle_y on its 24 mm sensor height
ok(abs(n - blender["dof_fstop"](lens, 36.0, 10.0, 0.6, 1600, 900, "VERTICAL")) < 1e-6, f"10 m away, 60 %: f/{n:.2f}")
ok(VC.equivalent_fstop(cam, 1.0) < n < VC.equivalent_fstop(cam, 0.3), "more blur, a smaller f-number")
ok(VC.equivalent_fstop(cam, 0.6, 3.0) > n, "focused nearer, the same blur needs less aperture (a larger f-number)")
ok(VC.equivalent_fstop(cam, 0.0) is None and VC.equivalent_fstop(dict(cam, perspective=False), 0.6) is None,
   "no f-number with no depth of field or a parallel view")

# -- the panel
ok(not params.BY_KEY["camera.fstop"].simple, "the Aperture stays in Expert: the simple view only says the f-number")
panel = R.panel()
panel.show()
qa.processEvents()
row = panel.slider_rows["dof"]
widgets.set_value(panel.sliders["dof"], 0.0)
qa.processEvents()
ok(row.value_label.text() == "0%", f"0: no f-number ({row.value_label.text()!r})")
widgets.set_value(panel.sliders["dof"], 0.6)
qa.processEvents()
text = row.value_label.text()
d = VC.camera_dict(panel.app.viewport.camera)
want = VC.equivalent_fstop(d, widgets.value(panel.sliders["dof"]), 0.0, panel._aspect())
ok(text.startswith("60% · f/") and abs(float(text.split("f/")[1]) - want) < 0.01, f"60 %: says the f-number ({text!r}, f/{want:.2f})")
widgets.set_value(panel.sliders["focus"], 3.0)
qa.processEvents()
ok(row.value_label.text() != text, f"a nearer focal point, another f-number ({row.value_label.text()!r})")
fstop = panel.fine.control("camera.fstop")
fstop.setValue(2.8)
qa.processEvents()
ok(row.value_label.text() == "f/2.8" and not row.slider.isEnabled(), f"with the Aperture set: its f-number, the slider greyed ({row.value_label.text()!r})")
ok(panel.fine_settings().get("camera.fstop") == 2.8, "…and it is what the picture takes")
fstop.setValue(0.0)
qa.processEvents()
ok(row.slider.isEnabled() and "· f/" in row.value_label.text(), "Automatic again: the slider works and says its f-number")
for card in panel.findChildren(widgets.Card):
    card.set_open(card.objectName() == "camera" or "Camera" in card.title() or "Càmera" in card.title())
panel.tabs.setCurrentIndex(0)
for _ in range(5):
    qa.processEvents()
shown = [w for w in panel.findChildren(type(row.value_label)) if w.isVisible() and w.text() == row.value_label.text()]
ok(shown and all(w.width() >= w.fontMetrics().horizontalAdvance("100% · f/0.10") for w in shown),
   f"the longest value fits where it is shown ({[w.width() for w in shown]})")
sys.exit(1 if fails else 0)
