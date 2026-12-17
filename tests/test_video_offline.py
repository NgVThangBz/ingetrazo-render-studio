"""The video of the scenes, without Blender (a stand-in speaks its protocol): the frames and their cameras, the panel's
Video mode, rendering each different frame once, the panel and the drawing left as they were, cancel and go on.
argv: <ingetrazo-src> <render-studio repo>"""
import json, os, sys, tempfile, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
qa.setOrganizationName("RenderStudioTest"); qa.setApplicationName("video")
from PySide6.QtGui import QVector3D
from core import render_blender as rb
from core.camera import OrbitCamera
from core.history import History
from core.saved_views import SavedView
from core.scene import Scene
from render_studio import panel as P, video as V

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

class VP:
    def __init__(self, scene):
        self.scene = scene; self.history = History(scene); self.listeners = []
        self.camera = OrbitCamera()
    def notify_scene_changed(self):
        for fn in self.listeners: fn()
    def update(self): pass
    def width(self): return 1600
    def height(self): return 900
class Win:
    _current_path = None
    asked = 0
    def ask_animation(self): Win.asked += 1
class App:
    api_version = 2
    def __init__(self):
        self.scene = Scene(); self.viewport = VP(self.scene); self.key = "render_studio"; self.window = Win()
    def document_data(self, default=None):
        d = (self.scene.plugin_data or {}).get(self.key)
        return json.loads(json.dumps(d)) if d is not None else default
    def set_document_data(self, v):
        from core.history import SetPluginDataCommand
        self.viewport.history.execute(SetPluginDataCommand(self.key, v)); self.viewport.notify_scene_changed()
    def on_document_changed(self, fn): self.viewport.listeners.append(fn)

QSettings().setValue("render_studio/output_mode", "view")
QSettings().setValue("render_studio/video_fps", 24)
QSettings().setValue("render_studio/video_water", False)
cache = Path(tempfile.mkdtemp())
rb.work_base = lambda: cache / "render"                      # never this computer's own render folder
app = App(); scene = app.scene
scene.animation.transition, scene.animation.pause = 0.5, 0.5
panel = P.StudioPanel(app)
looks = [panel.preset.itemData(i) for i in range(panel.preset.count())]
for n, d in enumerate((11.0, 22.0, 33.0)):
    panel.preset.setCurrentIndex(panel.preset.findData(looks[n + 1]))
    cam = OrbitCamera(); cam.distance = d
    scene.saved_views.append(SavedView.capture(f"Scene {n + 1}", scene, cam))
panel.preset.setCurrentIndex(panel.preset.findData(looks[0]))
panel._save_document_settings()

# -- the frames -------------------------------------------------------------------------------
path = V.path_of(scene.saved_views, scene, 24)
cams, order = V.cameras_of(app.viewport.camera, scene.saved_views, path)
ok(len(path) == 61 and len(order) == 61, f"2.5 s at 24 fps: 61 frames ({len(path)})")
ok(len(cams) == len(set(order)) and len(cams) < len(order) and order == sorted(order),
   f"a pause is one picture repeated ({len(cams)} different of {len(order)})")
ok(abs(cams[0].distance - 11.0) < 1e-6 and abs(cams[-1].distance - 33.0) < 1e-6, "from the first scene's camera to the last's")
ok(app.viewport.camera.distance not in (11.0, 33.0), "the 3D view's camera is not moved")

# -- the Output tab ---------------------------------------------------------------------------
tab = panel.output_tab
panel.show()
panel.expert.accordion.setChecked(False)
for card in panel._page_cards(): card.set_open(True)
panel.tabs.setCurrentWidget(next(panel.tabs.widget(i) for i in range(panel.tabs.count())
                                 if panel.tabs.widget(i) is tab or panel.tabs.widget(i).isAncestorOf(tab)))
qa.processEvents()
ok(tab.isAncestorOf(tab.scene_list) and tab.isAncestorOf(tab.fps), "the scene list and the video's controls are inside the tab")
ok(not tab.video_box.isVisibleTo(tab), "no video controls in «Current view»")
tab.mode_video.setChecked(True); qa.processEvents()
ok(tab.scenes_box.isVisibleTo(tab) and tab.video_box.isVisibleTo(tab) and tab.scene_list.count() == 3,
   "«Video» lists the scenes and shows the video's controls")
ok(tab.video_fps() == 24 and "61" in tab.video_note.text(), f"frames per second and how long ({tab.video_note.text()})")
ok("0.5" in tab.times_btn.text(), f"the drawing's times on the button ({tab.times_btn.text()})")
tab.times_btn.click()
ok(Win.asked == 1, "…which opens the program's own animation settings")
tab.scene_list.item(2).setCheckState(__import__("PySide6").QtCore.Qt.Unchecked)
ok("37" in tab.video_note.text(), f"unticking a scene shortens it ({tab.video_note.text()})")
tab.mode_view.setChecked(True); qa.processEvents()
ok(not tab.video_box.isVisibleTo(tab) and not tab.scenes_box.isVisibleTo(tab), "back to «Current view»: both hidden")
tab.mode_video.setChecked(True); tab._tick_scenes(True)

# -- what it says before starting -------------------------------------------------------------
tab.folder.setText("")
ok(panel.render_main() is None and "folder" in panel.status.text().lower(), f"with no folder ({panel.status.text()})")
out = Path(tempfile.mkdtemp())
tab.folder.setText(str(out)); tab.pattern.setText("tour")
tab._tick_scenes(False); tab.scene_list.item(0).setCheckState(__import__("PySide6").QtCore.Qt.Checked)
ok(panel.render_main() is None and "two" in panel.status.text().lower(), f"with one scene ({panel.status.text()})")
tab._tick_scenes(True)

# -- a video, with a stand-in for Blender ------------------------------------------------------
log = cache / "blender.log"
os.environ["FAKE_BLENDER_LOG"] = str(log)
class Found:
    command = [sys.executable, os.path.join(REPO, "tests", "fake_blender.py")]
    version = "test"
panel.check_blender = lambda: Found
encodes = []
real_encode = V.VideoRun._encode
def fake_encode(run):
    encodes.append([str(run.frame_path(i)) for i in run.order])
    run.stage = "encode"
    run.part = run.root / "video-part.mp4"
    run.part.write_bytes(b"mp4")
    run.proc = run._process([sys.executable, "-c", "pass"])
V.VideoRun._encode = fake_encode

def wait(win, results, seconds=60):
    t = time.time()
    while not results and time.time() - t < seconds:
        qa.processEvents(); time.sleep(0.01)

def renders():
    return sum(1 for l in log.read_text().splitlines() if l.startswith("render ")) if log.is_file() else 0

before, stored = panel.settings_dict(), json.dumps(app.document_data({}), sort_keys=True)
view_distance = app.viewport.camera.distance
win = panel.render_main()
results = []
def watch():
    qa.processEvents()
    run = win.run
    run.finished.connect(lambda how, what: results.append((how, what)))
while win.run is None: qa.processEvents()
run = win.run
run.finished.connect(lambda how, what: results.append((how, what)))
wait(win, results)
ok(results and results[0][0] == "done", f"the video is made ({results} {win.status.text()[:300]})")
ok((out / "tour.mp4").is_file(), "…in the Output tab's folder, with its name")
ok(renders() == len(run.requests) and len(run.requests) < len(run.order), f"each different frame rendered once ({renders()} of {len(run.order)})")
ok(len(encodes[-1]) == 61 and len(set(encodes[-1])) == len(run.requests), "the video has every frame, the pauses repeated")
job = json.loads((run.job_dir / "job.json").read_text(encoding="utf-8"))
ok(job["serve"] and job["width"] % 2 == 0 and job["height"] % 2 == 0, "one Blender serves the frames, at an even size")
ok(run.requests[0]["persistent"] and run.requests[0]["samples"] == job["samples"], "with the render's samples")
ok(panel.settings_dict() == before, "the panel's settings are as they were")
ok(json.dumps(app.document_data({}), sort_keys=True) == stored, "nothing saved in the drawing")
ok(app.viewport.camera.distance == view_distance and not panel._batch, "the view is as it was")
ok(not run.frames_dir.exists(), "the frames are removed once the video is made")

# -- cancel, and go on ------------------------------------------------------------------------
log.unlink()
results.clear()
win = panel.render_video()
while win.run is None: qa.processEvents()
run = win.run
run.finished.connect(lambda how, what: results.append((how, what)))
def cut(done, total, what):
    if run.rendered_now == 3:
        ok(panel.render() is False and panel.render_scenes() is None, "no other render while the video is made")
        run.cancel()
run.progress.connect(cut)
wait(win, results)
kept = len(list(run.frames_dir.glob("frame-*.png")))
ok(results and results[0][0] == "cancelled" and kept == 3, f"cancelled, with the frames rendered kept ({results}, {kept})")
ok(not (out / "tour-2.mp4").exists(), "…and no video")
log.unlink()
results.clear()
win = panel.render_video()
while win.run is None: qa.processEvents()
run = win.run
run.finished.connect(lambda how, what: results.append((how, what)))
wait(win, results)
ok(results and results[0][0] == "done" and run.reused == 3 and renders() == len(run.requests) - 3,
   f"asked again it goes on where it was ({run.reused} kept, {renders()} rendered)")
ok((out / "tour-2.mp4").is_file(), "a video is never written over another")

# -- anything changed: from the start ----------------------------------------------------------
results.clear()
win = panel.render_video()
while win.run is None: qa.processEvents()
run = win.run
run.finished.connect(lambda how, what: results.append((how, what)))
run.progress.connect(lambda d, t, w: run.cancel() if run.rendered_now == 2 else None)
wait(win, results)
scene.saved_views[2].distance = 44.0
results.clear()
win = panel.render_video()
while win.run is None: qa.processEvents()
run = win.run
run.finished.connect(lambda how, what: results.append((how, what)))
wait(win, results)
ok(results and results[0][0] == "done" and run.reused == 0, f"a changed scene renders everything again ({run.reused})")

# -- moving water ------------------------------------------------------------------------------
def make():
    results.clear()
    win = panel.render_video()
    while win.run is None: qa.processEvents()
    run = win.run
    run.finished.connect(lambda how, what: results.append((how, what)))
    wait(win, results)
    return run

ok(not tab.water.isVisibleTo(tab) and not tab.water.isChecked(), "no water in the model: no «Water movement», and unticked")
ok(all("water_time" not in r for r in run.requests), "unticked: no frame carries a time")
tab.water.setChecked(True)
run = make()
ok(len(run.requests) < len(run.order) and all("water_time" not in r for r in run.requests),
   "ticked but no water in the model: the pauses are still rendered once")
data = app.document_data({}) or {}
data["materials"] = {"Pool": {"type": "water", "bump": 0.3, "waves": 0.5}}
app.set_document_data(data)
panel.document_changed(); qa.processEvents()
ok(tab.water.isVisibleTo(tab), "the model gets water: «Water movement» is offered")
log.unlink()
run = make()
times = [r.get("water_time") for r in run.requests]
ok(results and results[0][0] == "done" and len(run.requests) == len(run.order) == renders(),
   f"with water every frame is rendered, pauses too ({renders()} of {len(run.order)})")
ok(times == [i / 24 for i in range(len(times))], "each frame at its own instant")
ok(run.requests[0]["camera"] == run.requests[1]["camera"], "…with the pause's same camera")
tab.water.setChecked(False)
ok(str(QSettings().value("render_studio/video_water")).lower() == "false", "the choice is remembered")

# -- how long it will take --------------------------------------------------------------------
ok(not win.go_btn.isVisibleTo(win), "a short video asks nothing")
ok(V.duration(9061) == "2 h 31 min" and V.duration(20) == "1 min", f"long times in words ({V.duration(9061)}, {V.duration(20)})")
V.ASK_OVER = -1                                               # any video is long

def start():
    results.clear()
    asked = []
    win = panel.render_video()
    while win.run is None: qa.processEvents()
    run = win.run
    run.finished.connect(lambda how, what: results.append((how, what)))
    run.ask.connect(asked.append)
    t = time.time()
    while not asked and not results and time.time() - t < 60:
        qa.processEvents(); time.sleep(0.01)
    for _ in range(20): qa.processEvents(); time.sleep(0.01)
    return win, run, asked

tab.water.setChecked(True)
before_outlines = panel.settings_dict()
log.unlink()
win, run, asked = start()
total = len(run.requests)
ok(len(asked) == 1 and not results and win.go_btn.isVisibleTo(win), f"it asks and waits ({len(asked)}, {results})")
ok(renders() == V.SAMPLE_FRAMES, f"after {V.SAMPLE_FRAMES} frames, nothing more meanwhile ({renders()})")
ok(f"{total} frames" in asked[0] and f"{run.width} × {run.height}" in asked[0] and "no water movement" in asked[0],
   f"frames, size and what is quicker ({asked[0]!r})")
ok(run.frame_path(0).is_file() and run.frame_path(total // 2).is_file() and run.frame_path(total - 1).is_file(),
   "the samples are frames of the video: first, middle, last")
win.close_btn.click()
wait(win, results)
ok(results and results[0][0] == "cancelled" and not win.go_btn.isVisibleTo(win), f"Cancel stops it ({results})")
log.unlink()
win, run, asked = start()
ok(run.reused == V.SAMPLE_FRAMES and len(asked) == 1, f"asked again, the samples are reused ({run.reused})")
win.go_btn.click()
wait(win, results)
ok(results and results[0][0] == "done" and renders() + V.SAMPLE_FRAMES == total,
   f"«Continue» makes the video, nothing rendered twice ({results}, {renders()} of {total})")

log.unlink()
tab.pattern.setText("closed")
scene.saved_views[2].distance = 55.0
win, run, asked = start()
win.reject()
wait(win, results)
ok(results and results[0][0] == "cancelled" and not win.isVisible(), f"closing the question's window cancels ({results})")

# -- with outlines: only the samples' are drawn before asking ------------------------------------
from render_studio import outlines
drawn = []
def fake_layer(camera, width, height, path, quiet=False):
    drawn.append(Path(path)); Path(path).write_bytes(b"png"); return str(path)
outlines.wanted = lambda style: True
panel.line_layer = fake_layer
win, run, asked = start()
ok(len(asked) == 1 and len(drawn) == V.SAMPLE_FRAMES, f"only the samples' outlines before asking ({len(drawn)})")
ok(win.windowModality() == __import__("PySide6").QtCore.Qt.ApplicationModal, "the drawing is not to be changed yet")
win.go_btn.click()
wait(win, results)
ok(results and results[0][0] == "done" and len(drawn) == len(set(drawn)) == len(set(run.camera_of)) < total, f"then the rest, once per camera ({len(drawn)} for {total} frames)")
ok(win.windowModality() == __import__("PySide6").QtCore.Qt.NonModal, "and the drawing is free")
ok(panel.settings_dict() == before_outlines and app.viewport.camera.distance == view_distance, "panel and view as they were")

print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
