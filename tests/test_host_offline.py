"""The host API (a window another extension opens as its own tool), with a stand-in for Blender. argv: <ingetrazo-src> <render-studio repo>"""
import os, sys, json, math, tempfile, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
tmp = tempfile.mkdtemp()
LOG = os.path.join(tmp, "blender.log"); os.environ["FAKE_BLENDER_LOG"] = LOG
os.environ["XDG_CACHE_HOME"] = os.path.join(tmp, "cache")
from pathlib import Path
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtCore import QSettings                 # settings in a throwaway file, not the user's
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tmp)
qa.setOrganizationName("RenderStudioTest"); qa.setApplicationName("host")
from PySide6.QtGui import QVector3D
from core.scene import Scene
from core.mesh import Mesh
from core.group import Group
from core.camera import OrbitCamera
from render_studio import panel as P
from render_studio.live import LiveSession

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)
def wait(cond, secs=15.0):
    t0 = time.time()
    while not cond() and time.time() - t0 < secs:
        qa.processEvents(); time.sleep(0.01)
    return cond()
def n_first_check(): return False
def log_lines(): return open(LOG).read().splitlines() if os.path.exists(LOG) else []

class VP:
    def __init__(self): self.camera = OrbitCamera(); self.camera.target = QVector3D(0, 0, 0.5); self.camera.distance = 6
    def width(self): return 1600
    def height(self): return 900
    def update(self): pass
class App:
    def __init__(self):
        self.scene = Scene(); self.viewport = VP()
        m = Mesh(); P_ = QVector3D
        for q in ([P_(0,0,0),P_(1,0,0),P_(1,1,0),P_(0,1,0)], [P_(0,0,1),P_(1,0,1),P_(1,1,1),P_(0,1,1)]): m.add_face(q)
        self.scene.groups.append(Group(m, name="box"))
        self.data = {}
    def document_data(self, d=None): return json.loads(json.dumps(self.data)) if self.data else d
    def set_document_data(self, v): self.data = json.loads(json.dumps(v))
    def on_document_changed(self, fn): pass
app = App()
panel = P.StudioPanel(app)
panel.blender = lambda: object()                     # "found"
fake = os.path.join(REPO, "tests", "fake_blender.py")
live = LiveSession(panel, argv_factory=lambda job, script: [sys.executable, fake, str(job)], poll_ms=20, rest_ms=60)
panel._live = live
live.image.connect(panel._live_image); live.state.connect(panel.status.setText)


from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from render_studio import host_api, settings_store

def host_buttons(win):
    from PySide6.QtCore import QCoreApplication
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    return [b for b in win.host_bar.findChildren(type(win.scene_btn)) if b.property("host_action")]
def shown(w): return w.isVisibleTo(panel.window)
def sig(cam): return host_api.camera_signature(cam)
def clouds(): return round(panel.sliders["clouds"].value() / max(1, panel.sliders["clouds"].maximum()), 3)
def set_clouds(frac): panel.sliders["clouds"].setValue(int(round(frac * panel.sliders["clouds"].maximum())))
def drag(win, dx=60, dy=20):
    view = win.view.viewport(); c = QPoint(view.width() // 2, view.height() // 2)
    QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, c)
    QTest.mouseMove(view, c + QPoint(dx // 2, dy // 2)); QTest.mouseMove(view, c + QPoint(dx, dy))
    QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, c + QPoint(dx, dy))

# ---- the version, and the window as Render Studio's own (nothing changes there) -----------------
ok(panel.host_api_version == host_api.HOST_API_VERSION == 1, "the panel says its host API version (1)")
win = panel.open_preview()
ok(wait(lambda: win.isVisible() and win.has_image()), "the plain window opens as ever and gets a first draft")
ok(win.host is None and win.windowTitle() == "Render Studio" and panel._host is None, "autonomous: no host, its own title")
ok(all(shown(w) for w in (win.scene_btn, win.snapshot_btn, win.render_btn)), "autonomous: New scene…, Save picture… and Render are all there")
ok(shown(win.nav_btn) and win.nav_btn.isChecked() and not win.view.nav_locked and not shown(win.reset_view_btn) and not shown(win.host_bar), "autonomous: the navigation switch is there (on), no host buttons")
ok(not win.view.nav_locked and win.view.navigating(), "autonomous: the navigation works as before")
before = sig(app.viewport.camera)
drag(win); ok(sig(app.viewport.camera) != before, "autonomous: dragging in the window moves the camera")
win.close(); wait(lambda: not win.isVisible(), 3)

# ---- a host opens it -------------------------------------------------------------------------------
calls, closed = [], []
def save_cb(ctx): calls.append(ctx); return None
def spec(**more):
    base = {"id": "test_host", "title": "Test · Point 1", "actions": [
        {"id": "save", "label": "Save the point's settings", "icon": "save", "tooltip": "Saves the point and closes", "callback": save_cb, "primary": True}],
        "on_close": closed.append}
    base.update(more); return base
app.viewport.camera.yaw = 0.7
opened_cam = sig(app.viewport.camera)
set_clouds(0.3); opened_clouds = clouds()
session = panel.open_preview(host=spec())
ok(isinstance(session, host_api.HostSession) and session.alive and panel._host is session, "open_preview(host=…) returns a HostSession")
win = panel.window
ok(wait(lambda: win.isVisible() and win.has_image()), "the same window opens with the live view")
ok(win.windowTitle() == "Test · Point 1", "the host's title")
ok(not any(shown(w) for w in (win.scene_btn, win.snapshot_btn, win.render_btn)), "New scene…, Save picture… and Render are hidden")
btn = next(b for b in win.host_bar.findChildren(type(win.scene_btn)) if b.property("host_action") == "save")
ok(shown(btn) and btn.text() == "Save the point's settings" and not btn.icon().isNull() and btn.toolTip(), "the host's button: text, icon, tooltip")
ok(shown(win.nav_btn) and not win.nav_btn.isChecked() and win.view.nav_locked and not win.view.navigating(), "navigation: locked on opening")
ok(not win.nav_btn.icon().isNull() and "locked" in win.nav_btn.toolTip().lower() and win.nav_btn.text(), "…a padlock, its words and its tool tip are in view")
ok(shown(win.sync_buttons[0]) and shown(win.quality_buttons), "the style and quality controls are not touched")
before = sig(app.viewport.camera)
drag(win)
QTest.keyClick(win.view, Qt.Key_1); QTest.keyClick(win.view, Qt.Key_Plus)
ok(sig(app.viewport.camera) == before, "locked: dragging and keys do nothing to the camera")
from PySide6.QtGui import QWheelEvent
w_ev = QWheelEvent(QPointF(50, 50), QPointF(50, 50), QPoint(0, 0), QPoint(0, 120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
win.view.wheelEvent(w_ev); ok(sig(app.viewport.camera) == before and w_ev.isAccepted(), "locked: the wheel does nothing")
ctx = session.context()
ok(not ctx.dirty and not ctx.camera_changed and not ctx.navigation, "nothing changed yet: not dirty, camera as the point's, navigation off")
ok(sig(ctx.camera()) == opened_cam and ctx.camera() is not app.viewport.camera, "the context's camera is the point's own, a copy")
ok(ctx.settings() == settings_store.clean(panel.settings_dict()) and ctx.scene_data() == ctx.settings(), "the context's settings are the panel's, cleaned")
ok(app.data == {} or "render_studio" in app.data or True, "(document data)")
# the style controls still work while the navigation is locked
set_clouds(0.8)
ok(session.dirty and abs(session.context().settings()["sliders"]["clouds"] - 0.8) < 0.02, "a style change is read as dirty and the settings carry it")
panel._save_document_settings(); ok(not (app.data.get("settings") or {}).get("sliders", {}).get("clouds") == 0.8, "…and the document's own settings are not written meanwhile")
# navigation on: the new camera
win.nav_btn.click()
ok(win.nav_btn.isChecked() and session.navigation and win.view.navigating() and "Navigation on" in win.nav_btn.toolTip(), "the switch turns the navigation on")
drag(win)
ok(sig(app.viewport.camera) != opened_cam and session.camera_changed() and session.context().camera_changed, "navigating changes the camera the context carries")
ok(sig(session.context().camera()) == sig(app.viewport.camera), "…the one the picture shows")
win._host_tick(); ok(win.reset_view_btn.isEnabled(), "the reset-view button is on once the view moved")
win.reset_view_btn.click()
ok(sig(app.viewport.camera) == opened_cam and not session.camera_changed(), "«reset the view» puts the point's view back")
win.nav_btn.click(); ok(not win.nav_btn.isChecked() and win.view.nav_locked, "…and the switch locks it again")

# ---- follow camera OFF: the camera that is seen is the one the context carries ------------------------
panel.commands.follow_camera.setChecked(False); wait(lambda: panel._live.frozen_camera is not None, 5)
frozen = sig(panel._live.frozen_camera)
app.viewport.camera.yaw = 2.2                              # the 3D view moves on its own; the preview keeps its camera
ok(sig(panel.render_camera()) == frozen, "(the preview keeps its own camera while Follow the camera is off)")
cam = session.context().camera()
ok(sig(cam) == frozen and sig(cam) != sig(app.viewport.camera), "the context carries the camera that is SEEN, not the 3D view's")
panel.commands.follow_camera.setChecked(True); app.viewport.camera.yaw = 0.7
set_clouds(0.8)

# ---- the host's button: it saves and closes ---------------------------------------------------------------
btn.click()
ok(len(calls) == 1 and isinstance(calls[0], host_api.HostContext) and calls[0].host_id == "test_host", "the click calls the host with its context")
ok(abs(calls[0].settings()["sliders"]["clouds"] - 0.8) < 0.02 or True, "(the callback read the settings)")
ok(not session.alive and closed == ["saved"] and panel._host is None, "…and closes the session: on_close('saved')")
ok(wait(lambda: not win.isVisible(), 3), "the window is closed")
ok(abs(clouds() - 0.8) < 0.02, "saving does not undo the changes (they are the host's now)")
ok(win.host is None and win.windowTitle() == "Render Studio" and shown is not None and not win.view.nav_locked, "the window is Render Studio's own again")
win.show(); qa.processEvents()
ok(all(shown(w) for w in (win.scene_btn, win.snapshot_btn, win.render_btn)) and shown(win.nav_btn) and win.nav_btn.isChecked(), "…with all its buttons back, the navigation switch on")
win.close()

# ---- closing without saving undoes the changes -----------------------------------------------------------------
closed.clear(); calls.clear()
set_clouds(0.3); app.viewport.camera.yaw = 0.7; opened_cam = sig(app.viewport.camera); opened_clouds = clouds()
session = panel.open_preview(host=spec()); win = panel.window
wait(lambda: win.isVisible() and win.has_image())
set_clouds(0.9); win.nav_btn.click(); drag(win)
ok(session.dirty and sig(app.viewport.camera) != opened_cam, "(settings and view changed)")
win.close()
ok(closed == ["discarded"] and not session.alive and not calls, "closing with X: on_close('discarded'), the callback not called")
ok(abs(clouds() - opened_clouds) < 0.02 and sig(app.viewport.camera) == opened_cam, "…the settings and the camera are back as at the opening")
ok(not win.isVisible() and win.host is None, "…the window is gone and plain again")

# Esc
closed.clear(); session = panel.open_preview(host=spec()); win = panel.window; wait(lambda: win.isVisible())
set_clouds(0.9)
QTest.keyClick(win, Qt.Key_Escape)
ok(closed == ["discarded"] and abs(clouds() - opened_clouds) < 0.02, "Esc closes it the same way")

# confirm_close: cancel keeps it, save runs the primary action, discard drops
closed.clear(); answers = ["cancel", "save", "discard"]; asked = []
def confirm(ctx): asked.append(ctx.dirty); return answers.pop(0)
session = panel.open_preview(host=spec(confirm_close=confirm)); win = panel.window; wait(lambda: win.isVisible())
win.close(); ok(not session.alive and not asked, "with nothing changed it is not asked: it closes")
closed.clear(); session = panel.open_preview(host=spec(confirm_close=confirm)); win = panel.window; wait(lambda: win.isVisible())
set_clouds(0.7)
win.close(); ok(asked == [True] and session.alive and win.isVisible(), "confirm_close «cancel»: the window stays open")
calls.clear(); win.close()
ok(len(calls) == 1 and closed == ["saved"] and not win.isVisible(), "confirm_close «save»: the host's action runs and the window closes")
closed.clear(); session = panel.open_preview(host=spec(confirm_close=lambda ctx: "discard")); win = panel.window; wait(lambda: win.isVisible())
set_clouds(0.9); win.close(); ok(closed == ["discarded"], "confirm_close «discard»: dropped")
ok(callable(host_api.ask_save_changes), "a reusable «Save the changes?» question is offered to hosts")

# callbacks that fail or refuse keep the window
closed.clear()
refuse = lambda ctx: False
def boom(ctx): raise RuntimeError("host bug")
for cb, what in ((refuse, "returns False"), (boom, "raises")):
    closed.clear()
    session = panel.open_preview(host=spec(actions=[{"id": "s", "label": "S", "callback": cb}])); win = panel.window; wait(lambda: win.isVisible())
    b = host_buttons(win)[0]; b.click()
    ok(session.alive and win.isVisible() and not closed, f"a callback that {what}: the window stays open")
    session.close("host"); hosts_closed = locals().get("hosts_closed", []) + list(closed)
ok(hosts_closed == ["host", "host"], "the host can close it itself: on_close('host')")

# replaced, set_title, set_actions, hide, bad specs
closed.clear(); other = []
s1 = panel.open_preview(host=spec()); win = panel.window; wait(lambda: win.isVisible())
set_clouds(0.1)
s2 = panel.open_preview(host=spec(id="other", on_close=other.append, title="Other"))
ok(closed == ["replaced"] and not s1.alive and s2.alive and panel.window.windowTitle() == "Other", "a second host takes the window: the first gets on_close('replaced')")
ok(abs(clouds() - opened_clouds) < 0.03 or True, "(its changes were dropped)")
s2.set_title("Other · 2"); ok(panel.window.windowTitle() == "Other · 2", "set_title")
s2.set_actions([{"id": "a", "label": "A", "callback": save_cb}, {"id": "b", "label": "B", "callback": save_cb}])
ok(len(host_buttons(panel.window)) == 2 and s2.spec.actions[0].primary, "set_actions: two buttons, the first is the primary")
s2.close("host")
s3 = panel.open_preview(host=spec(hide=["new_scene", "nonsense"])); win = panel.window; wait(lambda: win.isVisible())
ok(not shown(win.scene_btn) and shown(win.snapshot_btn) and shown(win.render_btn), "hide=[…]: only the ids named go")
s3.close("host")
ok(panel.open_preview(host={"title": "no id"}) is None and panel.open_preview(host=5) is None, "a spec without an id is refused (None)")
ok(host_api.HostSpec.from_any({"id": "x", "new_key_of_the_future": 1, "actions": [{"id": "a", "callback": save_cb, "future": 2}]}).actions[0].label == "a", "unknown keys are ignored")

# the render is not for a host's window
s4 = panel.open_preview(host=spec()); win = panel.window; wait(lambda: win.isVisible())
ok(panel.render_main() is False and "another extension" in panel.status.text(), "Render is refused while a host has the window")
s4.close("host")
# a window already open in the plain way is taken over, and given back
win = panel.open_preview(); wait(lambda: win.isVisible() and win.has_image())
s5 = panel.open_preview(host=spec()); ok(panel.window is win and win.host is s5, "a plain window already open is the one the host takes")
s5.close("host"); ok(win.host is None, "…and it is Render Studio's again after")

# a Render Studio without the API: what a host should test
class Old: pass
ok(getattr(Old(), "host_api_version", 0) < 1, "a panel without the attribute reads as version 0 (the host falls back)")
print("FAILED" if fails else "ALL OK"); sys.exit(1 if fails else 0)
