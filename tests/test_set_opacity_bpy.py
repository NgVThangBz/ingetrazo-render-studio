"""Which opacity map reaches the material in the render, with the `bpy` module: a texture set's, none, or the editor's own.
Skipped without `bpy`. argv: [render-studio repo]; INGETRAZO_RENDER_SCENE: IngeTrazo's render_scene.py"""
import os, shutil, sys, tempfile
try:
    import bpy
except ImportError:
    print("SKIP bpy is not installed"); sys.exit(0)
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
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

def picture(name):
    img = bpy.data.images.new(name, 8, 8)
    img.filepath_raw = os.path.join(work, name); img.file_format = "PNG"; img.save()
    return img
colour, own = picture("colour.png"), picture("own.png")
maps = {k: picture(k + ".png").filepath_raw for k in ("opacity", "normal", "roughness", "ao")}

def build(spec, **extra):
    """The images that end up feeding Alpha and Roughness."""
    mat = bpy.data.materials.new("M"); mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    tex = nodes.new("ShaderNodeTexImage"); tex.image = colour
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mesh = bpy.data.meshes.new("m"); mesh.materials.append(mat)
    ob = bpy.data.objects.new("o", mesh); bpy.context.scene.collection.objects.link(ob)
    specs = {mat.name: {"type": "generic", "roughness": 0.3, **spec}}
    ns["apply_material_specs"](specs, with_sets={mat.name})
    ns["apply_texture_sets"]({mat.name: {**maps, **extra}}, specs)
    def feeds(sock):
        todo, out = [l.from_node for l in sock.links], set()
        while todo:
            n = todo.pop()
            if n.type == "TEX_IMAGE":
                out.add(n.image.name)
            todo += [l.from_node for i in n.inputs for l in i.links]
        return out
    got = (feeds(bsdf.inputs["Alpha"]), feeds(bsdf.inputs["Roughness"]), feeds(bsdf.inputs["Normal"]),
           feeds(bsdf.inputs["Base Color"]), round(bsdf.inputs["Roughness"].default_value, 3))
    bpy.data.objects.remove(ob); bpy.data.materials.remove(mat)
    return got

src = lambda key, s, **kw: {"maps": {key: {"source": s, **kw}}}
ok(build({})[0] == {"opacity.png"}, "a set's opacity map is used by itself (a fence)")
ok(build(src("opacity", "none"))[0] == set(), "«No map»: the material is opaque")
a = build({}, opacity_unused=True)
ok(a[0] == set() and a[2] == {"normal.png"}, "a solid surface: opaque, with its relief")
ok(build(src("opacity", "set"), opacity_unused=True)[0] == {"opacity.png"}, "…unless its map is asked for")
ok(build(src("opacity", "file", path=own.filepath_raw))[0] == {"own.png"}, "a picture of one's own replaces the set's")
r = build(src("roughness", "none"))
ok(r[1] == set() and r[4] == 0.3, "roughness without its map: the slider's value")
ok("ao.png" in build({})[3], "the set's ambient occlusion darkens the colour")
ok(build(src("ao", "none"))[3] == {"colour.png"}, "…unless it is taken away")
b = build({**src("bump", "none"), "bump": 0.5})
ok(b[2] == set() and b[0] == {"opacity.png"}, "relief without a map: smooth, the other maps stay")
ok(build({"bump": 0.5}, normal="")[2] == set(), "(a set with no normal map has none to start)")
ok(build(src("bump", "none"), normal="", displacement=maps["normal"])[2] == set(), "…the set's displacement is left out too")
grey, blue = own.filepath_raw, picture("blue.png").filepath_raw
both = {"displacement": picture("displacement.png").filepath_raw}
relief = lambda spec, **extra: build(spec, **extra)[2]
def kept(bump, normal=None, **more):
    return {"bump": 0.5, "maps": {k: v for k, v in (("bump", bump), ("normal", normal)) if v}, **more}
ok(relief({}, **both) == {"normal.png"}, "a set with normals and displacement: the normals by themselves")
ok(relief(kept({"source": "set"}), **both) == {"normal.png", "displacement.png"}, "…and the displacement on top when asked for")
ok(relief(kept({"source": "set"}, {"source": "none"}), **both) == {"displacement.png"}, "…or alone")
ok(relief(kept(None, {"source": "none"}), **both) == set(), "no normals and no displacement: smooth")
ok(relief(kept(None, {"source": "file", "path": blue}), **both) == {"blue.png"}, "normals of one's own replace the set's")
ok(relief(kept({"source": "set"}, {"source": "file", "path": blue}), **both) == {"blue.png", "displacement.png"}, "…under the set's displacement")
ok(relief(kept({"source": "file", "path": grey}, {"source": "file", "path": blue})) == {"own.png", "blue.png"}, "both of one's own")
ok(relief(kept(None, {"source": "file", "path": blue}), normal="", **both) == {"blue.png", "displacement.png"},
   "a set with only a displacement, and normals of one's own")
ok(relief(kept({"source": "file", "path": grey, "alone": True}), normal="", **both) == {"own.png"}, "heights of one's own replace the set's")
# as they were kept before the two were apart
ok(relief(kept({"source": "normal", "path": blue})) == {"blue.png"}, "earlier: a normal map chosen as the relief")
ok(relief(kept({"source": "file", "path": grey})) == {"normal.png", "own.png"}, "earlier: heights on top of the set's normals")
ok(relief(kept({"source": "file", "path": grey}), normal="", **both) == {"own.png", "displacement.png"}, "earlier: on top of its displacement too")
ok("normal.png" in relief(kept({"source": "grain"})), "a grain goes on top of the set's")
print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)
