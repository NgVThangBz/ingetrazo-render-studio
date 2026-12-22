"""The built-in styles look the same with EEVEE as with Cycles: a box in the sun, through the real panel and a REAL Blender.
argv: <ingetrazo-src> <render-studio repo> <out dir> <blender.exe>"""
import json, os, subprocess, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["RENDER_STUDIO_HOME"] = tempfile.mkdtemp()
SRC, REPO, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
BLENDER = sys.argv[4]
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from pathlib import Path
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtCore import QCoreApplication, QSettings
from PySide6.QtGui import QImage, QVector3D as V
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
QCoreApplication.setOrganizationName("render_studio_styles"); QCoreApplication.setApplicationName("render_studio_styles")
import reference_cases as R
from core.camera import OrbitCamera
from core.scene import Scene
from render_studio import panel as P, preset_files

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

W, H, S = 480, 270, 2.0
scene = Scene()
a, b = (-S, S)
for quad in (((a, a, 0), (b, a, 0), (b, a, 4), (a, a, 4)), ((b, a, 0), (b, b, 0), (b, b, 4), (b, a, 4)), ((b, b, 0), (a, b, 0), (a, b, 4), (b, b, 4)),
             ((a, b, 0), (a, a, 0), (a, a, 4), (a, b, 4)), ((a, a, 4), (b, a, 4), (b, b, 4), (a, b, 4)), ((a, b, 0), (b, b, 0), (b, a, 0), (a, a, 0))):
    scene.mesh.add_face([V(*p) for p in quad])

class App(R.App):
    def __init__(self):
        self.scene, self.viewport, self.data = scene, R._Viewport(scene, OrbitCamera()), {}

app = App()
cam = app.viewport.camera
cam.target, cam.distance, cam.yaw, cam.pitch, cam.aspect = V(0, 0, 1.6), 14, -0.9, 0.45, W / H
panel = P.StudioPanel(app)

def render(name, engine):
    work = Path(OUT) / f"{name}-{engine}"
    job, script = P.write_studio_job(
        scene, cam, work, panel.preset.currentData(), panel.slider_values(), engine=engine, quality=0, width=W, height=H, ground=panel.ground.isChecked(),
        ground_shadow=panel.ground_shadow.isChecked(), flat=panel.flat_settings(), shadows=panel.shadow_settings(), fine=panel.fine_settings(),
        style=panel.style_settings(), ground_look=panel.ground_look_settings(), viewport=app.viewport)
    data = json.loads(Path(job).read_text(encoding="utf-8"))
    data["sun"] = [-0.6139, -0.5166, 0.5969]                    # (the drawing's own follows the clock)
    Path(job).write_text(json.dumps(data), encoding="utf-8")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(script), "--", str(job)], capture_output=True, text=True, errors="replace")
    (work / "blender.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    img = QImage(data["output"])
    ok(not img.isNull() and "failed" not in r.stdout, f"{name}, {engine}: rendered")
    return img

def patch(img, x0, x1, y0, y1):
    """The colours of a rectangle given in shares of the picture, from its darkest pixel to its lightest."""
    px = [img.pixelColor(x, y) for x in range(int(x0 * W), int(x1 * W)) for y in range(int(y0 * H), int(y1 * H))]
    return sorted(((c.red(), c.green(), c.blue()) for c in px), key=sum)

SHADED, LIT, FLOOR = (0.535, 0.61, 0.46, 0.60), (0.40, 0.49, 0.52, 0.66), (0.65, 0.78, 0.64, 0.74)    # two sides of the box, its shadow
BESIDE = (0.60, 0.63, 0.70, 0.74)                                                                       # the shadow, at the foot of the box
styles = {k: s for k, _n, s in preset_files.builtins()}

panel.apply_preset(styles["sketch"]); qa.processEvents()
got = {}
for engine in ("cycles", "eevee"):
    img = render("sketch", engine)
    dark = patch(img, *SHADED)
    paper = dark[int(len(dark) * 0.8)]                          # between the lines of the hatching
    got[engine] = paper
    ok(max(paper) - min(paper) <= 12, f"sketch, {engine}: the shaded side is grey, not blue ({paper})")
    ok(sum(paper) - sum(dark[int(len(dark) * 0.05)]) > 120, f"sketch, {engine}: ...and hatched ({dark[int(len(dark) * 0.05)]} on {paper})")
    lit = patch(img, *LIT)
    ok(sum(lit[-1]) - sum(lit[int(len(lit) * 0.05)]) < 60, f"sketch, {engine}: the side in the sun is not ({lit[int(len(lit) * 0.05)]} to {lit[-1]})")
ok(max(abs(p - q) for p, q in zip(*got.values())) < 45, f"sketch: both engines alike ({got})")

panel.apply_preset(styles["plan"]); qa.processEvents()
for engine in ("cycles", "eevee"):
    img = render("plan", engine)
    far, near = patch(img, *FLOOR), patch(img, *BESIDE)
    middle = [far[len(far) // 2], near[len(near) // 2]]
    ok(sum(middle[0]) < 3 * 215 and max(abs(p - q) for p, q in zip(*middle)) < 12, f"plan, {engine}: the shadow is whole, also beside the box ({middle})")
print("FAILED" if fails else "ALL OK"); os._exit(1 if fails else 0)
