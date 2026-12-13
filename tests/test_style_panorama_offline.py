"""«Same background as the style»: the 360° panorama of the drawing's style (IngeTrazo: Styles > Background > Panorama) and this
render's own 360° background follow each other, in both directions, while the box is ticked. Offscreen, no Blender.
argv: <ingetrazo-src> <render-studio repo>"""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
SRC, REPO = sys.argv[1:3]
sys.path[:0] = [SRC, REPO]
from PySide6.QtWidgets import QApplication
qa = QApplication([])
from PySide6.QtCore import QCoreApplication, QSettings
QSettings.setDefaultFormat(QSettings.IniFormat); QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
QCoreApplication.setOrganizationName("f"); QCoreApplication.setApplicationName("f")
from core.scene import Scene
from core.camera import OrbitCamera
from render_studio import panel as P, style_panorama
class VP:
    def __init__(self): self.camera = OrbitCamera()
    def update(self): pass
    def width(self): return 1600
    def height(self): return 900
sc = Scene()
class App:
    api_version = 2
    def __init__(self): self.scene = sc; self.viewport = VP(); self.data = {}
    def document_data(self, d=None): return d
    def set_document_data(self, v): pass
    def on_document_changed(self, fn): pass
panel = P.StudioPanel(App()); panel.show()
fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
d = tempfile.mkdtemp()
pic, pic2 = os.path.join(d, "a.hdr"), os.path.join(d, "b.hdr")
for f in (pic, pic2): open(f, "wb").write(b"#?RADIANCE\n")
st = sc.display_style
ok(not panel.sync_style_pano.isChecked(), "off by default: nothing is shared")
st.panorama, st.panorama_rotation, st.panorama_exposure = pic, -90.0, 1.5
ok(style_panorama.of(sc)["rotation"] == 0.0, "the style's turn -90 is Render Studio's 0 (the picture's middle at +Y there, +X here)")
ok(all(abs((style_panorama.to_style(style_panorama.to_render(d)) - d + 180) % 360 - 180) < 1e-9 for d in range(-180, 181, 15)), "turns go there and back")
panel._style_pano_tick()
ok(panel.bg_mode.currentData() == "sky", "unticked: the style's panorama changes nothing here")
panel.sync_style_pano.setChecked(True)
ok(panel.bg_mode.currentData() == "pano" and panel.hdri.currentData() == pic, "ticking takes the style's panorama")
ok(abs(P._value(panel.hdri_rotation) - 0.0) < 1.0 and abs(P._value(panel.hdri_strength) - 1.5) < 0.05, "...with its turn and brightness")
ok((panel.hdri_settings() or {}).get("path") == pic, "...and the render gets it")
st.panorama = pic2; panel._style_pano_tick()
ok(panel.hdri.currentData() == pic2, "style to render: a new panorama in the style is followed")
panel.hdri_strength.setValue(int(round((-1.0 + 3.0) / 6.0 * panel.hdri_strength.maximum())))
ok(abs(st.panorama_rotation - (-90.0)) < 1.5, "render to style: the turn goes back the same way")
ok(abs(st.panorama_exposure + 1.0) < 0.05 and st.panorama == pic2, "render to style: a change here is written to the style")
panel.hdri.setCurrentIndex(panel.hdri.findData(pic))
ok(st.panorama == pic, "render to style: another picture here is the style's too")
panel.bg_mode.setCurrentIndex(panel.bg_mode.findData("flat"))
ok(st.panorama == "", "render to style: leaving the panorama here removes the style's")
st.panorama = pic; panel._style_pano_tick()
ok(panel.bg_mode.currentData() == "pano", "style to render: a panorama appearing in the style shows here")
st.panorama = ""; panel._style_pano_tick()
ok(panel.bg_mode.currentData() == "sky", "style to render: taking it out of the style leaves the sky here")
panel.sync_style_pano.setChecked(False)
st.panorama = pic; panel._style_pano_tick()
ok(panel.bg_mode.currentData() == "sky", "unticked again: no longer followed")
print("FAILED" if fails else "ALL OK"); sys.exit(1 if fails else 0)
