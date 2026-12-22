"""The lists of backgrounds: the favourites in every drawing, the other pictures only in the drawings that use them.
argv: <ingetrazo-src> <render-studio repo>"""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["RENDER_STUDIO_HOME"] = tempfile.mkdtemp()
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
from types import SimpleNamespace
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())      # settings of its own: nobody's are touched
qa.setOrganizationName("rs_test"); qa.setApplicationName("rs_test")
from core.scene import Scene
from render_studio import backgrounds as B, panel as P

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

folder = Path(tempfile.mkdtemp())
def picture(name):
    path = folder / name
    path.write_bytes(b"x")
    return str(path)

old1, old2, tried, used, scene_pic, photo = [picture(n) for n in ("old1.hdr", "old2.hdr", "tried.hdr", "used.hdr", "scene.hdr", "photo.jpg")]
S = "render_studio/"
QSettings().setValue(S + "hdri_recent", [old1, old2])
QSettings().setValue(S + "backdrop_recent", [photo])
bundled = str(folder / "city.exr"); Path(bundled).write_bytes(b"x")
P.bundled_hdris = lambda: [Path(bundled)]


class App:
    api_version = 2
    def __init__(self):
        self.scene, self.sets = Scene(), 0
        self.viewport = SimpleNamespace(scene=self.scene, camera=None, update=lambda: None)
    def document_data(self, default=None): return self.scene.plugin_data.get("render_studio", default)
    def set_document_data(self, v): self.scene.plugin_data["render_studio"] = v; self.sets += 1
    def on_document_changed(self, fn): pass


def listed(combo): return [combo.itemData(i) for i in range(combo.count())][1:-1]
def save(): panel._save_timer.stop(); panel._save_document_settings()
def open_drawing(scene): save(); app.scene = app.viewport.scene = scene; panel.document_changed()

app = App()
panel = P.StudioPanel(app)
ok(listed(panel.hdri) == [bundled, old1, old2] and listed(panel.backdrop) == [photo], "the pictures remembered from before start as favourites")
QSettings().setValue(S + "hdri_recent", old1)
ok(B.favourites("hdri") == [old1], "a remembered list of one, which Qt gives back as text, is read too")
QSettings().setValue(S + "hdri_recent", [old1, old2])

first = app.scene
panel.set_hdri_path(tried); panel.set_hdri_path(used)
ok({tried, used} <= set(listed(panel.hdri)) and not panel.hdri_star.isChecked() and panel.hdri_star.isEnabled(), "pictures chosen are in this drawing's list, with no star")
ok(QSettings().value(S + "hdri_recent") == [old1, old2], "and the old remembered list is left as it was")
save()

second = Scene()
open_drawing(second)
ok(listed(panel.hdri) == [bundled, old1, old2], f"a new drawing lists only the favourites ({[Path(p).name for p in listed(panel.hdri)]})")
ok(panel.bg_mode.currentData() == "sky" and panel.hdri_settings() is None and not second.plugin_data, "it starts with the sky, not with the other drawing's picture, and nothing is written in it")

open_drawing(first)
ok(panel.hdri.currentData() == used and panel.bg_mode.currentData() == "pano" and used in listed(panel.hdri) and tried not in listed(panel.hdri),
   "back in the first one: its picture is there, the one only tried is not")

panel.hdri_star.click()
ok(panel.hdri_star.isChecked() and used in B.favourites("hdri"), "the star makes it a favourite")
save(); sets = app.sets
open_drawing(Scene())
ok(used in listed(panel.hdri) and panel.hdri.currentData() == used, "a favourite is in a new drawing's list, and stays as the background")
panel.hdri_star.click()
ok(not panel.hdri_star.isChecked() and used in listed(panel.hdri) and used not in B.favourites("hdri"), "without the star it is still there to be put back, until another drawing")
ok(B.favourites("hdri") == [old1, old2], "the others stay")

third = Scene()
third.saved_views.append(SimpleNamespace(extras={"render_studio": {"look": "clear", "hdri": {"path": scene_pic}}}))
third.saved_views.append(SimpleNamespace(extras={"render_studio": {"hdri": None, "backdrop": {"path": str(folder / "gone.jpg")}}}))
third.saved_views.append(SimpleNamespace(extras={}))
third.plugin_data["render_studio"] = {"settings": {"look": "clear"}}
open_drawing(third)
ok(scene_pic in listed(panel.hdri) and used not in listed(panel.hdri), "what a scene of the drawing uses is in its list")
ok(listed(panel.backdrop) == [photo], "a file that is not there is not offered")

panel.hdri.setCurrentIndex(panel.hdri.findData(bundled))
ok(not panel.hdri_star.isEnabled(), "Blender's own are always in the list: no star")
panel.hdri.setCurrentIndex(0)
ok(not panel.hdri_star.isEnabled(), "nor is there one with no picture")

panel.set_backdrop_path(photo)
ok(panel.backdrop_star.isChecked(), "a fixed picture that is a favourite shows its star")
panel.backdrop_star.click()
ok(B.favourites("backdrop") == [] and B.favourites("hdri") == [old1, old2], "each list has its own favourites, and an empty one stays empty")
panel.set_backdrop_path(photo); save()
new = P.StudioPanel(App())
ok(listed(new.backdrop) == [] and new.bg_mode.currentData() != "picture", "the next session starts without it")

Path(old2).unlink()
B.set_favourite("hdri", tried, True)
ok(B.favourites("hdri") == [old1, old2, tried], "a favourite whose file is away is not forgotten")

panel.show(); panel.tabs.setCurrentIndex(1); qa.processEvents()
panel.bg_mode.setCurrentIndex(panel.bg_mode.findData("pano")); qa.processEvents()
ok(panel._form_bg.isRowVisible(panel.hdri_row) and not panel._form_bg.isRowVisible(panel.backdrop_row), "the panorama's list and star show together")
print("FAILED" if fails else "ALL PASS", len(fails) or "")
sys.exit(1 if fails else 0)
