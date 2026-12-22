"""What Render Studio and its Library do for each other: the link's own side for real, the Library a stand-in. Offscreen, no Blender.
argv: <ingetrazo-src> <render-studio repo>"""
import json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
from types import SimpleNamespace
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QWidget
qa = QApplication.instance() or QApplication([])
tmp = Path(tempfile.mkdtemp())
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp / "settings"))
qa.setOrganizationName("RenderStudioTest"); qa.setApplicationName("liblink")
from core.camera import OrbitCamera
from core.history import History
from core.materials import Material
from core.scene import Scene
from render_studio import library_link as K, light_ops, lights as L, toolbar
from render_studio.lights_panel import LightsTab

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

class VP:
    def __init__(self, scene): self.scene = scene; self.history = History(scene); self.camera = OrbitCamera(); self.tool = None
    def notify_scene_changed(self): pass
    def update(self): pass
    def set_active_tool(self, t): self.tool = t
    def setFocus(self): pass
class App:
    def __init__(self):
        self.scene = Scene(); self.viewport = VP(self.scene); self.key = "render_studio"; self.window = None
    def document_data(self, default=None):
        d = (self.scene.plugin_data or {}).get(self.key)
        return json.loads(json.dumps(d)) if d is not None else default
    def set_document_data(self, v): raise AssertionError("plain call")
    def on_document_changed(self, fn): pass

app = App(); tab = LightsTab(app)
panel = SimpleNamespace(app=app, lights_tab=tab, document_changed=lambda: None)
link = K.LibraryLink(panel)

ready = link.ready_lights()
ok(len(ready) == len(L.PRESETS) and all(e["name"] and L.clean_light(e["light"]) for e in ready), f"the ready-made lights, all whole ({len(ready)})")
ies = tmp / "a.ies"; ies.write_text("x")
ok(link.place_light({"type": "spot", "name": "Focus", "power": 700.0, "unit": "lm", "spot_angle": 40.0, "ies": str(ies)}) and app.viewport.tool is not None
   and not L.all_lights(app.scene), "a light waits for the click that says where")
tab._picked((1.0, 2.0, 3.0), None, None)
got = [e["world"] for e in L.all_lights(app.scene)]
ok(len(got) == 1 and got[0]["name"] == "Focus" and got[0]["spot_angle"] == 40.0 and got[0]["ies"] == str(ies) and got[0]["pos"] == [1.0, 2.0, 3.0],
   "…and goes there with all it had")
link.place_light({"type": "sun", "name": "Tarda", "power": 3.0, "dir": [1.0, 0.0, 0.0]})
sun = next(e["world"] for e in L.all_lights(app.scene) if e["world"]["type"] == "sun")
ok(sun["dir"] == [1.0, 0.0, 0.0], "a sun goes at once, from where it came")
ok(link.place_light({"type": "lava"}) is False, "what is not a light is refused")
ok([e["name"] for e in link.drawing_lights()] == ["Focus", "Tarda"], "the drawing's lights")

app.scene.materials["Vidre"] = Material("Vidre", color=(0.2, 0.4, 0.6))
app.scene.plugin_data["render_studio"] = dict((app.scene.plugin_data or {}).get("render_studio") or {}, materials={"Vidre": {"type": "glow", "glow": 0.5}})
ok(link.has_settings("Vidre") and not link.has_settings("Cap") and link.material_to_file("Vidre", tmp / "v.igmat") and not link.material_to_file("Cap", tmp / "c.igmat"),
   "a material of the drawing goes to a file")
other = App(); names = K.LibraryLink(SimpleNamespace(app=other, lights_tab=None, document_changed=lambda: None)).material_from_file(str(tmp / "v.igmat"))
ok(names == ["Vidre"] and other.document_data({})["materials"]["Vidre"]["glow"] == 0.5, "…and comes back with its settings in another")

# --- keeping something in the Library
asked = []; toolbar.open_library = lambda owner: asked.append(owner)
ok(K.keep_light(tab, got[0], "Focus") == "" and asked == [tab], "without the Library it offers to install it")
old = type("AssetPanel", (QWidget,), {"__module__": "asset_manager.panel"})()
ok("newer version" in K.keep_material(tab, "Vidre") and len(asked) == 1, "with one too old, it says so")
old.deleteLater(); old = None; kept = []
from PySide6.QtCore import QCoreApplication, QEvent
QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
New = type("AssetPanel", (QWidget,), {"__module__": "ingetrazo_plugin_asset_manager.panel",
           "keep_light": lambda s, n, l: (kept.append((n, l)), "saved")[1]})
new = New(); tab.select(next(e["key"] for e in L.all_lights(app.scene) if e["world"]["name"] == "Focus"))
tab.save_btn.click()
ok(len(kept) == 1 and kept[0][0] == "Focus" and kept[0][1]["spot_angle"] == 40.0 and tab.blender_note.text() == "saved", "the lights window's button keeps the chosen light, and says what the Library answers")
print("FAILED" if fails else "ALL OK"); sys.stdout.flush(); os._exit(1 if fails else 0)
