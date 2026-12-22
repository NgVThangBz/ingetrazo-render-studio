"""A slider sends its change once it is let go, not while it moves: real presses, drags, keys and wheel in the materials and
the lights windows. And the maps' thumbnails are read once. Offscreen, no Blender. argv: <ingetrazo-src> <render-studio repo>"""
import copy, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
from PySide6.QtCore import QCoreApplication, QLocale, QPoint, QSettings, Qt
from PySide6.QtWidgets import QApplication, QStyle, QStyleOptionSlider
QLocale.setDefault(QLocale.c())            # «2.5» is typed below, whatever the system's decimal sign
qa = QApplication.instance() or QApplication([])
QCoreApplication.setOrganizationName("rs-test")
QCoreApplication.setApplicationName(f"settle-{os.getpid()}")
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
from PySide6.QtGui import QColor, QImage, QVector3D as V
from PySide6.QtTest import QTest
from core.group import Group
from core.history import History
from core.materials import Material
from core.mesh import Mesh
from core.scene import Scene
from render_studio import light_ops as ops, lights as L, lights_panel as LP, material_editor as ME, opacity as OP

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

tmp = Path(tempfile.mkdtemp())
for n in ("Color", "NormalGL", "Roughness", "Displacement"):
    im = QImage(64, 64, QImage.Format_RGB32); im.fill(QColor("#888888")); im.save(str(tmp / f"Tiles01_1K-JPG_{n}.jpg"))
scene = Scene()
scene.materials["A"] = Material("A", color=(0.7, 0.7, 0.7))
scene.materials["B"] = Material("B", texture={"path": str(tmp / "Tiles01_1K-JPG_Color.jpg"), "sw": 1.0, "sh": 1.0})
for i, n in enumerate("AB"):
    m = Mesh(); f = m.add_face([V(i, 0, 0), V(i + 1, 0, 0), V(i + 1, 1, 0), V(i, 1, 0)]); f.attrs["mat"] = n
    if n == "B": f.attrs["texture"] = dict(scene.materials["B"].texture)
    scene.groups.append(Group(m, name=n))

windows, writes = [], []
class VP:
    def __init__(self): self.history = History(scene); self.scene = scene
    def update(self): pass
    def setFocus(self): pass
    def notify_scene_changed(self):                # as IngeTrazo: every change is told to the whole program
        writes.append(1)
        for w in windows: w()
class App:
    key = "render_studio"
    def __init__(self): self.scene = scene; self.viewport = VP()
    def document_data(self, d=None): return copy.deepcopy(scene.plugin_data.get(self.key)) or d
    def set_document_data(self, v): scene.plugin_data[self.key] = copy.deepcopy(v); self.viewport.notify_scene_changed()
app = App()
ed = ME.MaterialEditor(app, "en")
windows.append(lambda: ed.isVisible() and ed.refresh())
ed.show(); ed.activateWindow(); ed.set_expert(True)
for card, _k in ed.cards.values(): card.set_open(True)
QTest.qWait(50)
spec = lambda n: ((app.document_data({}) or {}).get("materials") or {}).get(n) or {}

def middle(s):
    o = QStyleOptionSlider(); s.initStyleOption(o)
    return s.style().subControlRect(QStyle.CC_Slider, o, QStyle.SC_SliderHandle, s).center()

def drag(s, scroll):
    """Press the handle, move it, stay still longer than the pause, move again, let go. (writes while held, writes after)"""
    scroll.ensureWidgetVisible(s); qa.processEvents()
    del writes[:]
    p, way = middle(s), 1 if s.value() < (s.minimum() + s.maximum()) / 2 else -1
    QTest.mousePress(s, Qt.LeftButton, Qt.NoModifier, p)
    QTest.mouseMove(s, p + QPoint(way * 20, 0)); QTest.qWait(420)
    QTest.mouseMove(s, p + QPoint(way * 60, 0)); qa.processEvents()
    held, moved = len(writes), s.value()
    QTest.mouseRelease(s, Qt.LeftButton, Qt.NoModifier, p + QPoint(way * 60, 0)); QTest.qWait(30)
    return held, len(writes), moved, s.value()

# -- materials: every slider that shows, for each type
sliders = dict(ed.sliders, **{"image." + k: s for k, s in ed.image_adj.sliders.items()})
for name, kinds in (("A", ("generic", "glass", "water", "grass", "glow", "foliage")), ("B", ("generic",))):
    for kind in kinds:
        ed.select(name); ed.kind.setCurrentIndex(ed.kind.findData(kind)); ed._flush()
        bad = []
        todo = [k for k, s in sliders.items() if s.isVisible()]
        if kind != "generic" or name == "B":
            todo = todo[:3] if name == "A" else [k for k in todo if k.startswith("image.") or k in ("set_relief", "transparency")]
        for k in todo:
            held, after, moved, final = drag(sliders[k], ed.scroll)
            if held or after != 1 or moved != final:
                bad.append((k, held, after, moved, final))
        ok(todo and not bad, f"{name} {kind}: {len(todo)} sliders, one write each, when let go {bad or ''}")
ok(sliders["metallic"].isVisible(), "Metal is there for a generic material")

ed.select("A"); ed.kind.setCurrentIndex(0); ed._flush()
s = ed.sliders["roughness"]
s.setValue(20); ed._flush(); del writes[:]
QTest.mousePress(s, Qt.LeftButton, Qt.NoModifier, middle(s)); QTest.mouseMove(s, middle(s) + QPoint(30, 0))
number = ed.values["roughness"].text()
app.viewport.notify_scene_changed(); ed.pending_done()
ok(number != "0.20" and ed.values["roughness"].text() == number and spec("A")["roughness"] == 0.2,
   "while it moves: the number follows; another change of the document, or a reader of the settings, does not put it back")
QTest.mouseRelease(s, Qt.LeftButton, Qt.NoModifier, middle(s)); QTest.qWait(30)
ok(f"{spec('A')['roughness']:.2f}" == number, "...and let go it is written")

# -- the keyboard: held down it is one change; the wheel, after a pause
s.setFocus(); s.setValue(20); ed._flush(); del writes[:]
QTest.keyPress(s, Qt.Key_Right); QTest.qWait(420); QTest.keyPress(s, Qt.Key_Right)
held = len(writes); QTest.keyRelease(s, Qt.Key_Right); QTest.qWait(30)
ok(held == 0 and len(writes) == 1 and spec("A")["roughness"] == 0.22, "an arrow key: written when it is let go")
s.setValue(40); qa.processEvents(); now = len(writes); QTest.qWait(420)
ok(now == 1 and len(writes) == 2 and spec("A")["roughness"] == 0.4, "with nothing held (the wheel): after a short pause")

# -- a change still waiting goes to its own material, not to the one chosen meanwhile
opaque_b = OP.material_opacity(scene, "B")
ed.sliders["transparency"].setValue(50); ed.sliders["roughness"].setValue(77); ed.select("B")
ok(OP.material_opacity(scene, "A") < 0.6 and opaque_b == OP.material_opacity(scene, "B")
   and spec("A")["roughness"] == 0.77 and spec("B").get("roughness") != 0.77, "choosing another material at once: the change is the first one's")

# -- number boxes
w = ed.tile_w; ed.scroll.ensureWidgetVisible(w); w.setFocus(); w.selectAll(); del writes[:]
QTest.keyClicks(w, "2.5"); QTest.qWait(420)
typed = len(writes); QTest.keyClick(w, Qt.Key_Return); QTest.qWait(30)
ok(typed == 0 and scene.materials["B"].texture["sw"] == 2.5 and ed.isVisible(), f"a number typed: taken with Enter, not digit by digit ({typed})")
w.selectAll(); QTest.keyClicks(w, "3.5"); ed.select("A")
ok(scene.materials["B"].texture["sw"] == 3.5, "...or on leaving it")

# -- the maps are read once
reads, real = [], ME.QImage
class Counted(real):
    def __init__(self, *a):
        if a and isinstance(a[0], str): reads.append(a[0])
        super().__init__(*a)
ME.QImage = Counted; ME._map_thumbnail.cache_clear(); ed.select("B")
first = len(reads)
for v in range(10): ed.sliders["roughness"].setValue(v)
ME.QImage = real
ok(first >= 2 and len(reads) == first, f"moving a slider does not read the texture set's maps again ({first}, {len(reads)})")
ed.close(); windows.clear()

# -- lights
tab = LP.LightsTab(app); win = LP.LightEditor(tab)
key = ops.add_free(app, L.clean_light({"type": "point", "pos": [0, 0, 2]}))
windows.append(tab.document_changed)
win.show(); win.activateWindow(); tab.set_expert(True); tab.refresh(select=key); QTest.qWait(50)
light = lambda: next(e["world"] for e in L.all_lights(scene) if e["key"] == tab._key)
held, after, moved, final = drag(tab.kelvin, tab.scroll)
ok(held == 0 and after == 1 and moved == final == tab.kelvin_spin.value() == light()["kelvin"], f"lights: the temperature, once let go {held, after, moved, final}")
b = tab.power; b.setFocus(); was = b.value(); del writes[:]
QTest.keyPress(b, Qt.Key_Up); QTest.qWait(420); QTest.keyPress(b, Qt.Key_Up); held = len(writes)
QTest.keyRelease(b, Qt.Key_Up); QTest.qWait(30)
ok(held == 0 and len(writes) == 1 and light()["power"] == was + 100, f"lights: a number box's arrow held down is one change ({held, len(writes)})")
b.selectAll(); del writes[:]; QTest.keyClicks(b, "640"); QTest.keyClick(b, Qt.Key_Return); QTest.qWait(30)
ok(len(writes) == 1 and light()["power"] == 640 and win.isVisible(), "lights: a number typed, with Enter")

print("FAILED" if fails else "ALL PASSED", len(fails) or "")
sys.exit(1 if fails else 0)
