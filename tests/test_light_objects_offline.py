"""Lights as objects of the drawing (render_studio/light_object.py) and profiles of one's own, without Blender: IngeTrazo's
own commands move, turn, scale, copy and delete them, the panel's edits move the component, the figure stays out of the
render, drawings with the old lights are untouched, and what comes back from Blender. argv: <ingetrazo-src> <repo>"""
import json, math, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["RENDER_STUDIO_HOME"] = tempfile.mkdtemp()
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from pathlib import Path
from PySide6.QtCore import QCoreApplication, QSettings
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
QCoreApplication.setOrganizationName("rs-test")
QCoreApplication.setApplicationName(f"light-objects-{os.getpid()}")
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
from PySide6.QtGui import QMatrix4x4, QVector3D
from core.camera import OrbitCamera
from core.group import Group, copy_group
from core.history import History, InsertGroupCommand, MoveGroupCommand, RotateGroupCommand, ScaleGroupCommand, DeleteGroupCommand
from core.mesh import Mesh
import reference_cases as R
from render_studio import light_object as LO, light_ops as ops, lights as L, panel as P

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
def close(a, b, tol=2e-3):
    return all(abs(x - y) <= tol for x, y in zip(a, b))

panel = R.panel()
app, tab = panel.app, panel.lights_tab
scene = app.scene
hist = app.viewport.history = History(scene)
tab.sampler.ask = lambda *a, **k: None
light = lambda key: ops.entry(scene, key)["world"]
n_groups = len(scene.groups)

# ---- an object, and IngeTrazo's own tools on it
k = ops.add_object(app, L.new_light("area", pos=(1, 2, 2.5), shape="rectangle", size=1.2, size_y=0.3, name="Panel"))
g = L.find_group(scene, k[1])
ok(len(scene.groups) == n_groups + 1 and g.is_component() and scene.selection == {g} and g.name == "Panel",
   "a light is a component of the drawing, selected and with its name")
ok(close(light(k)["pos"], (1, 2, 2.5)) and close(light(k)["dir"], (0, 0, -1)) and light(k)["size"] == 1.2 and light(k)["spin"] == 0,
   "it is where it was put")
hist.execute(MoveGroupCommand(g, QVector3D(1, 0, -0.5)))
ok(close(light(k)["pos"], (2, 2, 2.0)), "Move moves the light")
hist.execute(RotateGroupCommand(g, QVector3D(2, 2, 2), QVector3D(0, 0, 1), 90.0) )
x, y, _z = L.light_basis(light(k)["dir"], light(k)["spin"])
ok(abs(abs(x[1]) - 1) < 1e-3 and close(light(k)["dir"], (0, 0, -1)), f"Rotate about the vertical turns the panel ({light(k)['spin']}°)")
hist.execute(RotateGroupCommand(g, QVector3D(2, 2, 2), QVector3D(1, 0, 0), 90.0))
ok(abs(light(k)["dir"][2]) < 1e-3 and abs(abs(light(k)["dir"][1]) - 1) < 1e-3, "Rotate tilts where it shines")
hist.undo(); hist.undo(); hist.undo()
ok(close(light(k)["pos"], (1, 2, 2.5)) and light(k)["spin"] == 0, "undo, step by step")
g.xform.scale(2.0, 1.0, 1.0); scene.version += 1
ok(abs(light(k)["size"] - 2.4) < 1e-4 and abs(light(k)["size_y"] - 0.3) < 1e-4, "scaling the component makes the panel longer")
ops.update(app, k, dict(light(k), size=3.0))
ok(abs(light(k)["size"] - 3.0) < 1e-4 and abs(L.group_lights(g)[0]["size"] - 1.5) < 1e-4, "its size edited after a scale is the real one")
hist.undo(); g.xform = QMatrix4x4(*[c for row in L.light_object_frame(L.new_light("area", pos=(1, 2, 2.5))) for c in row]); scene.version += 1

# ---- copies: components that share the light
twin = copy_group(g, QVector3D(0, 3, 0)); hist.execute(InsertGroupCommand(twin))
kt = ("object", (twin.uid,), k[2])
ops.update(app, k, dict(light(k), power=999, size=0.9), all_copies=True)
ok(light(kt)["power"] == 999 and light(kt)["size"] == 0.9 and close(light(kt)["pos"], (1, 5, 2.5)) and twin.mesh is g.mesh,
   "a change for every copy: each stays where it is, and they still share their figure")
ops.update(app, k, dict(light(k), pos=[0, 0, 1], dir=[1, 0, 0]), all_copies=True)
ok(close(light(k)["pos"], (0, 0, 1)) and close(light(k)["dir"], (1, 0, 0)) and close(light(kt)["pos"], (1, 5, 2.5)),
   "the panel's place and aim move the component, only that one")
ops.update(app, k, dict(light(k), power=5), all_copies=False)
ok(light(kt)["power"] == 999, "one copy alone")
ops.delete(app, k, all_copies=True)
ok(ops.entry(scene, k) is None and ops.entry(scene, kt) is not None and g not in scene.groups, "Delete takes that one out, not its copies")
hist.undo()
ok(g in scene.groups and light(k)["power"] == 5, "and undo brings it back")
twin.hidden = True; scene.version += 1
ok(ops.entry(scene, kt) is None, "hidden: it gives no light")
twin.hidden = False; scene.version += 1

# ---- inside another object
box = Group(Mesh(), name="Room"); box.xform = QMatrix4x4(); box.xform.translate(10, 0, 0); box.xform.rotate(90, 0, 0, 1)
inner = LO.make(L.new_light("spot", pos=(1, 0, 2))); box.adopt([inner]); scene.groups.append(box); scene.version += 1
ki = ("object", (box.uid, inner.uid), L.group_lights(inner)[0]["id"])
ok(close(light(ki)["pos"], (10, 1, 2)), "a light grouped with other things goes with them")
ops.update(app, ki, dict(light(ki), pos=[12, 3, 2.2], dir=[0, 1, 0]))
ok(close(light(ki)["pos"], (12, 3, 2.2)) and close(light(ki)["dir"], (0, 1, 0)), "the panel moves it there too, in the world")
ops.delete(app, ki); ok(not box.children, "and deletes it"); hist.undo(); ok(box.children == [inner], "undone")
scene.groups.remove(box); scene.version += 1

# ---- a layer of their own
from core.layers import rename_layer
from render_studio.i18n import tr as _tr
own_layer = L.light_layer(scene)
ok(own_layer == _tr("Render Studio lights") and g.layer == own_layer and scene.layer(own_layer).visible, "the lights go to a layer of their own")
n_on = len(L.job_block(scene))
ops.show_figures(app, False)
ok(not scene.entity_visible(g) and g not in scene.selection and len(L.job_block(scene)) == n_on, "hidden: their figures go, the lights still shine")
inner.layer = None; box2 = Group(Mesh(), name="R2"); box2.adopt([inner]); scene.groups.append(box2); scene.version += 1
ops.show_figures(app, True); ops.show_figures(app, False)
ok(inner.layer == own_layer and not scene.layer(own_layer).visible, "one without a layer, inside an object, goes to it too")
k3 = ops.add_object(app, L.new_light("point", pos=(0, 0, 1)))
ok(scene.layer(own_layer).visible, "a new light is never drawn into hiding")
hist.undo(); ok(not scene.layer(own_layer).visible and ops.entry(scene, k3) is None, "undone, as it was")
rename_layer(scene, own_layer, "Lamps"); scene.version += 1
ok(L.light_layer(scene) == "Lamps" and len(L.job_block(scene)) == n_on + 1, "renamed, it is still theirs")
ops.show_figures(app, True)
from core.history import AssignLayerCommand, SetLayersVisibleCommand
hist.execute(AssignLayerCommand([g], "Ground floor")); hist.execute(SetLayersVisibleCommand(["Ground floor"], False))
ok(ops.entry(scene, k) is None, "on another layer, it goes off with that one"); hist.undo(); hist.undo()
box2.layer = "Lamps"; scene.layer("Lamps").visible = False; scene.version += 1
ok(any(e["group"] is inner for e in L.all_lights(scene)) is False, "an object on it that is no light hides with all it holds")
scene.layer("Lamps").visible = True; scene.groups.remove(box2); rename_layer(scene, "Lamps", own_layer); scene.version += 1

# ---- old drawings
old = [L.new_light("spot", pos=(0, 0, 3), name="Old", spin=20, ies="/nowhere.ies"), L.new_light("area", pos=(1, 1, 3))]
before = json.dumps([dict(l, profile=None) for l in old])
scene.plugin_data[L.KEY] = {**(scene.plugin_data.get(L.KEY) or {}), "lights": [{k_: v for k_, v in l.items() if k_ != "profile"} for l in old]}
scene.version += 1
free = [e for e in L.all_lights(scene) if e["source"] == "free"]
ok(json.dumps([e["world"] for e in free]) == before, "the lights of a saved drawing are read as they were, not converted")
job_old = [dict(l) for l in L.job_block(scene) if l["id"] == old[0]["id"]][0]
keys = ops.make_objects(app, [e["key"] for e in free])
own = {l["name"]: l for l in L.job_block(scene)}
ok(len(keys) == 2 and not L.free_lights(scene.plugin_data) and close(own["Old"]["pos"], job_old["pos"])
   and all(close(a, b) for a, b in zip(own["Old"]["basis"], job_old["basis"])) and own["Old"]["energy"] == job_old["energy"],
   "made objects on request, they light the same")
hist.undo(); ok(len(L.free_lights(scene.plugin_data)) == 2 and ops.entry(scene, keys[0]) is None, "in one undo step")
ops.make_objects(app, [e["key"] for e in free])

# ---- a light on an object, freed and put back
lamp = next(q for q in scene.groups if not LO.is_one(q)) if any(not LO.is_one(q) for q in scene.groups) else None
if lamp is None:
    m = Mesh(); m.add_face([QVector3D(*p) for p in ((0, 0, 0), (1, 0, 0), (1, 1, 0))]); lamp = Group(m, name="Lamp")
    lamp.xform = QMatrix4x4(); scene.groups.append(lamp); scene.version += 1
at = light(k)["pos"]
ka = ops.attach(app, k, lamp)
ok(ka[1] == (lamp.uid,) and close(light(ka)["pos"], at) and g not in scene.groups and scene.selection == {lamp},
   "put on an object: it stays there and its own figure goes")
kd = ops.detach(app, ka)
ok(ops.entry(scene, kd)["source"] == "own" and close(light(kd)["pos"], at) and not L.group_lights(lamp), "freed: an object again")

# ---- the figure: in the drawing, not in the render
own_groups = [q for q in scene.groups if LO.is_one(q)]
ok(set(map(id, L.symbols_out_of_render(scene))) == set(map(id, own_groups)) and own_groups, "every figure is left out of the render's model")
for kind in L.TYPES:
    faces = LO.make(L.new_light(kind)).mesh.faces
    ok(len(faces) >= 1 and all(f.normal().length() > 0.5 and not f.attrs.get("mat") for f in faces), f"the figure of a {kind}: whole faces, no material")
from core import render_blender as rb
def model_size():
    cam = OrbitCamera(); d = Path(tempfile.mkdtemp())
    job, _s = P.write_studio_job(scene, cam, d, "clear", {}, engine="eevee", quality=0, width=64, height=64)
    data = json.loads(job.read_text(encoding="utf-8"))
    return Path(data["model"]).stat().st_size if "model" in data else sum(f.stat().st_size for f in d.glob("*.glb")), data["ground"]
with_lights, ground = model_size()
lines = [len(x) for x in panel.line_geometry()]
kept = list(scene.groups); scene.groups[:] = [q for q in kept if not LO.is_one(q)]; scene.version += 1
without, ground0 = model_size()
from render_studio import outlines
lines0 = [len(x) for x in outlines.scene_geometry(scene)]
scene.groups[:] = kept; scene.version += 1
ok(with_lights == without > 0 and ground == ground0, f"the render's model and ground are those without them ({with_lights} bytes)")
ok(lines == lines0, f"the outlines are drawn without them ({lines})")

# ---- saved and opened
from formats import igz
path = Path(tempfile.mkdtemp()) / "l.igz"
want = sorted((e["world"]["name"], e["world"]["pos"], e["world"]["dir"]) for e in L.all_lights(scene))
from core.scene import Scene
igz.save_scene(scene, path); other = Scene(); igz.load_into(other, path)
got = sorted((e["world"]["name"], e["world"]["pos"], e["world"]["dir"]) for e in L.all_lights(other))
ok(len(got) == len(want) and all(a[0] == b[0] and close(a[1], b[1]) and close(a[2], b[2]) for a, b in zip(got, want))
   and all(LO.is_one(q) and not getattr(q, "casts_shadows", False) for q in other.groups if q.ext), "saved in the .igz and opened: the same lights")

# ---- from Blender
mine = L.own_lights(scene)
sent = [dict(e["world"], id=i) for i, e in mine.items()]
n = len(sent)
back = [dict(sent[0], power=77.0, pos=[4, 4, 4])] + sent[2:] + [L.new_light("point", pos=(9, 9, 1))]
ops.apply_own(app, mine, back)
now = {l["id"]: l for l in ([dict(e["world"], id=i) for i, e in L.own_lights(scene).items()])}
ok(len(now) == n and now[sent[0]["id"]]["power"] == 77 and close(now[sent[0]["id"]]["pos"], (4, 4, 4)) and sent[1]["id"] not in now
   and any(close(l["pos"], (9, 9, 1)) for l in now.values()), "back from Blender: one changed, one deleted, one new")
hist.undo(); ok(len(L.own_lights(scene)) == n and sent[1]["id"] in L.own_lights(scene), "in one undo step")

# ---- the window
panel.lights_window.show(); qa.processEvents()
app.on_document_changed(tab.document_changed) if hasattr(app, "on_document_changed") else None
a, b = [q for q in scene.groups if LO.is_one(q)][:2]
scene.select([b]); tab.document_changed()
ok(ops.entry(scene, tab.selected_key())["group"] is b, "selected in the drawing: chosen in the list")
ka = next(e["key"] for e in L.all_lights(scene) if e["group"] is a)
tab.tree.setCurrentItem(tab._item(ka)); qa.processEvents()
ok(tab.selected_key() == ka and scene.selection == {a}, "chosen in the list: selected in the drawing")
tab.set_expert(True); tab.kind.setCurrentIndex(tab.kind.findData("spot")); tab._flush(); tab.refresh()
seen = lambda key: tab.blocks[key].isVisibleTo(tab)
ok(seen("ies") and not seen("p_beam") and tab.polar.isHidden() and "Cycles" in tab.cycles_note.text(), "the shape's card says it is only for Cycles")
tab.shaping.setCurrentIndex(tab.shaping.findData("own")); tab._shaping_chosen(1); qa.processEvents()
p = light(tab.selected_key())["profile"]
ok(p and seen("p_beam") and seen("p_oval") and not seen("p_up") and not tab.polar.isHidden(), f"a profile of one's own, from the spot's cone ({p})")
asked = []; tab.sampler.ask = lambda payload, size=None: asked.append(json.dumps(payload))
tab._request_sample(); tab.profile["beam"].setValue(24.0); tab.profile["oval"].setValue(50); tab._flush()
tab._request_sample(); tab.shaping.button("none").click(); tab._request_sample(); tab.shaping.button("own").click(); tab._request_sample()
sent = [json.loads(x)[0] for x in (asked[0], asked[-1])]
ok(len(set(asked)) >= 3 and all(x.get("ies_text") and x.get("energy_ies") for x in sent) and any("ies_text" not in json.loads(x)[0] for x in asked),
   "the sample is asked again with each shape of the light")
tab.profile["beam"].setValue(24.0); tab.profile["oval"].setValue(50); tab._flush()
p = light(tab.selected_key())["profile"]
ok(p["beam"] == 24 and p["oval"] == 0.5, "its angles")
tab.set_expert(False)

# ---- the profile
for want_p in ({"beam": 24, "field": 45}, {"beam": 60, "field": 120, "peak": 0, "up": 0.3}, {"beam": 40, "field": 60, "peak": 45}, {"beam": 50, "field": 80, "oval": 0.4}):
    c = L.clean_profile(want_p); f = Path(tempfile.mkdtemp()) / "p.ies"; f.write_text(L.ies_text(L.profile_grid(c)), encoding="latin-1")
    grid = L.read_ies(str(f)); r = L.profile_of(grid)
    ok(abs(grid["flux"] - L.profile_grid(c)["flux"]) < 1e-3 * grid["flux"] and abs(r["beam"] - c["beam"]) <= 6 and abs(r["field"] - c["field"]) <= 6
       and abs(r["peak"] - c["peak"]) <= 3 and abs(r["oval"] - c["oval"]) < 0.12 and abs(r["up"] - c["up"]) < 0.06, f"written as .ies and read back: {want_p} → {r}")
lt = L.new_light("spot", profile={"beam": 20, "up": 0.5}); ok(lt["profile"]["up"] == 0 and lt["profile"]["field"] >= 21, "a spot sends nothing backwards; the field is wider than the beam")
from render_studio import light_file
saved = light_file.read(light_file.write(Path(tempfile.mkdtemp()) / "lamp", lt, "Lamp"))
ok(saved["profile"] == lt["profile"], "a light saved to disk (.iglight) keeps the shape of its own")
print("FAILED" if fails else "ALL PASSED", len(fails)); sys.exit(1 if fails else 0)
