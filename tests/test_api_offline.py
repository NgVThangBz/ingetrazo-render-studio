"""The public API (render_studio/api): its surface equals docs/API.md, it imports with no Qt, settings read/write/digest,
discovery. argv: <ingetrazo-src> <render-studio repo>"""
import os, sys, re, json, copy, subprocess, importlib
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

# 1. The package imports with no Qt (and no IngeTrazo): a fresh process that blocks PySide and the core.
probe = (
    "import sys, importlib.abc\n"
    "class B(importlib.abc.MetaPathFinder):\n"
    "    def find_spec(self, n, p, t=None):\n"
    "        if n.split('.')[0] in ('PySide6', 'shiboken6', 'PyQt5', 'PyQt6', 'core'): raise ImportError('blocked ' + n)\n"
    "sys.meta_path.insert(0, B()); sys.path.insert(0, sys.argv[1])\n"
    "import render_studio.api as a\n"
    "print(a.capabilities()['api'], a.find() is not None, a.load() is a)\n"
    "s = a.settings.clean({'look': 'night'}); assert s['look'] == 'night'\n"
    "assert not [m for m in sys.modules if m.split('.')[0] in ('PySide6', 'core')]\n"
    "print('NOQT')\n")
r = subprocess.run([sys.executable, "-I", "-c", probe, REPO], capture_output=True, text=True, timeout=120)
ok(r.returncode == 0 and "NOQT" in r.stdout, "api imports with no Qt and no core (" + (r.stderr.strip().splitlines() or [""])[-1] + ")")

sys.path[:0] = [SRC, REPO]
import render_studio.api as api
from render_studio import settings_store as SS

# 2. The public surface equals what docs/API.md documents.
public = set()
for n in api.__all__:
    public.add("api." + n)
    obj = getattr(api, n)
    if hasattr(obj, "__all__"):
        public |= {"api.%s.%s" % (n, m) for m in obj.__all__}
text = open(os.path.join(REPO, "docs", "API.md"), encoding="utf-8").read()
documented = {m.group(1) for m in re.finditer(r"^\| `(api\.[A-Za-z_.]+)", text, re.M)} - {"api.host", "api.settings"}
public -= {"api.host", "api.settings"}
ok(public == documented, "surface == documented (missing docs: %s; extra docs: %s)" % (sorted(public - documented), sorted(documented - public)))
ok(all(hasattr(api, n) for n in api.__all__), "everything in __all__ exists")
ok(all(hasattr(getattr(api, n), "__all__") is False or all(hasattr(getattr(api, n), m) for m in getattr(api, n).__all__) for n in api.__all__), "sub-module names exist")

# 3. capabilities / find / load
cap = api.capabilities()
ok(cap["api"] == api.API_VERSION and cap["host_api"] == api.host.HOST_API_VERSION and cap["settings_format"] == SS.VERSION, "capabilities")
import render_studio
ok(cap["version"] == render_studio.__version__, "capabilities().version is the extension's")
ok(api.find() is render_studio and api.load() is api, "find()/load() find this package")
saved = dict(sys.modules)
sys.modules["ingetrazo_plugin_render_studio"] = render_studio                # as IngeTrazo names it
ok(api.find() is render_studio, "find() by the plugin name")
del sys.modules["ingetrazo_plugin_render_studio"]

# 4. Settings: read (scene, document, fallback), clean, digest, write.
class V:
    def __init__(self, extras=None): self.extras = extras or {}
class Sc:
    def __init__(self, pd=None): self.plugin_data = pd or {}
doc = Sc({"render_studio": {"materials": {"a": {}}, "settings": {"look": "golden_hour", "width": 99999, "future_key": 1}}})
S = api.settings
d = S.document(doc)
ok(d and d["look"] == "golden_hour" and d["width"] == 16384 and "future_key" not in d, "document(): clean copy, clamped, unknown key dropped")
ok(S.document(Sc()) is None and S.scene_own(V()) is None, "nothing: None")
v = V({"render_studio": {"look": "night"}})
ok(S.of_scene(v, doc)["look"] == "night" and S.of_scene(V(), doc)["look"] == "golden_hour", "of_scene(): own, else the drawing's")
ok(S.of_scene(V()) is None, "of_scene() without a drawing and without own settings: None")
ok(S.digest({"look": "night", "width": 800}) == S.digest({"width": 800, "look": "night"}), "digest independent of key order")
ok(S.digest({"look": "night"}) != S.digest({"look": "clear"}) and S.digest(None) == "{}", "digest changes with the look; None is {}")
ok(S.digest_of_scene(v, doc) == S.digest({"look": "night"}), "digest_of_scene")
w = V()
kept = S.put_scene(w, {"look": "overcast", "x": 3})
ok(kept["look"] == "overcast" and w.extras["render_studio"] == kept and w.extras["render_studio"] is not kept, "put_scene keeps a clean copy")
ok(S.put_scene(w, {}) is None and "render_studio" not in w.extras, "put_scene(empty) removes the scene's own settings")
raw = {"look": "night"}; before = copy.deepcopy(raw); S.clean(raw)
ok(raw == before, "clean() does not modify its input")

class App:
    def __init__(self): self.data = {"materials": {"a": {"k": 1}}, "lights": [1]}; self.written = []
    def document_data(self, default=None): return copy.deepcopy(self.data)
    def set_document_data(self, v): self.data = json.loads(json.dumps(v))
app = App()
res = S.put_document(app, {"look": "interior"})
ok(res["look"] == "interior" and app.data["settings"]["look"] == "interior", "put_document writes the settings")
ok(app.data["materials"] == {"a": {"k": 1}} and app.data["lights"] == [1], "put_document keeps the rest of the block")
ok(S.put_document(app, {}) is None, "put_document(nothing usable) writes nothing")

# 5. Host: re-exports and degradation with no panel.
H = api.host
import render_studio.host_api as HA
ok(H.HostSpec is HA.HostSpec and H.HOST_API_VERSION == HA.HOST_API_VERSION, "host re-exports host_api")
class NoWin: pass
ok(H.panel_of(NoWin()) is None and H.host_api_version(NoWin()) == 0 and H.open_preview(NoWin(), {"id": "x"}) is None, "no Render Studio: None/0")
class Panel:
    host_api_version = 1
    def __init__(self): self.got = None
    def open_preview(self, host=None): self.got = host; return "SESSION"
class Dock:
    def __init__(self, p): self.p = p
    def widget(self): return self
    def studio_panel(self): return self.p
class Win:
    def __init__(self, d): self.d = d
    def extension_panels(self): return self.d
class A:
    def __init__(self, d): self.window = Win(d)
p = Panel()
ok(H.open_preview(A({H.DOCK: Dock(p)}), {"id": "x"}) == "SESSION" and p.got == {"id": "x"} and H.host_api_version(A({H.DOCK: Dock(p)})) == 1, "open_preview goes through the dock")
class Old(Panel): host_api_version = 0
ok(H.open_preview(A({H.DOCK: Dock(Old())}), {"id": "x"}) is None, "a panel without host mode: None")

print("FAILS:", fails)
sys.exit(1 if fails else 0)
