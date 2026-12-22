"""The Translucency of a glass (opal glass), with the `bpy` module: a pane before a chequered wall, lit from behind, in Cycles.
Nothing is seen through it at 100 %, it lights up on the side the light is not, it keeps its shine, and a glass without
it (or with the translucency of the type it had before) is made exactly as always.
Skipped without `bpy`. argv: [render-studio repo]; INGETRAZO_RENDER_SCENE: IngeTrazo's render_scene.py"""
import math, os, shutil, sys, tempfile
try:
    import bpy
except ImportError:
    print("SKIP bpy is not installed"); sys.exit(0)
import numpy as np
REPO = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDER_SCENE = os.environ.get("INGETRAZO_RENDER_SCENE", "/home/user/ingetrazo/resources/blender/render_scene.py")
work = tempfile.mkdtemp()
shutil.copyfile(RENDER_SCENE, os.path.join(work, "render_scene.py"))
script = os.path.join(work, "studio_scene.py")
shutil.copyfile(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), script)
ns = {"__name__": "studio_scene_lib", "__file__": script}
exec(compile(open(script, encoding="utf-8").read().rstrip().rsplit("\nmain()", 1)[0] + "\n", script, "exec"), ns)

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)


def glass(spec, eevee=False):
    mat = bpy.data.materials.new("Pane"); mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1.0)
    mesh = bpy.data.meshes.new("pane"); mesh.materials.append(mat)
    mesh.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("pane", mesh); bpy.context.scene.collection.objects.link(ob)
    specs, names = {mat.name: {"type": "glass", "roughness": 0.0, "transparency": 0.85, **spec}}, {mat.name}
    ns["mark_material_types"](specs, names)
    ns["finishes_for"](names)
    ns["apply_material_specs"](specs, {}, names)
    if eevee:
        ns["glass_see_through"](specs, names)
    ns["apply_last_touches"](specs, names)
    return ob, mat, bsdf


def seen_through(mat, bsdf, socket, clear):
    """The share of what is behind that is still seen."""
    mix = next((n for n in mat.node_tree.nodes if n.label == "Translucency"), None)
    v = bsdf.inputs[socket].default_value
    return (1.0 - v if clear else v) * (1.0 - (mix.inputs[0].default_value if mix else 0.0))


def drop(ob):
    bpy.data.objects.remove(ob, do_unlink=True)


# --- how it is made
ob, mat, bsdf = glass({}); plain = len(mat.node_tree.nodes)
ok(ns["_opal_mix"](mat) is None and abs(bsdf.inputs["Transmission Weight"].default_value - 0.85) < 1e-5, "without it: the glass of always")
drop(ob)
ob, mat, bsdf = glass({"translucency": 0.8})
ok(len(mat.node_tree.nodes) == plain and abs(bsdf.inputs["Transmission Weight"].default_value - 0.85) < 1e-5,
   "the translucency it had as another type still does nothing")
drop(ob)
for amount in (0.4, 1.0):
    ob, mat, bsdf = glass({"glass_translucency": amount})
    got = seen_through(mat, bsdf, "Transmission Weight", False)
    ok(abs(got - 0.85 * (1 - amount)) < 1e-4, f"Cycles, {amount:.0%}: {got:.2f} of what is behind is seen")
    drop(ob)
    ob, mat, bsdf = glass({"glass_translucency": amount}, eevee=True)
    got = seen_through(mat, bsdf, "Alpha", True)
    ok(abs(got - 0.85 * (1 - amount)) < 1e-4, f"EEVEE, {amount:.0%}: {got:.2f} of what is behind is seen")
    ok((ns["_clear_sockets"](mat) is None) == (amount >= 0.5), "…and it counts as " + ("a solid" if amount >= 0.5 else "glass") + " for the depth")
    drop(ob)
ob, mat, bsdf = glass({"glass_translucency": 1.0})
ns["xray_model"](0.08, 0.6)
ok(ns["_opal_mix"](mat).default_value == 0.0, "in the X-ray its milky part goes")
drop(ob)
LA = ns["_light_affecting"]
a, b = {"type": "glass", "transparency": 0.8}, {"type": "glass", "transparency": 0.8, "glass_translucency": 0.5}
ok(LA(a, b, "cycles") and not LA(a, b, "eevee"), "moving it measures the light again in Cycles only, as the Transparency does")

# --- how it looks: black and white stripes behind, a lamp behind the pane
scene = bpy.context.scene
for o in list(scene.objects):
    drop(o)
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 48, False, "CPU"
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 96, 96, 100
scene.view_settings.view_transform = "Raw"
scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0, 0, 0, 1)
for i in range(8):
    m = bpy.data.meshes.new("s"); x = -4 + i
    m.from_pydata([(x, 3, -4), (x + 1, 3, -4), (x + 1, 3, 4), (x, 3, 4)], [], [(0, 1, 2, 3)])
    s = bpy.data.materials.new("s"); s.use_nodes = True
    p = next(n for n in s.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (0, 0, 0, 1)
    p.inputs["Emission Color"].default_value = (1, 1, 1, 1); p.inputs["Emission Strength"].default_value = i % 2
    m.materials.append(s)
    scene.collection.objects.link(bpy.data.objects.new("s", m))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); scene.collection.objects.link(cam); scene.camera = cam
cam.location, cam.rotation_euler = (0, -4, 0), (math.pi / 2, 0, 0); cam.data.angle = 0.4


def look(spec):
    ob, _m, _b = glass(spec)
    scene.render.filepath = os.path.join(work, "o.exr")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(scene.render.filepath)
    a = np.array(img.pixels[:], np.float32).reshape(96, 96, 4)[24:72, 8:88, 0]
    bpy.data.images.remove(img); drop(ob)
    cols = a.mean(axis=0)
    return float(cols.max() - cols.min()), float(a.mean())


clear, some, opal = look({}), look({"glass_translucency": 0.5}), look({"glass_translucency": 1.0})
print("stripes, light:", clear, some, opal)
ok(clear[0] > 0.5, "clear glass: the stripes behind are seen")
ok(opal[0] < 0.1 * clear[0] < some[0] < clear[0], "half opal: fainter; at 100 %: gone")
ok(opal[1] > 0.05, "…and the pane is lit from behind")
print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
