"""Shared by the sky Blender tests: loads studio_scene as a module and builds a tiny scene (a sea plane and a camera looking at the horizon)."""
import math, os, shutil, sys
import bpy
from mathutils import Vector


def load_studio(repo, render_scene, out):
    os.makedirs(out, exist_ok=True)
    shutil.copyfile(render_scene, os.path.join(out, "render_scene.py"))
    src = open(os.path.join(repo, "render_studio", "blender", "studio_scene.py"), encoding="utf-8").read()
    src = src.rstrip().rsplit("\nmain()", 1)[0]
    ns = {"__name__": "studio_scene", "__file__": os.path.join(out, "studio_scene.py")}
    exec(compile(src, "studio_scene.py", "exec"), ns)
    return ns


def sea_scene(width=640, height=360, samples=24, pitch_deg=12.0, sea=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.device = "CPU"
    sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 24
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (0, -30, 2.0)
    cam.rotation_euler = (math.radians(90 + pitch_deg), 0, 0)
    if sea:
        bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
        plane = bpy.context.object
        mat = bpy.data.materials.new("sea")
        mat.use_nodes = True
        bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (0.01, 0.03, 0.05, 1)
        bs.inputs["Roughness"].default_value = 0.03
        plane.data.materials.append(mat)
    return sc


def render(sc, path):
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path
