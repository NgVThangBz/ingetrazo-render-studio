"""Face-me figures after a model patch in the live preview: the figures that stay keep the matrix they were
imported with, so they still show their face to the camera (they used to come out a quarter turn off, or more,
after a change to another part of a big model, and stayed so as the camera moved).
argv (after --): <render-studio repo> <IngeTrazo's render_scene.py> <out dir>. Runs in Blender, or with the bpy module."""
import math, os, shutil, sys
import bpy
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
REPO, RS, OUT = (os.path.abspath(a) for a in argv[:3])
os.makedirs(OUT, exist_ok=True)
shutil.copyfile(RS, os.path.join(OUT, "render_scene.py"))
src = open(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), encoding="utf-8").read().rstrip().rsplit("\nmain()", 1)[0]
studio = {"__name__": "studio_scene", "__file__": os.path.join(OUT, "studio_scene.py")}
exec(compile(src, "studio_scene.py", "exec"), studio)
core = studio["core"]
fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
bpy.ops.wm.read_factory_settings(use_empty=True)

def figure(name, x):
    """A card standing at (x, 0, 0) looking along -Y, as the file writes it (heading -90°)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x - 0.3, 0, 0), (x + 0.3, 0, 0), (x + 0.3, 0, 1.7), (x - 0.3, 0, 1.7)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob["ingetrazo_faceme"] = [x, 0.0, 0.0, -math.pi / 2]
    return ob

def off(fig, eye):
    """Degrees between the card's face and the way to the eye, about the vertical."""
    obj, feet = fig[0], fig[1]
    n = (obj.matrix_world.to_3x3() @ obj.data.polygons[0].normal).normalized()
    d = Vector(eye) - feet
    return abs(math.degrees(math.atan2(n.x * d.y - n.y * d.x, n.x * d.x + n.y * d.y)))

cam = lambda eye: {"eye": eye, "target": (0, 0, 1), "perspective": True}
figure("Figure A", 5.0)
figure("Figure B", -5.0)
figs = core["find_figures"]()
core["face_figures"](figs, cam((20, 0, 2)))                 # the preview looked from the side
ok(all(off(f, (20, 0, 2)) < 0.01 for f in figs), "built: the figures face the camera")

kept = studio["figures_by_name"](figs, {"Figure B"})          # a patch replaces Figure B's piece...
bpy.data.objects.remove(bpy.data.objects["Figure B"])
figure("Figure B", -5.0)                                       # ...and brings it again, fresh from the file
figure("Figure C", 0.0)                                        # with one more
after = studio["kept_figures"](kept, core["find_figures"]())
ok(len(after) == 3, "after the patch: three figures")
for eye in ((0, -20, 2), (20, 0, 2), (-15, 15, 2)):
    core["face_figures"](after, cam(eye))
    worst = max(off(f, eye) for f in after)
    ok(worst < 0.01, f"after the patch, camera at {eye}: every figure shows its face ({worst:.1f}° off at worst)")

stale = core["find_figures"]()                                 # what the patch read before: the turned matrix
core["face_figures"](stale, cam((0, -20, 2)))
ok(max(off(f, (0, -20, 2)) for f in stale) > 45, "(the bug: read again after a turn, a kept figure is off)")
print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
