"""Choosing a material by clicking the preview's picture (render_studio/material_pick.py): the material editor's eyedropper and the right
click's «Edit the material», on the live view and on a finished picture, with and without its Materials layer. The 3D view and Blender are
stand-ins. argv: <ingetrazo-src> <render-studio repo>"""
import json, os, sys, tempfile, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
import numpy as np
from PySide6.QtCore import QEvent, QPoint, QPointF, QSettings, Qt
from PySide6.QtGui import QMouseEvent, QPixmap, QVector3D
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
qa.setOrganizationName("RenderStudioTest"); qa.setApplicationName("pickpreview")
from core.camera import OrbitCamera
from core.materials import Material
from core.scene import Scene
from render_studio import material_pick as MP, panel as P

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

# --- the names
known = {"Roble claro": 1, "Mur": 1, "Pi (nou)": 1, "Pi [nou]": 1}
ok(MP.drawing_name("Roble_claro", known) == "Roble claro" and MP.drawing_name("Mur.001", known) == "Mur", "the render's names are the drawing's")
ok(MP.drawing_name("studio lawn Mur", known) == "Mur" and MP.drawing_name("studio grass Mur.002", known) == "Mur", "a lawn's blades are its material's")
ok(MP.drawing_name("IngeTrazo ground", known, "Mur") == "Mur" and MP.drawing_name("IngeTrazo ground", known) is None, "the ground: the one chosen for it")
ok(MP.drawing_name("Pi__nou", known) is None, "two that the render calls the same: not a guess")

# --- the 3D view: a wall (left half), an unpainted face in a painted group (right), nothing in the top tenth
face = lambda attrs: types.SimpleNamespace(attrs=attrs)
class VP:
    def __init__(self):
        self.camera = OrbitCamera(); self.camera.set_aspect(1600, 900); self.asked = []; self._face_any_memo = "old"; self.down = True
        self.group = types.SimpleNamespace(material={"mat": "Roble claro", "color": [1, 1, 1]})
        self.bare = types.SimpleNamespace(material=None)
    def width(self): return 1600
    def height(self): return 900
    def update(self): pass
    def _pixel_to_ray(self, x, y): return (None, None) if not self.down else (QVector3D(0, 0, 5), QVector3D(0, .5, -.5 if y > 45 else .5))
    def pick_face_inference(self, x, y):
        self.asked.append((round(x), round(y), self.camera, self._face_any_memo))
        if y < 90: return None, None
        if x < 800: return face({"mat": "Mur", "color": [1, 0, 0]}), self.bare
        return (face({}), self.group) if y < 700 else (face({}), self.bare)
import tools.paint as TP
TP.clicked_back_side = lambda *a: False
class App:
    api_version = 2
    def __init__(self):
        self.scene = Scene(); self.viewport = VP(); self.data = {}
        for n in ("Roble claro", "Mur"): self.scene.materials[n] = Material(name=n, color=(1, 0, 0))
    def document_data(self, d=None): return json.loads(json.dumps(self.data)) if self.data else d
    def set_document_data(self, v): self.data = json.loads(json.dumps(v))
    def on_document_changed(self, fn): pass
app = App(); vp = app.viewport; own = vp.camera
shot = OrbitCamera(); shot.set_aspect(1600, 900); shot.yaw = 1.0
at = lambda fx, fy, ratio=1.0: (lambda r: (fx * 1600, 450 + (fy - .5) * 900 * r))
ok(MP.under(vp, shot, at(.2, .5)) == "Mur" and MP.under(vp, shot, at(.8, .5)) == "Roble claro" and MP.under(vp, shot, at(.8, .9)) is None
   and MP.under(vp, shot, at(.5, .01)) == MP.NOTHING, "a painted face, one of a painted group, a bare one, nothing")
ok(vp.camera is own and all(c is not own and c.yaw == 1.0 and memo is None for *_p, c, memo in vp.asked), "seen from the picture's camera; the view's own is back")
ok(MP.under(vp, shot, at(.5, .08), "Mur") == "Mur" and MP.under(vp, shot, at(.5, .01), "Mur") == MP.NOTHING, "looking down with nothing in between: the render's ground")
shot.frame_aspect = 3.2; vp.asked.clear(); MP.under(vp, shot, at(.5, 0.0))
ok(vp.asked[0][1] == 200, f"a camera with a frame: the picture is only what lies inside it {vp.asked[0][:2]}")
shot.frame_aspect = None

# --- the window
panel = P.StudioPanel(app)
panel.ground_name = lambda: None
panel._live = types.SimpleNamespace(active=True, usable=True, follow_camera=True, frozen_camera=None, shown_camera=shot, stop=lambda *a: None)
win = panel.preview(); win.set_mode("preview"); win.resize(1100, 760); win.show()
pm = QPixmap(1600, 900); pm.fill(Qt.gray); win.view.set_pixmap(pm); win.view.fit(); qa.processEvents()
view = win.view
def click(fx, fy):
    r = view._picture_rect(); p = QPointF(r.x() + fx * r.width(), r.y() + fy * r.height())
    view.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress, p, QPointF(view.viewport().mapToGlobal(p.toPoint())), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))
    view.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, p, p, Qt.LeftButton, Qt.NoButton, Qt.NoModifier))
ed = panel.open_materials(); ed.select("Mur")
yaw = own.yaw
ed.pipette_btn.setChecked(True)
ok(view.pick_mode and ed.pipette_btn.isChecked(), "the eyedropper waits for a click on the preview (also with no eyedropper in the program)")
click(.8, .5)
ok(ed.current_name() == "Roble claro" and not ed.pipette_btn.isChecked() and not view.pick_mode and own.yaw == yaw, "a click on the live picture chooses it, once, and nothing moves")
ed.pipette_btn.setChecked(True); click(.5, .02)
ok(ed.current_name() == "Roble claro" and not view.pick_mode, "on the sky: the chosen one stays")
ed.pipette_btn.setChecked(True); panel.focus_pick.setChecked(True)
ok(not ed.pipette_btn.isChecked() and view.pick_mode, "the panel's Focus takes the clicks from it")
ed.pipette_btn.setChecked(True)
ok(not panel.focus_pick.isChecked() and view.pick_mode, "…and it from Focus")
win.set_mode("rendering")
ok(not ed.pipette_btn.isChecked() and not view.pick_mode, "a render starts: nobody waits")
win.set_mode("preview")

labels = lambda m: [a.text() for a in m.actions() if a.text()]
ok("Edit the material" in labels(win.picture_menu((.2, .5))) and "Edit the material" not in labels(win.picture_menu()), "right click on the picture: Edit the material")
ed.search.setText("Roble"); ed.close()
win.picture_menu((.2, .5)).actions()[-1].trigger()
ok(ed.isVisible() and ed.current_name() == "Mur" and not ed.list.currentItem().isHidden(), "it opens the editor with that one, in sight whatever was searched")
ed.close(); win.edit_material_at(.5, .02)
ok(not ed.isVisible() and "nothing of the model" in win.status.text(), "on the sky it says so and opens nothing")

# --- a finished picture
png = os.path.join(tempfile.mkdtemp(), "a.png"); pm.save(png)
win.set_image(png)
ok(win.material_at(.2, .5) is MP.UNKNOWN, "a finished picture with no camera known (a panorama): it cannot be said")
win.picture_camera = shot
ok(win.material_at(.2, .5) == "Mur" and win.material_at(.8, .5) == "Roble claro", "without the Materials layer: looked up from its camera")
win.ids = np.ones((900, 1600), np.int16); win.ids[:, :800] = 2; win.ids[:90] = 0; win.mat_names = ["Mur", "Roble_claro"]
ok(win.material_at(.2, .5) == "Roble claro" and win.material_at(.8, .5) == "Mur" and win.material_at(.8, .01) == MP.NOTHING, "with it: the picture's own word")
win.mat_names = ["Mur", "Render Studio model"]
ok(win.material_at(.2, .5) == "Mur", "a style's own material is not the drawing's: the model says which is under it")
win.mat_names = ["Mur", "Roble_claro"]
ed.pipette_btn.setChecked(True); win.mat_pick.setChecked(True)
ok(not ed.pipette_btn.isChecked() and view.pick_mode, "the retouch's Pick takes the clicks from the eyedropper")
ed.select("Mur"); click(.2, .5)
ok(win.mat_sel == 2 and ed.current_name() == "Mur" and not view.pick_mode, "…and still chooses only what is retouched")
ed.pipette_btn.setChecked(True); click(.2, .5)
ok(ed.current_name() == "Roble claro" and win.mat_sel == 2, "the eyedropper leaves the retouch as it was")
win.close(); ed.close()
print("FAILED" if fails else "OK"); sys.exit(bool(fails))
