"""«Load…» with a .blend: what Blender takes out of the file. Needs Blender's module (pip install bpy); each step is
a Python of its own.  python test_import_blend_bpy.py <repo> <IngeTrazo's render_scene.py>"""
import json, os, subprocess, sys, tempfile
REPO = os.path.abspath(sys.argv[1]); D = tempfile.mkdtemp(); fails = []
SCRIPT = os.path.join(REPO, "render_studio", "blender", "import_blend.py")
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
def run(code, *args, env=None):
    r = subprocess.run([sys.executable, "-c", code, "--", *args], capture_output=True, text=True, timeout=300,
                       env={**os.environ, **(env or {})})
    if r.returncode or "Traceback" in r.stdout: print(r.stdout[-1500:], r.stderr[-1500:])
    return r
def take(blend, names=None, **env):
    out = os.path.join(D, "out.json"); args = [blend, out]
    if os.path.exists(out): os.remove(out)
    if names is not None:
        json.dump(names, open(os.path.join(D, "names.json"), "w")); args.append(os.path.join(D, "names.json"))
    run(f"import runpy; runpy.run_path({SCRIPT!r}, run_name='__main__')", *args, env=env)
    return json.load(open(out))

MAKE = '''
import bpy, numpy as np, os, sys
D = sys.argv[-1]; os.makedirs(D + "/tex", exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def pic(name, n, rgb, fl=False, noise=0.0):
    i = bpy.data.images.new(name, n, n, float_buffer=fl)
    px = np.ones((n * n, 4), np.float32); px[:, :3] = rgb
    if noise: px[:, :3] += np.random.default_rng(1).uniform(-noise, noise, (n * n, 3))
    i.pixels.foreach_set(px.clip(0, 1).ravel()); i.file_format = "OPEN_EXR" if fl else "PNG"
    p = f"{D}/tex/{name}"; i.save(filepath=p); bpy.data.images.remove(i)
    return bpy.data.images.load(p)
def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_fake_user = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]
def tex(nt, img, to, data=False):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = img
    if data: img.colorspace_settings.name = "Non-Color"
    nt.links.new(n.outputs["Color"], to); return n
w, nt, b = mat("Wood")
g = bpy.data.node_groups.new("Mixer", "ShaderNodeTree")
g.interface.new_socket("In", in_out="INPUT", socket_type="NodeSocketColor"); g.interface.new_socket("Out", in_out="OUTPUT", socket_type="NodeSocketColor")
gi, go, hs = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"), g.nodes.new("ShaderNodeHueSaturation")
g.links.new(gi.outputs[0], hs.inputs["Color"]); g.links.new(hs.outputs[0], go.inputs[0])
gn = nt.nodes.new("ShaderNodeGroup"); gn.node_tree = g; nt.links.new(gn.outputs[0], b.inputs["Base Color"])
tex(nt, pic("wood_col.png", 3000, (.6, .3, .1), noise=.05), gn.inputs[0])
tex(nt, pic("wood_rough.exr", 2100, (.4, .4, .4), True, .05), b.inputs["Roughness"], True)
nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "Their UV"; nt.links.new(nm.outputs[0], b.inputs["Normal"])
tex(nt, pic("wood_nor.png", 64, (.5, .5, 1)), nm.inputs["Color"], True)
f = b.inputs["Metallic"].driver_add("default_value"); f.driver.type = "SCRIPTED"
f.driver.expression = "__import__('os').system('touch %s/RAN')" % D
t = bpy.data.texts.new("evil.py"); t.write("open(%r, 'w').write('x')" % (D + "/RAN")); t.use_module = True; t.use_fake_user = True
gl, nt, b = mat("Glass"); b.inputs["Transmission Weight"].default_value = 1; b.inputs["Roughness"].default_value = 0
p, nt, b = mat("Procedural"); b.inputs["Base Color"].default_value = (.2, .5, .1, 1)
no = nt.nodes.new("ShaderNodeTexNoise"); nt.links.new(no.outputs[0], b.inputs["Roughness"])
tc = nt.nodes.new("ShaderNodeTexCoord"); me = bpy.data.meshes.new("huge"); me.from_pydata([(0, 0, 0)], [], [])
o = bpy.data.objects.new("Suzanne", me); o.location = (1, 2, 3); tc.object = o; nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
bu, nt, b = mat("Bumpy"); nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(nm.outputs[0], b.inputs["Normal"]); tex(nt, pic("n2.png", 8, (.5, .5, 1)), nm.inputs["Color"], True)
lo, nt, b = mat("Lost"); i = pic("gone.png", 8, (1, 0, 0)); tex(nt, i, b.inputs["Base Color"])
pen = bpy.data.materials.new("Pen"); bpy.data.materials.create_gpencil_data(pen); pen.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=D + "/all.blend"); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
os.remove(D + "/tex/gone.png")
for m in list(bpy.data.materials):
    if m is not gl: bpy.data.materials.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=D + "/one.blend")
'''
run(MAKE, D)
ALL = os.path.join(D, "all.blend")
a = take(ALL)
ok(sorted(a["materials"]) == ["Bumpy", "Glass", "Lost", "Procedural", "Wood"] and "taken" not in a, f"the file's materials are listed, not its pens ({a})")
a = take(ALL, ["Wood", "Procedural", "Bumpy", "Lost"])
by = {i["name"]: i for i in a["taken"]}
ok(set(by) == {"Wood", "Procedural", "Bumpy", "Lost"} and not a["failed"], f"the ones chosen are taken ({list(by)}, {a.get('failed')})")
w = by["Wood"]; size = len(w["package"]["blend"]) * 3 / 4 / 2**20
ok(w["reduced"] and size < 8, f"big pictures are reduced ({size:.1f} MB)")
ok(w["picture"] and w["picture"].endswith(".jpg") and w["ratio"] == 1, f"its picture, found through a group, is there for IngeTrazo ({w['picture']})")
ok(w["drivers"] == 1 and w["uvs"] and not w["missing"], "a script in a driver is taken off")
ok(not os.path.exists(os.path.join(D, "RAN")), "nothing the file carries has run")
ok([round(c, 1) for c in by["Procedural"]["color"]] == [.5, .7, .3] and not by["Procedural"]["uvs"] and not by["Procedural"]["picture"], f"a procedural one has its colour, as sRGB ({by['Procedural']['color']})")
ok(by["Bumpy"]["uvs"] and not by["Bumpy"]["picture"], "one with only a normal map says it needs the coordinates of a picture")
ok(by["Lost"]["missing"] == ["gone.png"], f"a picture that is not there is named ({by['Lost']['missing']})")
big = take(ALL, ["Wood"], RENDER_STUDIO_IMPORT_BUDGET=str(1 << 30))["taken"][0]
ok(not big["reduced"] and len(big["package"]["blend"]) > len(w["package"]["blend"]), "…and those that fit stay as they are")
one = take(os.path.join(D, "one.blend"))
ok([i["name"] for i in one.get("taken", [])] == ["Glass"] and one["taken"][0]["transmission"] == 1, "a file with one material: taken at once")
open(os.path.join(D, "junk.blend"), "wb").write(b"not a blend" * 50)
ok("error" in take(os.path.join(D, "junk.blend")), "a file that is not a .blend is an error, said")

# the render, with the file and its textures gone
import shutil
shutil.copyfile(sys.argv[2], os.path.join(D, "render_scene.py"))
shutil.rmtree(os.path.join(D, "tex")); os.remove(ALL)
json.dump({n: i["package"] for n, i in by.items()}, open(os.path.join(D, "pkgs.json"), "w"))
json.dump(big["package"], open(os.path.join(D, "big.json"), "w"))
RENDER = '''
import bpy, json, sys, numpy as np
REPO, D = sys.argv[-2:]
src = open(REPO + "/render_studio/blender/studio_scene.py", encoding="utf-8").read().rstrip().rsplit("\\nmain()", 1)[0]
st = {"__name__": "studio_scene", "__file__": D + "/studio_scene.py"}; exec(compile(src, "studio_scene.py", "exec"), st)
bpy.ops.wm.read_factory_settings(use_empty=True)
def mean(i): return np.array(i.pixels[:]).reshape(-1, i.channels)[:, :3].mean(0).round(2).tolist()
st["_load_blender_package"](json.load(open(D + "/big.json"))); was = {i.name: [mean(i), i.size[0]] for i in bpy.data.images}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; pk = json.load(open(D + "/pkgs.json"))
me = bpy.data.meshes.new("w"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(name="Model UV")
for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = c
m = bpy.data.materials.new("Wood (2)"); m.use_nodes = True; me.materials.append(m)
sc.collection.objects.link(bpy.data.objects.new("wall", me))
print("N", st["apply_blender_packages"]({"Wood (2)": {"type": "generic", "blender": pk["Wood"]}}))
new = me.materials[0]
imgs = {i.name: i for i in bpy.data.images}
print("RESULT", json.dumps({"name": new.name, "paths": [i.filepath for i in imgs.values()], "sizes": {k: list(i.size) for k, i in imgs.items()},
    "means": {k: mean(i) for k, i in imgs.items()}, "float": {k: i.is_float for k, i in imgs.items()}, "cs": {k: i.colorspace_settings.name for k, i in imgs.items()},
    "was": was, "uv": [n.uv_map for n in new.node_tree.nodes if n.type == "NORMAL_MAP"], "texts": len(bpy.data.texts)}))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.location = (0, 0, 2); sc.collection.objects.link(cam); sc.camera = cam
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 3; sc.collection.objects.link(sun)
sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.device = "CPU"; sc.render.resolution_x = sc.render.resolution_y = 32
sc.view_settings.view_transform = "Standard"; sc.render.filepath = D + "/r.png"; bpy.ops.render.render(write_still=True)
print("PIXEL", json.dumps(mean(bpy.data.images.load(D + "/r.png"))))
'''
r = run(RENDER, REPO, D)
got = {l.split(" ", 1)[0]: json.loads(l.split(" ", 1)[1]) for l in r.stdout.splitlines() if l.startswith(("RESULT ", "PIXEL "))}
res, px = got.get("RESULT", {}), got.get("PIXEL", [0, 0, 0]); print(json.dumps(res))
ok(res.get("name") == "Wood (2)" and res.get("uv") == [""], "the render wears it under the drawing's name, on the model's own coordinates")
ok(not any(os.path.basename(D) in p for p in res["paths"]), "no folder of the computer it was made on is kept")
ok(max(max(s) for s in res["sizes"].values()) <= 2048 and max(n for _m, n in res["was"].values()) == 3000
   and all(abs(a - b) < .02 for k, (m, _n) in res["was"].items() for a, b in zip(m, res["means"][k])),
   f"the reduced pictures say the same as the big ones ({res['was']})")
ok(res["float"].get("wood_rough.exr") and res["cs"].get("wood_rough.exr") == "Non-Color", "…a 32-bit map stays a float one, and data")
ok(px[0] > px[1] > px[2] > 0.05 and px[0] - px[2] > .2, f"rendered with the file and its textures gone, it is the wood's colour ({px})")
print("FAILED" if fails else "ALL PASSED", len(fails)); sys.exit(1 if fails else 0)
