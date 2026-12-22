"""The lights of a .blend, as «Load…» would take them. Needs Blender's module (pip install bpy).
python test_import_blend_lights_bpy.py <repo>"""
import json, os, subprocess, sys, tempfile
REPO = os.path.abspath(sys.argv[1]); D = tempfile.mkdtemp(); fails = []
SCRIPT = os.path.join(REPO, "render_studio", "blender", "import_blend.py")
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
def run(code, *args):
    r = subprocess.run([sys.executable, "-c", code, "--", *args], capture_output=True, text=True, timeout=120)
    if r.returncode or "Traceback" in r.stdout: print(r.stdout[-2500:], r.stderr[-1500:])
    return r
def take(*args):
    out = os.path.join(D, "out.json")
    run(f"import runpy; runpy.run_path({SCRIPT!r}, run_name='__main__')", "lights", args[0], out, *args[1:])
    return json.load(open(out))
run('''
import bpy, sys, math
D = sys.argv[-1]; bpy.ops.wm.read_factory_settings(use_empty=True); c = bpy.context.scene.collection.objects
def light(name, kind, **kw):
    d = bpy.data.lights.new(name, kind); o = bpy.data.objects.new(name, d); c.link(o)
    for k, v in kw.items(): setattr(d, k, v)
    return o
e = bpy.data.objects.new("rig", None); c.link(e); e.location = (10, 0, 0)
p = light("Bulb", "POINT", energy=60, color=(1, .5, .25), shadow_soft_size=.1); p.parent = e; p.location = (0, 2, 3)
a = light("Panel", "AREA", energy=200, size=1.0); a.scale = (2, 1, 1); a.rotation_euler = (math.pi / 2, 0, 0)
s = light("Spot", "SPOT", energy=100, spot_size=math.radians(40)); s["rs_source"] = "tab"; s.hide_render = True
f = s.data.driver_add("energy"); f.driver.type = "SCRIPTED"; f.driver.expression = "__import__('os').system('touch %s/RAN')" % D
open(D + "/lamp.ies", "w").write("""IESNA:LM-63-1995
TILT=NONE
1 1000 1 3 1 1 2 0 0 0
1 1 10
0 45 90
0
100 50 0
""")
g = light("Gobo", "SPOT", energy=100); g.data.use_nodes = True; nt = g.data.node_tree
t = nt.nodes.new("ShaderNodeTexIES"); t.mode = "EXTERNAL"; t.filepath = D + "/lamp.ies"
nt.links.new(t.outputs[0], next(n for n in nt.nodes if n.type == "EMISSION").inputs["Strength"])
me = bpy.data.meshes.new("box"); c.link(bpy.data.objects.new("Box", me))
bpy.ops.wm.save_as_mainfile(filepath=D + "/l.blend")
''', D)
F = os.path.join(D, "l.blend")
a = take(F)
ok(sorted(a.get("lights", [])) == ["Bulb", "Gobo", "Panel", "Spot"] and "taken" not in a, f"only the lights are listed ({a})")
os.path.exists(F) and json.dump(a["lights"], open(os.path.join(D, "n.json"), "w"))
a = take(F, os.path.join(D, "n.json")); by = {i["name"]: i for i in a["taken"]}
ok(len(by) == 4 and not a["failed"], f"all taken ({a['failed']})")
ok([round(v, 3) for v in by["Bulb"]["pos"]] == [10, 2, 3] and "package" not in by["Bulb"] and by["Bulb"]["energy"] == 60, "a plain one: numbers only, where it is in the file with its parent")
p = by["Panel"]; ok((p["shape"], round(p["size"], 3), round(p["size_y"], 3)) == ("rectangle", 2, 1) and "package" not in p, f"a stretched panel has its real size ({p['shape']}, {p['size']}, {p['size_y']})")
ok(round(p["z"][1], 3) == -1, "…and its aim")
ok("Spot" in by and by["Spot"]["on"] and round(by["Spot"]["spot_angle"]) == 40 and not os.path.exists(os.path.join(D, "RAN")), "one that a script drives is taken, and the script does not run")
ok(by["Gobo"].get("package") and not by["Gobo"]["missing"], "one with nodes comes whole")
os.remove(os.path.join(D, "lamp.ies")); json.dump(by["Gobo"]["package"], open(os.path.join(D, "g.json"), "w"))
r = run('''
import bpy, json, sys, base64
D = sys.argv[-1]; k = json.load(open(D + "/g.json")); open(D + "/g.blend", "wb").write(base64.b64decode(k["blend"]))
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(D + "/g.blend") as (a, b): b.objects = [k["object"]]
n = next(n for n in b.objects[0].data.node_tree.nodes if n.type == "TEX_IES"); print("IES", n.mode, "LM-63" in n.ies.as_string())
''', D)
ok("IES INTERNAL True" in r.stdout, "…its photometric profile inside")
sys.path.insert(0, REPO)
try:
    from render_studio import blender_edit as BE
    got = BE.lights_from_blender([], a["taken"]); ok(len(got) == 4 and sum(bool(l.get("blender")) for l in got) >= 1, f"Render Studio reads them as its own lights ({[(l['name'], l['type']) for l in got]})")
except ImportError as exc: print("SKIP", exc)
print("FAILED" if fails else "ALL PASSED", len(fails)); sys.exit(1 if fails else 0)
