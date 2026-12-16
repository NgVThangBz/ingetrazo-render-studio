"""Depth of field: a real Blender. The focus is the eye→target distance, off at 0, f-stop falls with the amount."""
import math, os, shutil, sys
import bpy
argv = sys.argv[sys.argv.index("--") + 1:]
REPO, RS, OUT = (os.path.abspath(a) for a in argv[:3])
os.makedirs(OUT, exist_ok=True)
shutil.copyfile(RS, os.path.join(OUT, "render_scene.py"))
src = open(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), encoding="utf-8").read().rstrip().rsplit("\nmain()", 1)[0]
studio = {"__name__": "studio_scene", "__file__": os.path.join(OUT, "studio_scene.py")}
exec(compile(src, "studio_scene.py", "exec"), studio)
fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
cfg = {"eye": [0, -10, 2], "target": [0, 0, 2], "up": [0, 0, 1], "fov_deg": 40, "perspective": True}
studio["core"]["set_camera"](sc, cfg, 320, 200)
studio["set_dof"](sc, cfg, 0.0)
ok(not sc.camera.data.dof.use_dof, "off at 0")
studio["set_dof"](sc, cfg, 0.5)
d = sc.camera.data.dof
ok(d.use_dof and abs(d.focus_distance - 10.0) < 1e-3, f"focused on the view's middle ({d.focus_distance:.2f} m)")
f_half = d.aperture_fstop
studio["set_dof"](sc, cfg, 1.0)
ok(sc.camera.data.dof.aperture_fstop < f_half < 32.0, f"more amount, wider aperture (f/{f_half:.1f} → f/{sc.camera.data.dof.aperture_fstop:.1f})")
studio["set_dof"](sc, dict(cfg, perspective=False), 1.0)
ok(not sc.camera.data.dof.use_dof, "not for an orthographic view")
# the same slider, the same blur, whatever the distance in focus (until Blender's widest aperture, f/0.1)
def blur_share(focus, amount, lens=35.0, sensor=36.0, w=1600, h=900, fit="HORIZONTAL"):
    n = studio["dof_fstop"](lens, sensor, focus, amount, w, h, fit)
    f, s = lens / 1000.0, max(focus, 1.5 * lens / 1000.0)
    coc = f * f / (n * (s - f))                                  # the circle's diameter on the sensor, for what is half as far
    side = {"HORIZONTAL": w, "VERTICAL": h}.get(fit, max(w, h))
    return n, coc / 2.0 / (sensor / 1000.0) * side / w           # its radius, as a share of the picture's width
for focus in (4.0, 10.0):
    n, share = blur_share(focus, 0.5)
    ok(abs(share - 0.5 * studio["DOF_SHARE"]) < 1e-6 and 0.1 < n < 32.0, f"depth of field 50 % blurs the same at {focus:g} m (f/{n:.2f}, {share:.4f} of the width)")
ok(blur_share(10.0, 0.0)[0] > 20.0, "amount 0: nearly closed down")
ok(studio["dof_fstop"](35.0, 36.0, 200.0, 1.0, 1600, 900, "HORIZONTAL") == 0.1, "a far focus tops out at Blender's widest aperture, f/0.1")
ok(abs(blur_share(10.0, 0.5, fit="VERTICAL")[1] - 0.5 * studio["DOF_SHARE"]) < 1e-6, "…also for a camera fitted to the picture's height")
studio["set_dof"](sc, cfg, 0.0, 0.0, 2.8)
ok(sc.camera.data.dof.use_dof and abs(sc.camera.data.dof.aperture_fstop - 2.8) < 1e-4, "an f-stop is the aperture, with no amount")
sys.exit(1 if fails else 0)
