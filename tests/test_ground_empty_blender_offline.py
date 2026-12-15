"""An EMPTY drawing in the LIVE view (a real Blender): the generated ground is made at Z = 0 all the same.
argv: <ingetrazo-src> <render-studio repo> <blender.exe>
(Old docstring:) The ground's material in the LIVE view (a real Blender kept between images): choosing a material of the model
in the Ground group puts it on the generated ground, and a later change of that material's settings follows.
argv: <ingetrazo-src> <render-studio repo> <blender.exe>"""
import json, math, os, sys, tempfile, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
BLENDER = sys.argv[3]
sys.path[:0] = [SRC, REPO]
tmp = tempfile.mkdtemp()
os.environ["XDG_CACHE_HOME"] = os.path.join(tmp, "cache")
from PySide6.QtCore import QCoreApplication, QSettings
QCoreApplication.setOrganizationName("rs-test"); QCoreApplication.setApplicationName("rs-test")
QSettings.setDefaultFormat(QSettings.IniFormat); QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, os.path.join(tmp, "ini"))
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QColor, QImage, QVector3D
from core.camera import OrbitCamera
from core.group import Group
from core.materials import Material
from core.mesh import Mesh
from core.scene import Scene
from render_studio import panel as P
from render_studio.live import LiveSession

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
def wait(cond, secs=180.0):
    t0 = time.time()
    while not cond() and time.time() - t0 < secs:
        qa.processEvents(); time.sleep(0.01)
    return cond()


class VP:
    def __init__(self):
        self.camera = OrbitCamera(); self.camera.target = QVector3D(0, 0, 0.5); self.camera.distance = 16
        self.camera.yaw = math.radians(-50); self.camera.pitch = math.radians(35)
    def width(self): return 800
    def height(self): return 600
    def update(self): pass
class App:
    def __init__(self):
        self.scene = Scene(); self.viewport = VP(); self.data = {}
    def document_data(self, d=None): return json.loads(json.dumps(self.data)) if self.data else d
    def set_document_data(self, v): self.data = json.loads(json.dumps(v))
    def on_document_changed(self, fn): pass

app = App()
panel = P.StudioPanel(app)
panel.blender = lambda: object()
panel.bg_mode.setCurrentIndex(panel.bg_mode.findData("sky"))
live = LiveSession(panel, argv_factory=lambda job, script: [BLENDER, "-b", "--factory-startup", "--python", str(script), "--", str(job)])
panel._live = live
images = []
live.image.connect(lambda p: images.append(str(p)))
live.start()
ok(wait(lambda: len(images) >= 1 and live._ready and not live._busy), "the live view starts on an empty drawing")
wait(lambda: live._done_key is not None and live._ready and not live._busy)
job = json.load(open(live._work / "job.json"))
g = job.get("ground")
ok(g is not None and abs(g["z"]) < 0.01 and g["size"] >= 1000, f"the job has a ground at Z=0 ({g})")
with_ground = images[-1]
n = len(images)
panel.ground.setChecked(False)
ok(wait(lambda: len(images) > n and live._ready and not live._busy), "unticking it makes a new picture")
wait(lambda: live._done_key is not None and live._ready and not live._busy)
time.sleep(1.0)
ok(json.load(open(live._work / "job.json")).get("ground") is None, "unticked: no ground")
def bottom(path):
    im = QImage(path); return im.pixelColor(im.width() // 2, int(im.height() * 0.95)).getRgb()[:3]
a, b = bottom(with_ground), bottom(images[-1])
ok(sum(abs(x - y) for x, y in zip(a, b)) > 15, f"the picture shows the ground: the foot of the image differs with and without it ({a} against {b})")
print("FAILED" if fails else "ALL PASSED", flush=True)
os._exit(1 if fails else 0)
