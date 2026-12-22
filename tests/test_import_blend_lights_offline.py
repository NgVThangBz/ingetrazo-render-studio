"""«Load…» of the lights window with a .blend, with a stand-in for Blender. argv: <ingetrazo-src> <repo>"""
import json, os, sys, tempfile, time, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen"); os.environ["RENDER_STUDIO_HOME"] = tempfile.mkdtemp()
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from pathlib import Path
from PySide6.QtCore import QCoreApplication, QSettings
from PySide6.QtWidgets import QApplication, QFileDialog
qa = QApplication.instance() or QApplication([])
QCoreApplication.setOrganizationName("rs-test"); QCoreApplication.setApplicationName(f"import-lights-{os.getpid()}")
QSettings.setDefaultFormat(QSettings.IniFormat); QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
from core.history import History
import reference_cases as R
from render_studio import blend_import as BI, light_ops as ops, lights as L
fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
tmp = Path(tempfile.mkdtemp()); FAKE = tmp / "fake.py"
FAKE.write_text('''
import json, sys
a = sys.argv[sys.argv.index("--") + 1:]
assert a.pop(0) == "lights"
def item(name, kind, pos, **kw):
    d = {"id": "theirs", "name": name, "type": kind, "on": True, "pos": pos, "x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1], "energy": 60.0,
         "color": [1, .5, .25], "shadow": True, "missing": []}
    d.update(kw); return d
ALL = {"Bulb": item("Bulb", "point", [10, 0, 2], radius=.1), "Panel": item("Panel", "area", [14, 2, 3], shape="rectangle", size=2, size_y=1, spread=180),
       "Gobo": item("Gobo", "spot", [12, 1, 2.5], spot_angle=40, spot_blend=.2, package={"v": 1, "object": "Gobo", "blend": "QUJD"}, missing=["lost.ies"])}
if "none" in a[0]: ans = {"lights": []}
elif "one" in a[0]: ans = {"lights": ["Bulb"], "taken": [ALL["Bulb"]], "failed": []}
elif len(a) > 2: ans = {"lights": list(ALL), "taken": [ALL[n] for n in json.load(open(a[2]))], "failed": []}
else: ans = {"lights": list(ALL)}
json.dump(ans, open(a[1], "w"))
''')
panel = R.panel(); app, tab = panel.app, panel.lights_tab; scene = app.scene
hist = app.viewport.history = History(scene); tab.sampler.ask = lambda *a, **k: None
blender = types.SimpleNamespace(command=[sys.executable, str(FAKE)]); tab.find_blender = lambda: blender
picks = []
def begin(purpose, what=None): picks.append(purpose); tab._picking = (purpose, what)
tab.begin_pick = begin; tab._end_pick = lambda: setattr(tab, "_picking", None)
def load(kind, choose=()):
    path = tmp / (kind + ".blend"); path.write_bytes(b"x"); offered.clear(); picks.clear()
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (offered.append(a[3]), (str(path), ""))[1])
    BI.BlendImport._ask = lambda self, names: list(choose)
    tab.load_from_file(); t = time.time()
    while tab._import is not None and time.time() - t < 20: qa.processEvents(); time.sleep(.01)
offered = []
own = lambda: {g.name: L.light_object_world(L.group_lights(g)[0], L.frame_at(scene, (g.uid,))) for g in scene.groups if (g.ext or {}).get(L.KEY, {}).get("light_object")}
near = lambda a, b: all(abs(x - y) < 1e-3 for x, y in zip(a, b))
load("one"); ok("*.blend" in offered[0] and "*.iglight" in offered[0], f"the dialog offers .blend too ({offered[0]})")
ok(picks == ["new"] and not own(), "a file with one light: it waits for the click")
tab._picked((1, 2, 0), None, None); b = own().get("Bulb", {})
ok(b and near(b["pos"], (1, 2, 0)) and b["type"] == "point" and b["radius"] == .1 and near(b["color"], (1, .5, .25)) and abs(L.blender_watts(b) - 60) < .01, "…and goes there as an object of the drawing, with its power and colour")
hist.undo(); n = len(scene.groups)
load("many", ["Bulb", "Panel", "Gobo"]); ok(picks == ["several"], "several: one click for all")
tab._picked((0, 0, 1), None, None); o = own()
ok(set(o) == {"Bulb", "Panel", "Gobo"} and near(o["Bulb"]["pos"], (-2, -1, 3)) and near(o["Panel"]["pos"], (2, 1, 4)), f"…they keep their arrangement around it ({ {k: v['pos'] for k, v in o.items()} })")
ok(o["Panel"]["size"] == 2 and o["Panel"]["size_y"] == 1 and near(o["Panel"]["dir"], (0, 0, -1)), "…the panel with its size and aim")
ok(o["Gobo"].get("blender", {}).get("object") == "Gobo" and not o["Bulb"].get("blender"), "…the one with nodes is kept whole, the others are Render Studio's own")
ok({g.layer for g in scene.groups if (g.ext or {}).get(L.KEY, {}).get("light_object")} == {L.light_layer(scene)} != {None}, "…all in the lights' own layer")
ok("3" in tab.blender_note.text() and "lost.ies" in tab.blender_note.text(), f"…and it says so ({tab.blender_note.text()!r})")
names = [l["name"] for l in BI.to_lights([dict(name=x, type="spot", pos=[0, 0, 1], x=[1, 0, 0], y=[0, 1, 0], z=[0, 0, 1], energy=5, color=[1, 1, 1]) for x in ("Spot left", "Spot.001", "Spot", "Gira")])]
ok(names == ["Spot left", "", "", "Gira"], f"they keep their names, but for those Blender gives by itself ({names})")
hist.undo(); ok(len(scene.groups) == n, "one undo step")
load("many"); ok(not picks and tab.load_btn.isEnabled() and tab.blender_note.text() == "", "choosing none loads none")
load("none"); ok("no lights" in tab.blender_note.text(), "a file with no lights says so")
tab.find_blender = lambda: None; load("one"); ok("Blender was not found" in tab.blender_note.text(), "without Blender it says so")
print("FAILED" if fails else "ALL PASSED", len(fails)); sys.exit(1 if fails else 0)
