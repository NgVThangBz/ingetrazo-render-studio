"""xray_model() in a REAL Blender (5.x): what it changes in a built scene, and what it leaves alone.
Run: blender -b --factory-startup --python test_xray_scene_blender.py -- <render-studio repo> <IngeTrazo render_scene.py> <out dir>"""
import os, shutil, sys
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

def material(name, colour=(0.7, 0.6, 0.5), **inputs):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1.0)
    for k, v in inputs.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m

def cube(name, mat, x=0.0):
    bpy.ops.mesh.primitive_cube_add(location=(x, 0, 0)); o = bpy.context.object; o.name = name
    o.data.materials.append(mat); return o

wall = material("Wall")
glass = material("Glass", (0.8, 0.9, 1.0), Transmission_Weight=1.0, Alpha=0.3); glass["ingetrazo_finish"] = "glass"
lamp = material("Lamp", Emission_Strength=5.0)
leaf = material("Leaf")                                           # a cut-out: its alpha comes from a node
tex = leaf.node_tree.nodes.new("ShaderNodeValue"); tex.outputs[0].default_value = 0.5
leaf.node_tree.links.new(tex.outputs[0], leaf.node_tree.nodes["Principled BSDF"].inputs["Alpha"])
ground = material("IngeTrazo ground"); cap = material("Cap"); cap["rs_section_cap"] = True; sky = material("Sky stuff")
for i, (n, m) in enumerate((("wall", wall), ("glass", glass), ("lamp", lamp), ("leaf", leaf), ("IngeTrazo ground", ground),
                            ("cap", cap), ("studio grass", sky))):
    cube(n, m, i * 3.0)
orphan = material("Not on any model")                            # a copy kept for later (pristine): never touched
orphan[studio["PRISTINE_KEY"]] = True

n, g = studio["xray_model"](0.08, 0.6)
alpha_of = lambda m: m.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
ok(n == 3 and g == 1, f"3 materials changed, 1 of them glass (wall, glass, leaf) — got {n}, {g}")
b = wall.node_tree.nodes["Principled BSDF"]
fr = b.inputs["Alpha"].links[0].from_node if b.inputs["Alpha"].links else None
ok(fr is not None and fr.type == "MAP_RANGE", "the wall's alpha comes from a Map Range")
lw = fr.inputs["Value"].links[0].from_node if fr is not None and fr.inputs["Value"].links else None
ok(lw is not None and lw.type == "LAYER_WEIGHT" and fr.inputs["Value"].links[0].from_socket.name == "Facing", "…fed by Layer Weight's Facing (real 5.x socket)")
ok(abs(fr.inputs["To Min"].default_value - 0.08) < 1e-6 and abs(fr.inputs["To Max"].default_value - (0.08 + 0.6 * 0.92)) < 1e-6,
   f"face-on 8 %, at a slant {fr.inputs['To Max'].default_value:.2f}")
ok(wall.surface_render_method == "DITHERED", "dithered, not sorted blending")
gb = glass.node_tree.nodes["Principled BSDF"]
gm = gb.inputs["Alpha"].links[0].from_node
ok(gb.inputs["Transmission Weight"].default_value == 0.0, "the glass stops refracting (it would be opaque to the rays)")
ok(gm.inputs["To Max"].default_value <= 0.5 + 1e-6, f"a glass is never more than 50 % opaque ({gm.inputs['To Max'].default_value:.2f})")
lb = leaf.node_tree.nodes["Principled BSDF"].inputs["Alpha"].links[0].from_node
ok(lb.type == "MATH" and lb.operation == "MULTIPLY", "a cut-out alpha is multiplied in, not replaced")
ok(not alpha_of(lamp).links and lamp.get("studio_xray") is None, "a lamp (emission) stays as it is")
ok(not alpha_of(ground).links and not alpha_of(cap).links and not alpha_of(sky).links, "the ground, a section cap and the grass are left alone")
ok(not alpha_of(orphan).links, "a kept pristine copy is not touched")
ok(all(m.get("studio_xray") for m in (wall, glass, leaf)), "marked, so a test or a later step can tell")
# the live scene's cache: a different style is a different signature, so the scene is built again (never patched in place)
sig = lambda style: studio["_rest_signature"]({"engine": "eevee", "studio": {"style": style}})
ok(sig({"mode": "none", "parts": {"surface": "xray"}, "xray_opacity": 0.08}) != sig(None)
   and sig({"mode": "none", "parts": {"surface": "xray"}, "xray_opacity": 0.08}) != sig({"mode": "none", "parts": {"surface": "xray"}, "xray_opacity": 0.1}),
   "the rest-signature changes with the style and with the opacity")
# Cycles: more ray bounces through see-through surfaces
sc.render.engine = "CYCLES"
studio["xray_cycles"](sc)
ok(sc.cycles.transparent_max_bounces == 16, f"Cycles: 16 transparent bounces for one pane ({sc.cycles.transparent_max_bounces})")
studio["xray_samples"](sc)
ok(sc.cycles.samples >= 64, f"Cycles: at least 64 samples in a final picture ({sc.cycles.samples})")
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 16
studio["xray_samples"](sc)
ok(sc.eevee.taa_render_samples >= 128, f"EEVEE: at least 128 samples in a final picture ({sc.eevee.taa_render_samples})")
sc.render.engine = "CYCLES"
studio["_STATE"]["xray_glass"] = 9
studio["xray_cycles"](sc)
ok(sc.cycles.transparent_max_bounces == 32, "…32 with many glass materials")
ok(studio["is_xray"]({"mode": "none", "parts": {"surface": "xray"}}) and not studio["is_xray"]({"mode": "white"}) and not studio["is_xray"](None), "is_xray reads the style's parts")
# the sockets exist where the code expects them: a small real render of the result, CPU
sc.render.resolution_x, sc.render.resolution_y = 160, 90
sc.cycles.device, sc.cycles.samples = "CPU", 8
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; co.location = (9, -20, 6)
import mathutils
co.rotation_euler = (mathutils.Vector((9, 0, 0)) - co.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = os.path.join(OUT, "scene.png"); bpy.ops.render.render(write_still=True)
ok(os.path.getsize(sc.render.filepath) > 500, "it renders in Cycles")
sys.exit(1 if fails else 0)
