"""From the job to the window, with a real Blender: a render that keeps its distances leaves <picture>.depth.npz beside the PNG (with the
second depth that stops at the pane of glass in front of the wall), and the window then fogs, blurs and changes the sky. The render that
does not ask for them leaves no file. argv: <ingetrazo-src> <render-studio repo> <out dir> <blender.exe>"""
import copy, json, math, os, subprocess, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
BLENDER = sys.argv[4] if len(sys.argv) > 4 else None
sys.path[:0] = [SRC, REPO]
from pathlib import Path
import numpy as np
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QImage, QVector3D
from core.camera import OrbitCamera
from core.materials import Material
from core.scene import Scene
from render_studio import depth_fx, panel as P
from render_studio.preview import ImageWindow
from render_studio.widgets import set_value

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)
if not BLENDER:
    print("(no Blender given)"); sys.exit(0)
out = Path(OUT); out.mkdir(parents=True, exist_ok=True)
scene = Scene()
scene.materials["Vidre"] = Material("Vidre", color=(0.8, 0.9, 0.95), opacity=0.25)
def quad(pts, attrs):
    f = scene.mesh.add_face([QVector3D(*q) for q in pts]); f.attrs.update(attrs)
quad([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], {"color": (0.5, 0.5, 0.5)})
quad([(-12, 4, 0), (12, 4, 0), (12, 4, 14), (-12, 4, 14)], {"color": (0.85, 0.08, 0.08)})            # the red wall, 4 m from the origin
quad([(-3, 0, 0), (3, 0, 0), (3, 0, 5), (-3, 0, 5)], {"mat": "Vidre", "color": (0.8, 0.9, 0.95), "opacity": 0.25})
cam = OrbitCamera(); cam.target = QVector3D(0, 0, 2.5); cam.distance = 14
cam.yaw = math.radians(-90); cam.pitch = math.radians(0)

def render(name, depth, keep_materials=False, keep_light=False, engine="eevee", psd=False, parts=("light", "depth", "materials", "occlusion")):
    d = out / name
    job, script = P.write_studio_job(scene, cam, d, "clear", {}, engine=engine, quality=0, width=400, height=300,
                                     materials=copy.deepcopy({}), live=False)
    data = json.loads(job.read_text(encoding="utf-8"))
    data["studio"]["auto_exposure"] = False; data["exposure"] = -0.4
    if depth:
        data["studio"]["depth"] = True
    if keep_materials:
        data["studio"]["keep_materials"] = True
    if keep_light:
        data["studio"]["keep_light"] = True
    if psd:
        data["studio"]["psd_layers"] = True
        data["studio"]["psd_parts"] = list(parts)
        data["studio"]["layer_names"] = ["Direct light", "Bounced light", "Reflections", "Sky", "Glass", "Emission", "Ambient occlusion", "Depth", "Materials", "Emission and sky"]
    job.write_text(json.dumps(data, indent=2), encoding="utf-8")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(script), "--", str(job)],
                       capture_output=True, text=True, timeout=600)
    return Path(data["output"]), r.stdout + r.stderr

png, log = render("plain", False)
ok(png.is_file() and not Path(depth_fx.depth_file(png)).exists(), "a render that does not ask: the picture and no distances file")
png, log = render("mats", False, True)
with np.load(depth_fx.depth_file(png)) as z:
    ok(z.files == ["ids", "names"], f"only the materials asked for: only they are kept ({z.files})")
for eng in ("eevee", "cycles"):
    png, log = render("light_" + eng, False, False, True, eng)
    with np.load(depth_fx.depth_file(png)) as z:
        files = z.files
        lt = z["light"] if "light" in files else None
    ok(files == ["light"] and lt is not None and lt.shape == (150, 200, 3), f"{eng}: only the light is kept, at half size ({files})")
    ok(lt is not None and lt[..., 0].max() > 100, f"{eng}: there is direct light in it")
    if eng == "cycles":
        ok(lt is not None and lt[..., 1].max() > 5, "cycles: and bounced light apart, which EEVEE has not")
    w_ = ImageWindow(); w_.set_image(png); qa.processEvents()
    set_value(w_.light_sl["direct"], 0.0); qa.processEvents()
    ok(w_.shown.astype(int).sum() < w_.original.astype(int).sum() * 0.9, f"{eng}: less direct light makes the real picture darker")
    w_.close()
sys.path.insert(0, os.path.join(REPO, "tests"))
import psd_reader
for eng in ("eevee", "cycles"):
    png, log = render("psd_" + eng, False, psd=True, engine=eng)
    f = depth_fx.layers_file(png)
    ok(Path(f).is_file() and not Path(depth_fx.depth_file(png)).exists(), f"{eng}: a PSD beside the picture, and no other file asked for")
    ok("from the picture's own render" in log, f"{eng}: the layers come from the picture's own render, not a second one")
    ok(not list(Path(png).parent.glob("_light_*")), f"{eng}: no file of the shares is left")
    psd = psd_reader.read(f)
    vis = [l for l in psd["layers"] if not l["flags"] & 2 and l["rgb"] is not None]
    names = [l["name"] for l in vis]
    allnames = [l["name"] for l in psd["layers"]]
    ok(psd["size"] == (300, 400) and names[0] == "Sky" and "Direct light" in names, f"{eng}: layers at the picture's size ({names})")
    ok("Emission" not in names and ("Glass" in names) == (eng == "cycles" and "Glass" in names), f"{eng}: no empty layer")
    ok("Ambient occlusion" in allnames and "Depth" in allnames and "Materials" in allnames, f"{eng}: and, hidden, the occlusion, the depth and the materials ({allnames})")
    ok([l["mode"] for l in psd["layers"] if l["name"] == "Ambient occlusion"] == ["mul "], f"{eng}: the occlusion multiplies")
    total = sum(l["rgb"].astype(np.int64) for l in vis)
    ok(int(np.abs(total - psd["merged"].astype(np.int64)).max()) == 0, f"{eng}: they stack back into the merged picture exactly")
    ref = QImage(str(png)).convertToFormat(QImage.Format_RGB888)
    arr = np.frombuffer(ref.constBits(), np.uint8, ref.bytesPerLine() * 300).reshape(300, ref.bytesPerLine())[:, :1200].reshape(300, 400, 3)
    ok(int(np.abs((psd["merged"] >> 8).astype(int) - arr.astype(int)).max()) <= 1, f"{eng}: the merged picture is the one rendered")
png, log = render("psd_mat", False, psd=True, parts=("materials",))
psd = psd_reader.read(depth_fx.layers_file(png))
allnames = [l["name"] for l in psd["layers"]]
vis = [l for l in psd["layers"] if not l["flags"] & 2 and l["rgb"] is not None]
ok([l["name"] for l in vis] == ["Picture"] and "Materials" in allnames and "Depth" not in allnames and "Ambient occlusion" not in allnames, f"only the materials ticked: the picture and its masks, nothing else ({allnames})")
ok(int(np.abs(vis[0]["rgb"].astype(np.int64) - psd["merged"].astype(np.int64)).max()) == 0, "…and the picture is the merged one")
png, log = render("light_psd", False, keep_light=True, psd=True, parts=("light",))
with np.load(depth_fx.depth_file(png)) as z:
    lt = z["light"]
ok("light from the picture's own render" in log and lt.shape == (150, 200, 3) and lt.dtype == np.uint8, f"light for the window and a PSD: the window's shares come from the picture's own render, no render of their own ({lt.shape})")
ok(float(lt[100:, :, 0].mean()) > 0.2 * 255 and Path(depth_fx.layers_file(png)).is_file(), "…and they are the light: the ground is lit by the sun; the PSD is there too")
png, log = render("glass_light", True, keep_light=True, psd=True, parts=("light", "depth"))
with np.load(depth_fx.depth_file(png)) as z:
    ok("solid" in z.files and "light" in z.files, f"with glass, distances and a PSD the window still gets its light ({z.files}): {'light failed' in log}")
w = ImageWindow(); w.show(); w.set_image(png); qa.processEvents()
ok(w.light_box.isVisible(), "…and its Light card shows")
w.close()
png, log = render("kept", True)
ok(png.is_file() and Path(depth_fx.depth_file(png)).is_file(), "a render that asks: the distances beside the picture")
got = depth_fx.load(png, (300, 400))
ok(got is not None, "…of the picture's own size")
depth, solid = got
ok(solid is not None, "…with the second depth, because the picture has glass")
mid = (150, 200)
ok(3.5 < float(solid[mid]) < 14.5 and float(depth[mid]) > float(solid[mid]) + 3, f"…it stops at the pane ({float(solid[mid]):.1f} m) where the other goes to the wall ({float(depth[mid]):.1f} m)")
ok(float(depth[-5, 200]) < float(solid[mid]), "the ground at the foot of the picture is nearer than the pane")
ok("depth failed" not in log, "Blender did not say it failed")

w = ImageWindow(); w.show(); w.set_image(png); qa.processEvents()
ok(w.dist_box.isVisible() and w.solid is not None, "the window shows the Distance card with the glass known")
base = w.shown.copy()
set_value(w.dist["fog"], 1.0); qa.processEvents()
ok(not np.array_equal(w.shown, base), "fog changes the real render")
set_value(w.dist["fog"], 0.0); set_value(w.dist["dof"], 1.0); qa.processEvents()
ok(not np.array_equal(w.shown, base), "depth of field changes the real render")
print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
