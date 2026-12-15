"""The X-ray surface, without Blender: the settings (format 1 round trip, the cleaner), the preset, the render job, and that
nothing of the drawing's own materials or saved settings changes. argv: <ingetrazo-src> <render-studio repo>"""
import copy, hashlib, json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from pathlib import Path
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
import reference_cases as R
from render_studio import look_model as M, params as P, preset_files, settings_store as SS, presets

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

# -- the register
ok("xray" in P.BY_KEY["surface.kind"].choices, "the surface has an X-ray choice")
ok(P.BY_KEY["surface.xray_opacity"].default == 0.08 and P.BY_KEY["surface.xray_edge"].default == 0.6, "defaults: 8 % opacity, edges 0.6")
ok(P.BY_KEY["surface.xray_opacity"].simple and P.BY_KEY["surface.xray_edge"].simple, "both are simple controls")
x = dict(P.defaults(), **{"surface.kind": "xray"})
ok(P.applies(P.BY_KEY["surface.xray_opacity"], x) and not P.applies(P.BY_KEY["surface.xray_opacity"], P.defaults()), "they show only for the X-ray surface")

# -- format 1: the round trip, and the cleaner accepts parts.surface == "xray"
v = dict(x, **{"outline.on": True, "outline.width": 0.8, "surface.xray_opacity": 0.1, "surface.xray_edge": 0.4})
v1 = M.to_v1(v)
ok(v1["style"]["parts"]["surface"] == "xray" and v1["style"]["xray_opacity"] == 0.1, "to_v1 says it in the style's parts")
c = SS.clean(v1)
ok(c["style"]["parts"]["surface"] == "xray" and abs(c["style"]["xray_opacity"] - 0.1) < 1e-9 and abs(c["style"]["xray_edge"] - 0.4) < 1e-9,
   "settings_store.clean keeps parts.surface='xray' and its two values")
back = M.from_v1(c)
ok(back["surface.kind"] == "xray" and back["surface.xray_opacity"] == 0.1 and back["outline.on"], "from_v1 gives the model back")
ok(SS.clean({"look": "clear", "style": {"parts": {"surface": "no-such"}}})["style"]["parts"]["surface"] == "real", "an unknown surface is still cleaned to real")
ok(SS.clean({"look": "clear", "style": {"parts": {"surface": "xray"}, "xray_opacity": 9, "xray_edge": -3}})["style"]["xray_opacity"] == 0.5, "the opacity is clamped")
ok(M.to_v1(P.defaults())["style"].get("parts") is None, "real materials: no parts, as before")
ok(SS.clean(M.to_v1(P.defaults()))["style"]["mode"] == "none", "…and the style stays «none»")

# -- the preset that ships
key = {k: (n, s) for k, n, s in preset_files.builtins()}
ok("xray" in key, "a built-in X-ray preset")
s = key["xray"][1]
m = M.from_v1(s)
ok(m["surface.kind"] == "xray" and m["outline.on"] and m["outline.through_glass"], "it is the X-ray surface with outlines on (through glass)")
ok(m["surface.xray_opacity"] == 0.08 and m["surface.xray_edge"] == 0.6, "with the default opacity and edge")
ok(m["shadows.floor"] == P.defaults()["shadows.floor"], "shadows are kept as they are")

# -- the panel and its job; the drawing's own data does not move
panel = R.panel()
scene = panel.app.scene
def snapshot():
    mats = {name: copy.deepcopy(getattr(m, "__dict__", m)) for name, m in (getattr(scene, "materials", None) or {}).items()}
    return json.dumps([mats, getattr(scene, "plugin_data", None)], sort_keys=True, default=str)
before = snapshot()
tmp = Path(tempfile.mkdtemp())
job_r, _s, data_r = R.job_of(panel, SS.clean({"look": "clear"}), tmp / "real")
job_x, _s, data_x = R.job_of(panel, s, tmp / "xray")
st = data_x["studio"]["style"]
ok(st["parts"]["surface"] == "xray" and st["xray_opacity"] == 0.08 and st["xray_edge"] == 0.6 and st["width"] > 0, "the job carries the X-ray, its two values and outlines")
ok("xray_opacity" not in (data_r["studio"].get("style") or {}) and "xray_opacity" not in SS.clean({"look": "clear"})["style"]
   and "xray_opacity" not in SS.clean(M.to_v1(dict(P.defaults(), **{"surface.kind": "mono"})))["style"], "other settings and jobs gain no key: the stored settings are as before")
jr, jx = json.loads(job_r.read_text(encoding="utf-8")), json.loads(job_x.read_text(encoding="utf-8"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
ok(Path(jr["glb"]).is_file() and Path(jx["glb"]).is_file() and sha(jr["glb"]) == sha(jx["glb"]), "the exported glTF is byte for byte the same (the incremental cache stays valid)")
ok(jr.get("studio", {}).get("materials") == jx.get("studio", {}).get("materials"), "the material specs of the job are the same")
ok(snapshot() == before, "the drawing's materials and the document's data are the same after")
# turning it off leaves everything as it was
job_b, _s, data_b = R.job_of(panel, SS.clean({"look": "clear"}), tmp / "real")
ok(data_b == data_r, "off again: the job is the one it was before")
ok(snapshot() == before, "…and the drawing is the same")
# what a cache or the Virtual visit keys on changes with the preset
ok(json.dumps(SS.clean(s), sort_keys=True) != json.dumps(SS.clean({"look": "clear"}), sort_keys=True), "the settings' digest differs, so caches and panoramas redo")
# the panel shows it
panel.apply_settings(SS.clean(s))
g = panel.style_groups
ok(g.surface.currentData() == "xray" and abs(g.xray_opacity.value() - 0.08) < 1e-6 and abs(g.xray_edge.value() - 0.6) < 1e-6, "the controls show it")
ok(g.surface_form.isRowVisible(g.xray_opacity) and g.surface_form.isRowVisible(g.xray_edge) if hasattr(g.surface_form, "isRowVisible") else True, "its two controls are in view")
g.xray_opacity.setValue(0.12)
ok(abs(g.values()["surface.xray_opacity"] - 0.12) < 1e-6, "the opacity control says its value")
print("FAILED" if fails else "ALL OK"); sys.exit(1 if fails else 0)
