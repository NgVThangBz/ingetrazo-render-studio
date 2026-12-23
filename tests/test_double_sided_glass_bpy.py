"""A glass pane drawn as one face, seen from its front and from its back, with the `bpy` module, in Cycles: the two differ
without «Double-sided» and are the same with it; and a glass without it is made exactly as always.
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


scene = bpy.context.scene
for o in list(scene.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 32, False, "CPU"
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 96, 64, 100
scene.view_settings.view_transform = "Raw"
scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"


def quad(name, pts, glow=None):
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    p = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if glow is not None:
        p.inputs["Base Color"].default_value = (0, 0, 0, 1)
        p.inputs["Emission Color"].default_value = (1, 1, 1, 1); p.inputs["Emission Strength"].default_value = glow
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    return ob, mat, p


for i in range(16):                                   # stripes behind the pane; a plain wall behind the eye
    x = -4 + i
    quad("s", [(x, 3, -4), (x + 1, 3, -4), (x + 1, 3, 4), (x, 3, 4)], i % 2)
quad("wall", [(-9, -6, -4), (9, -6, -4), (9, -6, 4), (-9, -6, 4)], 3.0)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); scene.collection.objects.link(cam); scene.camera = cam
a = math.radians(55)
cam.location, cam.rotation_euler = (-4 * math.sin(a), -4 * math.cos(a), 0), (math.pi / 2, 0, -a); cam.data.angle = 0.35


def look(turned, **more):
    pts = [(-2, 0, -2), (2, 0, -2), (2, 0, 2), (-2, 0, 2)]
    ob, mat, bsdf = quad("Pane", pts[::-1] if turned else pts)
    specs, names = {mat.name: {"type": "glass", "roughness": 0.0, "transparency": 0.85, **more}}, {mat.name}
    ns["mark_material_types"](specs, names); ns["finishes_for"](names)
    ns["apply_material_specs"](specs, {}, names); ns["apply_last_touches"](specs, names)
    wall = "Thin Wall" in bsdf.inputs and bool(bsdf.inputs["Thin Wall"].default_value)
    scene.render.filepath = os.path.join(work, "o.exr")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(scene.render.filepath)
    px = np.array(img.pixels[:], np.float32).reshape(64, 96, 4)[..., :3]
    bpy.data.images.remove(img); bpy.data.objects.remove(ob, do_unlink=True)
    return px, wall


def apart(**more):
    (f, wall), (b, _w) = look(False, **more), look(True, **more)
    return float(np.abs(f - b).mean()), wall


off, wall = apart()
ok(not wall and off > 0.1, f"without it: the glass of always, its two sides differ ({off:.3f})")
if "Thin Wall" in bpy.data.materials["Pane"].node_tree.nodes["Principled BSDF"].inputs:
    for words, more in (("clear", {}), ("frosted", {"roughness": 0.35, "transparency": 0.6}), ("opal", {"glass_translucency": 0.5})):
        on, wall = apart(double_sided=True, **more)
        ok(wall and on < 0.02, f"double-sided, {words}: the same from both sides ({on:.4f})")
else:
    on, _w = apart(double_sided=True)
    ok(abs(on - off) < 0.02, "a Blender without the thin wall: rendered as without it")
LA = ns["_light_affecting"]
a, b = {"type": "glass"}, {"type": "glass", "double_sided": True}
ok(LA(a, b, "cycles") and not LA(a, b, "eevee"), "ticking it measures the light again in Cycles only")
print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
