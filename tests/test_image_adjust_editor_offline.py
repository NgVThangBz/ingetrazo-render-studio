"""The picture adjustments of the material editor (hue, saturation, brightness, contrast, rotation, tint, flat
colour): what is kept in the material's settings, only what differs from the picture as it is.
argv: <ingetrazo-src> <render-studio repo>"""
import os, sys, copy, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QColor, QImage, QVector3D
from core.scene import Scene
from core.mesh import Mesh
from core.group import Group
from core.materials import Material
from render_studio import material_editor as ME, materials as M
from render_studio.image_adjust import ImageAdjust

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

pic = os.path.join(tempfile.mkdtemp(), "brick.png")
img = QImage(8, 8, QImage.Format_RGB32); img.fill(QColor(200, 60, 40)); img.save(pic)

# the widget alone
w = ImageAdjust()
ok(w.spec() is None, "nothing changed: nothing kept")
w.sliders["hue"].setValue(40); w.sliders["saturation"].setValue(150); w.sliders["rotation"].setValue(-90)
s = w.spec()
ok(s == {"hue": 40, "saturation": 1.5, "rotation": -90}, f"only what differs is kept, in the spec's units ({s})")
w.set_colour("tint", (0.9, 0.5, 0.2)); w.tint_strength.setValue(70)
ok(w.spec()["tint"] == [0.9, 0.5, 0.2] and w.spec()["tint_strength"] == 0.7, "a tint with its strength")
w.tint_strength.setValue(0)
ok("tint" not in w.spec(), "a tint of 0 % is nothing")
w.set_colour("flat", (0.1, 0.2, 0.3))
ok(w.spec()["flat"] == [0.1, 0.2, 0.3] and w.flat_check.isChecked(), "a flat colour replaces the picture")
w.reset()
ok(w.spec() is None and not w.flat_check.isChecked(), "reset goes back to the picture as it is")
w.load({"hue": -30, "brightness": 0.25, "tint": [1, 0, 0], "tint_strength": 0.4, "flat": [0.5, 0.5, 0.5]}, True)
ok(w.sliders["hue"].value() == -30 and w.sliders["brightness"].value() == 25 and w.tint == [1, 0, 0]
   and w.tint_strength.value() == 40 and w.flat_check.isChecked(), "a spec is shown in the controls")
changes = []
w.changed.connect(lambda: changes.append(1))
w.load(None, True)
ok(not changes, "loading does not announce a change")
w.sliders["contrast"].setValue(10)
ok(len(changes) == 1, "moving a slider does")

# in the editor
scene = Scene()
scene.materials["Brick"] = Material("Brick", texture={"path": pic, "sw": 1.0, "sh": 1.0})
scene.materials["Plain"] = Material("Plain", color=(0.5, 0.5, 0.5))
m = Mesh()
f = m.add_face([QVector3D(0, 0, 0), QVector3D(1, 0, 0), QVector3D(1, 1, 0), QVector3D(0, 1, 0)])
f.attrs.update({"mat": "Brick", "texture": {"path": pic, "sw": 1.0, "sh": 1.0}})
g = Mesh()
f2 = g.add_face([QVector3D(0, 0, 0), QVector3D(1, 0, 0), QVector3D(1, 1, 0), QVector3D(0, 1, 0)]); f2.attrs["mat"] = "Plain"
scene.groups += [Group(m, name="wall"), Group(g, name="slab")]
class App:
    def __init__(self): self.scene = scene; self.viewport = None; self.data = {}
    def document_data(self, d=None): return copy.deepcopy(self.data) if self.data else d
    def set_document_data(self, v): self.data = copy.deepcopy(v)
app = App(); ed = ME.MaterialEditor(app, "en")
spec = lambda n: (app.data.get("materials") or {}).get(n) or {}

ok("image" in M.shown_controls("generic") and "image" in M.shown_controls("glass") and "image" not in M.shown_controls("grass"),
   "the adjustments are offered on every type but grass")
ed.select("Brick")
ed.image_adj.sliders["hue"].setValue(60); ed.image_adj.set_colour("tint", (0.8, 0.8, 0.5)); ed._flush()
ok(spec("Brick").get("image", {}).get("hue") == 60 and spec("Brick")["image"]["tint"] == [0.8, 0.8, 0.5],
   f"the adjustments are kept in the material's settings ({spec('Brick').get('image')})")
ed.select("Plain"); ed.select("Brick")
ok(ed.image_adj.sliders["hue"].value() == 60 and ed.image_adj.header.isChecked(),
   "they come back when the material is selected, with the section open")
ed.select("Plain")
ok(ed.image_adj.spec() is None, "another material shows its own (none)")

# the hue's groove is a colour scale of what the material's main colour becomes
from render_studio import colour_scale as CS
hs = ed.image_adj.sliders["hue"]
ok(all(isinstance(x, CS.ReferenceSlider) for x in (hs, ed.image_adj.sliders["saturation"], ed.image_adj.tint_strength)),
   "the hue, the saturation and the tint are colour scales")
from render_studio import colour_scale as CS
ok(hs.reference == CS.DEFAULT_REFERENCE and hs.colour_at(120).saturation() > 100, f"a grey material: its scale has colours all the same ({hs.reference})")
dull = CS.readable((0.28, 0.26, 0.25))
ok(max(dull) >= 0.8 and max(dull) - min(dull) > 0.5 and dull[0] > dull[1] > dull[2], "a dull one (asphalt): clear, with its own hue")
ed.select("Brick"); ed.image_adj.reset()
br = hs.colour_at(0)
ok(abs(br.red() - 200) <= 2 and abs(br.green() - 60) <= 2 and abs(br.blue() - 40) <= 2,
   f"with a picture, its main colour, as it is at 0° ({br.name()})")
far = hs.colour_at(120)
ok(far.green() > far.red() and far.green() > far.blue(), f"…and turned 120° it is green ({far.name()})")
ed.image_adj.set_colour("flat", (0.1, 0.2, 0.9))
ok(hs.colour_at(0).blue() > 200, "a flat colour instead of the picture is what turns then")
ed.image_adj.flat_check.setChecked(False)
ok(hs.colour_at(0).red() > 190, "unticked, the picture's colour again")
hs.resize(220, 24); px = hs.grab().toImage()
ys = px.height() // 2
left, right = QColor(px.pixel(int(px.width() * 0.04), ys)), QColor(px.pixel(int(px.width() * 0.96), ys))
ok(left.hue() >= 0 and right.hue() >= 0 and abs(left.hue() - right.hue()) < 40 and left.saturation() > 80,
   f"the groove is drawn in colour, the same at both ends (±180°) ({left.name()} {right.name()})")
def thickness(sl):
    sl.resize(220, 24); im = sl.grab().toImage(); x = int(im.width() * 0.85); back = im.pixel(x, 0)
    rows = [y for y in range(im.height()) if im.pixel(x, y) != back]
    return rows[-1] - rows[0] + 1 if rows else 0
plain = ed.image_adj.sliders["brightness"]
ok(abs(thickness(hs) - thickness(plain)) <= 1, f"the coloured groove is as thick as a plain one ({thickness(hs)} / {thickness(plain)} px)")
mid = QColor(px.pixel(int(px.width() * 0.3), ys))
ok(abs(mid.hue() - left.hue()) > 40, f"…and other colours on the way ({mid.name()})")
sat = ed.image_adj.sliders["saturation"]
ok(sat.colour_at(0).saturation() < 5 and sat.colour_at(200).saturation() > sat.colour_at(100).saturation(),
   "the saturation's scale goes from grey to more vivid than the picture")
ed.image_adj.sliders["hue"].setValue(120)
ok(sat.colour_at(100).green() > sat.colour_at(100).red(), "…and shows the hue as it is set (green)")
ed.image_adj.sliders["hue"].setValue(0)
ed.image_adj.set_colour("tint", (0.1, 0.4, 1.0))
ts = ed.image_adj.tint_strength
ok(ts.colour_at(0).red() > 190 and ts.colour_at(100).blue() > ts.colour_at(100).red(), "the tint's scale goes from the picture to the tinted colour")
ed.image_adj.reset(); ed._flush()
ed.select("Plain")
ed.select("Brick"); ed.image_adj.sliders["hue"].setValue(0); ed.image_adj.reset(); ed._flush()
ok("image" not in spec("Brick"), "resetting the picture removes them from the settings")
ed.select("Brick"); ed.image_adj.sliders["brightness"].setValue(-30); ed._flush()
ed.kind.setCurrentIndex(ed.kind.findData("grass")); ed._flush()
ok("image" not in spec("Brick"), "a grass material keeps none (the blades take the picture's colour as it is)")

print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
