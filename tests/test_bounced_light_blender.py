"""The bounced light of EEVEE and the solid lawn of the live view in Cycles, with a REAL Blender.

The lawn of test_grass_blender.py. Checks: EEVEE's scene carries the baked grid of light and Cycles' does not; the lawn of
the live view in Cycles is one mesh whose picture is the loose tufts' (and becomes loose tufts again for the final picture);
with too little free memory in the graphics card, or in a final picture, the tufts stay loose.

Run:  blender -b --factory-startup --python tests/test_bounced_light_blender.py -- <repo> <render_scene.py> <out dir>
"""
import json, os, shutil, struct, subprocess, sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO = os.path.abspath(argv[0])
RENDER_SCENE = os.path.abspath(argv[1])
OUT = os.path.abspath(argv[2])
os.makedirs(OUT, exist_ok=True)

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)


def save(path, rgb):
    rgb = np.asarray(rgb, np.float32)
    h, w = rgb.shape[:2]
    img = bpy.data.images.new("tmp", w, h, alpha=False)
    img.pixels.foreach_set(np.concatenate([rgb[::-1], np.ones((h, w, 1), np.float32)], axis=2).ravel())
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)
    return path


N = 64
rng = np.random.default_rng(1)
yy, xx = np.mgrid[0:N, 0:N] / float(N)
lawn = np.where((xx < 0.5)[..., None], (0.55, 0.16, 0.08), (0.12, 0.42, 0.08)).astype(np.float32)
lawn *= rng.uniform(0.85, 1.1, (N, N, 1)).astype(np.float32)
PICS = {"Lawn": save(os.path.join(OUT, "lawn.png"), lawn),
        "Path": save(os.path.join(OUT, "paving.png"), np.full((N, N, 3), 0.55, np.float32))}
# The lawn's picture covers the whole lawn once (one 6 m tile): left half reddish, right half green.
QUADS = {"Lawn": ([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], 6.0),
         "Path": ([(-3, -4.2, 0), (3, -4.2, 0), (3, -3, 0), (-3, -3, 0)], 1.0)}


def write_glb(path):
    buf = bytearray(); views, accessors, meshes, nodes, materials, images, textures = [], [], [], [], [], [], []

    def add(data, target=None):
        while len(buf) % 4:
            buf.append(0)
        v = {"buffer": 0, "byteOffset": len(buf), "byteLength": len(data)}
        if target:
            v["target"] = target
        buf.extend(data); views.append(v)
        return len(views) - 1

    for i, (name, (pts, tile)) in enumerate(QUADS.items()):
        p = np.array(pts, np.float32)
        uv = np.array([[(q[0] - p[0][0]) / tile, -(q[1] - p[0][1]) / tile] for q in p], np.float32)
        gl = p[:, [0, 2, 1]] * np.array([1, 1, -1], np.float32)
        ng = np.tile(np.array([0, 1, 0], np.float32), (4, 1))
        idx = np.array([0, 1, 2, 0, 2, 3], np.uint16)
        acc = []
        for arr, typ in ((gl, "VEC3"), (ng, "VEC3"), (uv, "VEC2")):
            a = {"bufferView": add(arr.tobytes(), 34962), "componentType": 5126, "count": 4, "type": typ}
            if arr is gl:
                a["min"], a["max"] = arr.min(0).tolist(), arr.max(0).tolist()
            accessors.append(a); acc.append(len(accessors) - 1)
        accessors.append({"bufferView": add(idx.tobytes(), 34963), "componentType": 5123, "count": 6, "type": "SCALAR"})
        with open(PICS[name], "rb") as fh:
            images.append({"bufferView": add(fh.read()), "name": os.path.basename(PICS[name]), "mimeType": "image/png"})
        textures.append({"source": i, "sampler": 0})
        materials.append({"name": name, "doubleSided": True,
                          "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 1.0,
                                                   "baseColorTexture": {"index": i}},
                          "extras": {"ingetrazo_finish": "matte"}})
        meshes.append({"name": name, "primitives": [{"attributes": {"POSITION": acc[0], "NORMAL": acc[1],
                       "TEXCOORD_0": acc[2]}, "indices": len(accessors) - 1, "material": i}]})
        nodes.append({"name": name, "mesh": i})
    while len(buf) % 4:
        buf.append(0)
    gltf = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}],
            "nodes": nodes, "meshes": meshes, "materials": materials, "images": images, "textures": textures,
            "samplers": [{"wrapS": 10497, "wrapT": 10497}], "accessors": accessors, "bufferViews": views,
            "buffers": [{"byteLength": len(buf)}]}
    js = json.dumps(gltf).encode(); js += b" " * (-len(js) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf)))
        fh.write(struct.pack("<II", len(js), 0x4E4F534A)); fh.write(js)
        fh.write(struct.pack("<II", len(buf), 0x004E4942)); fh.write(bytes(buf))


def run(tag, engine, lawn_spec, live=False):
    work = os.path.join(OUT, tag); os.makedirs(work, exist_ok=True)
    glb = os.path.join(work, "model.glb"); write_glb(glb)
    job = {"glb": glb, "output": os.path.join(work, "render.png"), "blend": os.path.join(work, "render.blend"),
           "width": 480, "height": 300, "engine": engine, "samples": 32 if engine == "cycles" else 16,
           "camera": {"eye": [0.0, -5.5, 1.1], "target": [0.0, 0.5, 0.0], "up": [0, 0, 1], "perspective": True,
                      "fov_deg": 45.0, "half_height": 2.0, "near": 0.05, "far": 1000.0},
           "ambience": "day", "exposure": -0.6, "sun": [0.4, -0.5, 0.6], "sun_strength": 3.0,
           "lights": [], "ground": None,
           "studio": {"live": live, "looks": ["AgX - Medium High Contrast", "Medium High Contrast"], "clouds": 0.0,
                      "auto_exposure": True, "materials": {"Lawn": lawn_spec,
                                                           "Path": {"type": "generic", "roughness": 0.8}}}}
    jp = os.path.join(work, "job.json")
    with open(jp, "w", encoding="utf-8") as fh:
        json.dump(job, fh, indent=2)
    shutil.copyfile(RENDER_SCENE, os.path.join(work, "render_scene.py"))
    script = os.path.join(work, "studio_scene.py")
    shutil.copyfile(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), script)
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python", script, "--", jp],
                       capture_output=True, text=True, errors="replace")
    log = r.stdout + r.stderr
    with open(os.path.join(work, "blender.log"), "w", encoding="utf-8") as fh:
        fh.write(log)
    ok(r.returncode == 0 and os.path.isfile(job["output"]), f"[{tag}] Blender rendered (rc {r.returncode})")
    return job, log


def pixels(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1, :, :3]

GRASS = {"type": "grass", "roughness": 0.85, "grass_height": 0.08}


def lawn_groups():
    """(the lawn's group is the solid one, its other group is there, light grids, tufts drawn as instances)"""
    lawn = bpy.data.objects["Lawn"]
    group = next(m.node_group for m in lawn.modifiers if m.type == "NODES")
    dg = bpy.context.evaluated_depsgraph_get()
    n = sum(1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.name == "Lawn")
    return bool(group.get("rs_solid")), bpy.data.node_groups.get(group.get("rs_other") or "") is not None, [p.name for p in bpy.data.lightprobes], n


job, log = run("eevee", "eevee", GRASS)
bpy.ops.wm.open_mainfile(filepath=job["blend"])
solid, _other, grids, n = lawn_groups()
ok("INGETRAZO bounced light" in log and "failed" not in log and len(grids) == 1, f"EEVEE measures the bounced light ({grids})")
ok(not solid and n > 5000, f"EEVEE's lawn is loose tufts ({n})")
probe = next(o for o in bpy.data.objects if o.type == "LIGHT_PROBE")
ok(abs(probe.data.surfel_density - 2 * max(probe.scale)) <= 1,
   f"the light is measured with 2 patches a metre whatever the model's size ({probe.data.surfel_density} for {2 * max(probe.scale):.1f} m)")

loose, log = run("cycles", "cycles", GRASS)
bpy.ops.wm.open_mainfile(filepath=loose["blend"])
solid, _other, grids, n = lawn_groups()
ok("bounced light" not in log and not grids, "Cycles needs no measure")
ok(not solid and n > 5000, f"the final picture's lawn is loose tufts ({n})")

job, log = run("cycles_live", "cycles", GRASS, live=True)
said = next((l for l in log.splitlines() if "INGETRAZO lawn" in l), "")
bpy.ops.wm.open_mainfile(filepath=job["blend"])
solid, other, _grids, n = lawn_groups()
ok("one mesh" in said and solid and n == 0, f"the live lawn is one mesh ({said.strip()}; {n} loose tufts)")
ok(other, "...and the loose one is kept for the final picture")
a, b = pixels(loose["output"]), pixels(job["output"])
rows = slice(int(a.shape[0] * 0.55), int(a.shape[0] * 0.80))
d = np.abs(a[rows].mean(axis=(0, 1)) - b[rows].mean(axis=(0, 1))).max()
ok(d < 0.02, f"...of the same colour ({d:.3f})")
half = a.shape[1] // 2
red = [float((b[rows, s][..., 0] - b[rows, s][..., 1]).mean()) for s in (slice(0, half - 20), slice(half + 20, None))]
ok(red[0] > red[1] + 0.05, f"...with the picture's colour where the blades stand ({red[0]:.3f}, {red[1]:.3f})")

# A graphics card with hardly any free memory: the module's own decision, with its question to the card answered here.
src = open(os.path.join(REPO, "render_studio", "blender", "studio_scene.py"), encoding="utf-8").read()
part = src[src.index("SOLID_SEGS = "):src.index("def lawn_as(")]
space = {"subprocess": subprocess, "say": lambda *a: None, "GRASS_BLADES": int(src.split("GRASS_BLADES = ")[1].split()[0])}
exec(part, space)
for free, tufts, want in ((16 * 1024 ** 3, 600000, True), (4 * 1024 ** 3, 600000, False), (None, 600000, False), (None, 50000, True)):
    space["free_gpu_memory"] = lambda free=free: free
    ok(space["solid_lawn"](tufts) is want, f"{tufts} tufts, free memory {free}: one mesh {want}")

print(f"\nrenders in {OUT}\n{len(fails)} failure(s)", flush=True)
os._exit(1 if fails else 0)
