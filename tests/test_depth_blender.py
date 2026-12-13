"""The picture's depth, with a real Blender: metres along the view axis, 1e10 on the sky, and a second depth that stops at a pane of
glass where the first looks through it. The scene is left as it was found.
argv (after --): <render-studio repo> <IngeTrazo render_scene.py> <out dir>"""
import math, os, shutil, sys
import bpy
import numpy as np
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

def build(glass):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 160, 90
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    def mat(c, alpha=1.0, name="m"):
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]; b.inputs[0].default_value = c; b.inputs["Alpha"].default_value = alpha
        return m
    def box(loc, size, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size; o.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(mat((0.4, 0.5, 0.4, 1), name="Ground"))
    box((0, 20, 2), (6, 2, 4), mat((0.8, 0.2, 0.2, 1), name="Wall"))                       # a wall 20 m ahead
    if glass:
        box((0, 8, 2), (6, 0.1, 4), mat((0.8, 0.9, 1, 1), 0.25, name="Pane"))                # a pane 8 m ahead, in front of it
    bpy.ops.object.camera_add(location=(0, 0, 2), rotation=(math.radians(90), 0, 0)); sc.camera = bpy.context.object
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), 0, math.radians(30))); bpy.context.object.data.energy = 3
    sc.render.filepath = os.path.join(OUT, "pic.png")
    return sc

sc = build(glass=False)
before = (sc.render.filepath, sc.render.image_settings.file_format, getattr(sc.render, "use_compositing", None), sc.eevee.taa_render_samples)
png = sc.render.filepath
studio["save_depth"](sc, png)
f = studio["depth_file"](png)
ok(os.path.isfile(f), "the depth is kept beside the picture")
d = np.load(f)
depth = d["depth"]
ok(depth.shape == (90, 160), f"the size of the picture ({depth.shape})")
ok(abs(float(depth[45, 80]) - 19.0) < 0.2, f"the wall in the middle is 19 m (the wall's face, {float(depth[45, 80]):.2f})")
ok(float(depth[0, 0]) > 1e8, "the sky has no distance")
ok(float(depth[85, 80]) < 15.0, f"the ground at the foot of the picture is nearer than the wall ({float(depth[85, 80]):.1f} m)")
ok("solid" not in d.files, "no glass: no second depth")
ok("ids" in d.files and d["ids"].shape == (90, 160) and d["ids"].dtype == np.int16, "which material each pixel shows, as small numbers")
names = list(d["names"])
ok(sorted(names) == ["Ground", "Wall"], f"…and the materials' names ({names})")
ids = d["ids"]
ok(names[ids[45, 80] - 1] == "Wall" and names[ids[85, 80] - 1] == "Ground" and ids[0, 0] == 0, "…the wall is the wall, the ground the ground, the sky nothing")
ok(set(np.unique(ids)) <= {0, 1, 2} and len(np.unique(ids)) == 3, "…and no edge is a blend of two materials")
ok(before == (sc.render.filepath, sc.render.image_settings.file_format, getattr(sc.render, "use_compositing", None), sc.eevee.taa_render_samples), "the scene is as it was")
ok(not [n for n in bpy.data.node_groups if "depth" in n.name], "no node group left behind")
ok(not os.path.exists(os.path.join(OUT, "_depth.exr")), "no temporary file left")

sc = build(glass=True)
png = sc.render.filepath
studio["save_depth"](sc, png)
d = np.load(studio["depth_file"](png))
ok("solid" in d.files, "glass: a second depth is kept")
ok(abs(float(d["depth"][45, 80]) - 19.0) < 0.2, "the first depth looks through the glass to the wall")
ok(abs(float(d["solid"][45, 80]) - 7.95) < 0.2, f"the second stops at the glass ({float(d['solid'][45, 80]):.2f} m)")
ids = d["ids"]; names = list(d["names"])
ok(names[ids[45, 80] - 1] == "Pane", "glass: the pane is a material of its own to pick, though the render looks through it")
ok(not [m for m in bpy.data.materials if m.name.startswith("rs_id_")], "the flat materials are gone")
ok(all(s.material is not None and not s.material.name.startswith("rs_id_") for o in bpy.data.objects if o.type == "MESH" for s in o.material_slots), "every object has its own materials back")
ok(sc.render.film_transparent is False and sc.render.filter_size > 0.5, "the render settings are as they were")
pane = [m for m in bpy.data.materials if m.use_nodes and m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value < 0.5 or abs(m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value - 0.25) < 1e-6]
ok(len(pane) == 1, "the glass is as clear as it was after the second depth")
# each kept on its own
d.close()
for dist, mats in ((True, False), (False, True)):
    os.remove(studio["depth_file"](png))
    studio["save_depth"](sc, png, dist, mats)
    with np.load(studio["depth_file"](png)) as z:
        files = sorted(z.files)
    ok(("depth" in files) == dist and ("ids" in files) == mats, f"distances={dist}, materials={mats}: only that is kept ({files})")
os.remove(studio["depth_file"](png))
studio["save_depth"](sc, png, False, False)
ok(not os.path.exists(studio["depth_file"](png)), "neither: no file")
# the shares of light
sc = build(glass=False); png = sc.render.filepath
for flags, what in (((False, False, True), "light only"),):
    os.remove(studio["depth_file"](png)) if os.path.exists(studio["depth_file"](png)) else None
    keep = (sc.render.resolution_percentage, sc.render.use_compositing, sc.compositing_node_group, sc.eevee.taa_render_samples)
    studio["save_depth"](sc, png, *flags)
    with np.load(studio["depth_file"](png)) as z:
        files = sorted(z.files)
        lt = z["light"].astype(np.float32) / 255.0 if "light" in files else None
    ok(files == ["light"], f"{what}: only the light is kept ({files})")
    ok(lt is not None and lt.shape == (45, 80, 3), f"…at half size ({None if lt is None else lt.shape})")
    ok(lt is not None and float(lt[40:, :, 0].mean()) > 0.3, f"…the ground is lit mostly by the sun's light ({float(lt[40:, :, 0].mean()):.2f})" if lt is not None else "…")
    ok(lt is not None and float(lt[:, :, 1].max()) < 0.01, "…EEVEE has no bounced light apart: its share is 0")
    ok(lt is not None and float(lt[2, 40].sum()) < 0.05, f"…the sky is neither direct, bounced nor reflected ({lt[2, 40].round(2).tolist() if lt is not None else ''})")
    ok((sc.render.resolution_percentage, sc.render.use_compositing, sc.compositing_node_group, sc.eevee.taa_render_samples) == keep, "…and the scene is as it was")
    ok(not [n for n in bpy.data.node_groups if "light" in n.name.lower()], "…no node group left behind")
# a very big picture: distances and materials are made at half size and enlarged
sc = build(glass=False); png = sc.render.filepath
sc.render.resolution_x, sc.render.resolution_y = 3201, 1801
studio["save_depth"](sc, png, True, True)
with np.load(studio["depth_file"](png)) as z:
    big = {k: z[k] for k in z.files}
ok(big["depth"].shape == (1801, 3201) and big["ids"].shape == (1801, 3201), f"big picture: the arrays are the picture's own size, odd as it is ({big['depth'].shape})")
bn = list(big["names"])
ok(bn[big["ids"][900, 1600] - 1] == "Wall" and bn[big["ids"][1750, 1600] - 1] == "Ground" and big["ids"][5, 5] == 0, "…the materials are where they should be")
ok(abs(float(big["depth"][900, 1600]) - 19.0) < 0.2, f"…and the depth is right ({float(big['depth'][900, 1600]):.2f} m)")
ok(sc.render.resolution_percentage == 100, "…and the scene is as it was")
sc.render.resolution_x, sc.render.resolution_y = 160, 90

# the layers of a PSD
sys.path.insert(0, os.path.join(REPO, "tests"))
import psd_reader
sc = build(glass=False); png = sc.render.filepath
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
sc.render.filepath = png; bpy.ops.render.render(write_still=True)
keep = (sc.render.resolution_percentage, sc.render.use_compositing, sc.compositing_node_group, sc.eevee.taa_render_samples)
studio["save_layers"](sc, png, ["Direct", "Bounced", "Reflect", "Rest"], None, ("light", "materials"))
f = os.path.splitext(png)[0] + ".psd"
ok(os.path.isfile(f), "layers: a PSD is saved beside the picture")
psd = psd_reader.read(f)
vis = [l for l in psd["layers"] if not l["flags"] & 2 and l["rgb"] is not None]          # (the hidden ones are for retouching by hand)
names = [l["name"] for l in vis]
ok(psd["size"] == (90, 160), f"…at the picture's size ({psd['size']})")
ok(names[0] == "Emission and sky" and "Direct" in names and "Reflect" in names and "Bounced" not in names, f"…with its names, bottom to top, and no empty layer ({names})")
ok(vis[0]["mode"] == "norm" and all(l["mode"] == "lddg" for l in vis[1:]), "…the first Normal, the others Linear Dodge")
total = sum(l["rgb"].astype(np.int64) for l in vis)
ok(int(np.abs(total - psd["merged"].astype(np.int64)).max()) == 0, "…stacked they add up to the merged picture exactly")
pngpix = studio["_read_pixels"](png)[..., :3]
ok(float(np.abs(psd["merged"].astype(np.float32) / 65535.0 - pngpix).max()) < 1.5 / 65535.0, "…which is the picture")
dl = [l for l in vis if l["name"] == "Direct"][0]["rgb"].astype(np.float32).mean()
ok(dl > 0.3 * psd["merged"].astype(np.float32).mean(), "…the direct light is most of a sunlit picture")
hidden = {l["name"]: l for l in psd["layers"] if l["flags"] & 2}
ok("Wall" in hidden and "Ground" in hidden and hidden["Wall"]["alpha"] is not None and hidden["Wall"]["alpha"].max() == 65535 and hidden["Wall"]["alpha"].min() == 0, f"…and, hidden, a mask for each material ({sorted(hidden)})")
ok(psd["layers"][-1]["name"] == "Materials" and "</Layer group>" in [l["name"] for l in psd["layers"]], "…in a folder")
ok((sc.render.resolution_percentage, sc.render.use_compositing, sc.compositing_node_group, sc.eevee.taa_render_samples) == keep, "…and the scene is as it was")
sys.exit(1 if fails else 0)
