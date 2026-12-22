# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender side of «Load…» with a .blend file: its materials as packages for Render Studio.

Run as ``blender -b --factory-startup --disable-autoexec --python import_blend.py -- <file.blend> <out.json>
[<names.json>]`` (``-- lights <file.blend>…`` for its lights). Without names it answers ``{"materials": [names]}``; when there is only one it is taken at once.
With a JSON list of names it takes those: ``{"materials": [...], "taken": [...]}``, each with its package (as
``edit_scene._write_package`` makes it, every picture inside) and what IngeTrazo can show of it (a colour, a
picture). ``{"error": text}`` when the file cannot be read.

The file may be anybody's, so it is never OPENED: opening is what runs the scripts a .blend carries. Its materials
are appended to an empty scene, and what could run later (Python in a driver, a text marked to run on opening) is
taken off before the package is written.
"""
import json
import os
import sys
import tempfile

import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
#: A package bigger than this has its pictures reduced: the drawing carries it, and its settings are read often.
BUDGET = int(os.environ.get("RENDER_STUDIO_IMPORT_BUDGET") or 8 << 20)
#: …to this many pixels on their longer side.
REDUCED = 2048
#: The picture IngeTrazo shows is at most this big.
SHOWN = 2048


def _edit_scene():
    """edit_scene.py as a module, without running its main()."""
    path = os.path.join(HERE, "edit_scene.py")
    with open(path, encoding="utf-8") as fh:
        src = fh.read().rstrip().rsplit("\nmain()", 1)[0]
    ns = {"__name__": "edit_scene", "__file__": path}
    exec(compile(src, path, "exec"), ns)
    return ns


def _all_ids():
    for prop in bpy.data.bl_rna.properties:
        if prop.type == "COLLECTION":
            yield from list(getattr(bpy.data, prop.identifier))


def _empty():
    """Nothing in the file but its scene."""
    keep = {bpy.context.scene, bpy.context.window_manager, *bpy.data.screens, *bpy.data.workspaces, *bpy.data.window_managers}
    bpy.data.batch_remove([i for i in _all_ids() if isinstance(i, bpy.types.ID) and i not in keep])


def names_in(path):
    """The names of the file's surface materials (not the pens of Grease Pencil, which every .blend has)."""
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.materials = list(src.materials)
    names = [m.name for m in dst.materials if m is not None and not m.is_grease_pencil]
    _empty()
    return names


# ---- made safe, and whole ------------------------------------------------------------------------------------

def _no_scripts():
    """Take off what could run code: Python expressions in drivers (the value stays as it is) and texts marked to
    run when a file is opened. Returns how many drivers went."""
    gone = 0
    for item in list(_all_ids()):
        for owner in (item, getattr(item, "node_tree", None), getattr(item, "shape_keys", None)):
            anim = getattr(owner, "animation_data", None)
            for curve in list(anim.drivers) if anim else ():
                if curve.driver.type == "SCRIPTED":
                    anim.drivers.remove(curve)
                    gone += 1
    for text in bpy.data.texts:
        text.use_module = False
    return gone


def _trees(mat):
    """The material's node tree and those of the groups in it."""
    out, todo = [], [mat.node_tree]
    while todo:
        tree = todo.pop()
        if tree is None or tree in out:
            continue
        out.append(tree)
        todo += [n.node_tree for n in tree.nodes if n.type == "GROUP"]
    return out


def _fit_the_model(mat):
    """The names a material gives to things of its own scene, which a drawing does not have: the UV map becomes the
    model's one, and an object it takes its coordinates from is kept as an empty (its place, not its mesh)."""
    for tree in _trees(mat):
        for n in tree.nodes:
            if n.type in ("UVMAP", "NORMAL_MAP", "TANGENT") and getattr(n, "uv_map", ""):
                n.uv_map = ""
            ob = getattr(n, "object", None)
            if n.type == "TEX_COORD" and ob is not None and ob.type != "EMPTY":
                place = bpy.data.objects.new(ob.name + " place", None)
                place.matrix_world = ob.matrix_basis
                n.object = place


def _images(mat):
    out = []
    for tree in _trees(mat):
        for n in tree.nodes:
            img = getattr(n, "image", None)
            if img is not None and img not in out:
                out.append(img)
    return out


def _pack(mat):
    """Every picture of the material inside the .blend. Returns the names of those that cannot be."""
    missing = []
    for img in _images(mat):
        if img.source == "GENERATED":
            continue
        base = os.path.basename(img.filepath.replace("\\", "/")) or img.name
        if not img.packed_files:
            if img.source in ("MOVIE", "SEQUENCE"):
                missing.append(base)
                continue
            try:
                img.pack()
            except RuntimeError:                       # the file is not there
                pass
            if not img.packed_files:
                missing.append(base)
                continue
        if img.source == "FILE":
            img.filepath_raw = "//" + base             # not the folders of the computer it was made on
    return missing


# ---- lighter ---------------------------------------------------------------------------------------------------

def _mean(img):
    import numpy as np
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(-1, img.channels)[:, :3].mean()


def _reduce(img, folder, n):
    """The picture at ``REDUCED`` pixels in a compact file, in the place of the big one. A picture of 16 or 32 bits
    stays so (an EXR: a height in 256 steps would show them)."""
    w, h = img.size
    if img.source != "FILE" or not w or not h:
        return False
    f = min(1.0, REDUCED / max(w, h))
    small = img.copy()
    if f < 1.0:
        small.scale(max(1, round(w * f)), max(1, round(h * f)))
    if img.is_float:
        s = bpy.context.scene.render.image_settings
        s.file_format, s.color_depth, s.exr_codec = "OPEN_EXR", "16", "DWAA"
        s.color_mode = "RGBA" if img.depth in (64, 128) else "RGB"
        path = os.path.join(folder, f"{n}.exr")
        small.save_render(path, scene=bpy.context.scene)
    else:
        jpeg = img.depth <= 24
        small.file_format = "JPEG" if jpeg else "PNG"
        path = os.path.join(folder, f"{n}.jpg" if jpeg else f"{n}.png")
        small.save(filepath=path, quality=92)
    new = bpy.data.images.load(path, check_existing=False)
    if img.colorspace_settings.is_data or not img.is_float:      # (a float one is saved in linear values)
        new.colorspace_settings.name = img.colorspace_settings.name
    new.alpha_mode = img.alpha_mode
    before = _mean(img)
    if (abs(_mean(new) - before) > 0.02 * max(0.1, abs(before))          # it does not say the same: the big one stays
            or os.path.getsize(path) >= sum(p.packed_file.size for p in img.packed_files)):
        bpy.data.images.remove(new)
        bpy.data.images.remove(small)
        return False
    new.pack()
    name = img.name
    img.user_remap(new)
    bpy.data.images.remove(img)
    bpy.data.images.remove(small)
    new.name = name
    new.filepath_raw = "//" + os.path.splitext(name)[0] + os.path.splitext(path)[1]
    return True


# ---- what IngeTrazo shows of it --------------------------------------------------------------------------------

def _upstream(socket, inside=()):
    """The nodes that feed an input, the nearest first, through the groups. ``inside``: the group nodes entered."""
    todo, seen = [(socket, tuple(inside))], set()
    while todo:
        sock, path = todo.pop(0)
        for link in sock.links:
            node, out = link.from_node, link.from_socket
            if (node, out.identifier, path) in seen:
                continue
            seen.add((node, out.identifier, path))
            if node.type == "GROUP" and node.node_tree is not None:
                end = next((n for n in node.node_tree.nodes if n.type == "GROUP_OUTPUT" and n.is_active_output), None)
                todo += [(s, path + (node,)) for s in (end.inputs if end else ()) if s.identifier == out.identifier]
            elif node.type == "GROUP_INPUT" and path:
                todo += [(s, path[:-1]) for s in path[-1].inputs if s.identifier == out.identifier]
            else:
                yield node, path
                todo += [(s, path) for s in node.inputs]


def _output(tree):
    outs = [n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"]
    return next((n for n in outs if n.is_active_output), outs[0] if outs else None)


def _colour_input(mat):
    """(the input the material's colour goes in, the Principled node or None)."""
    out = _output(mat.node_tree)
    first = None
    for node, _path in (_upstream(out.inputs["Surface"]) if out else ()):
        if node.type == "BSDF_PRINCIPLED":
            return node.inputs["Base Color"], node
        if first is None and node.type.startswith("BSDF_") and "Color" in node.inputs:
            first = node.inputs["Color"]
    return first, None


def _srgb(c):
    c = max(0.0, min(1.0, float(c)))
    return round(12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055, 4)


def _source_through_groups(mat, wanted):
    """What feeds an input that may be inside a group, wherever the group takes it from."""
    out = _output(mat.node_tree)
    for node, path in _upstream(out.inputs["Surface"]):
        if wanted.node == node:
            return list(_upstream(wanted, path))
    return []


def _looks(mat, folder):
    """The colour and the picture that stand for the material in IngeTrazo's own view."""
    socket, bsdf = _colour_input(mat)
    colour = list(mat.diffuse_color[:3])
    picture = None
    if socket is not None:
        feeding = _source_through_groups(mat, socket)
        if not feeding:
            colour = list(socket.default_value[:3])
        images = [n.image for n, _p in feeding if n.type == "TEX_IMAGE" and n.image is not None and n.image.size[0]]
        images.sort(key=lambda i: bool(i.colorspace_settings.is_data))      # (a mask can be nearer than the colour)
        ramps = [n for n, _p in feeding if n.type == "VALTORGB"]
        if images:
            picture = images[0]
        elif ramps:
            e = ramps[0].color_ramp.elements
            colour = [sum(x.color[i] for x in e) / len(e) for i in range(3)]
    out = {"color": [_srgb(c) for c in colour], "picture": None, "transmission": 0.0, "alpha": 1.0}
    see_through = False
    if bsdf is not None:
        t = bsdf.inputs.get("Transmission Weight") or bsdf.inputs.get("Transmission")
        if t is not None and not t.is_linked:
            out["transmission"] = float(t.default_value)
        see_through = bsdf.inputs["Alpha"].is_linked
        if not see_through:
            out["alpha"] = float(bsdf.inputs["Alpha"].default_value)
    if picture is not None:
        w, h = picture.size
        small = picture.copy()
        f = min(1.0, SHOWN / max(w, h))
        if f < 1.0:
            small.scale(max(1, round(w * f)), max(1, round(h * f)))
        alpha = see_through and picture.depth in (32, 64, 128)
        small.file_format = "PNG" if alpha else "JPEG"
        path = os.path.join(folder, "picture.png" if alpha else "picture.jpg")
        small.save(filepath=path, quality=92)
        bpy.data.images.remove(small)
        out["picture"], out["ratio"] = path, h / w
    return out


def _wants_uvs(mat):
    """Whether something in the material is laid with the model's texture coordinates."""
    for tree in _trees(mat):
        for n in tree.nodes:
            if n.type in ("UVMAP", "TANGENT") or n.type == "TEX_COORD" and n.outputs["UV"].is_linked:
                return True
            if n.type == "TEX_IMAGE" and not n.inputs["Vector"].is_linked:
                return True
    return False


# ---- taking them -------------------------------------------------------------------------------------------------

def take(edit, path, name, folder):
    """The material ``name`` of the file, as Render Studio keeps it."""
    _empty()
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.materials = [n for n in src.materials if n == name]
    mat = dst.materials[0] if dst.materials else None
    if mat is None:
        raise ValueError(f"no material {name}")
    for item in list(_all_ids()):                      # what the file itself took from another file
        if isinstance(item, bpy.types.ID) and item.library is not None:
            item.make_local()
    if not mat.use_nodes:                              # (before Blender 5: the viewport's colour is the material)
        bsdf = edit["_principled"](mat)
        bsdf.inputs["Base Color"].default_value = (*mat.diffuse_color[:3], 1.0)
        bsdf.inputs["Roughness"].default_value = mat.roughness
        bsdf.inputs["Metallic"].default_value = mat.metallic
    drivers = _no_scripts()
    _fit_the_model(mat)
    missing = _pack(mat)
    item = dict(edit["_numbers"](mat), name=name, missing=missing, drivers=drivers, uvs=_wants_uvs(mat),
                reduced=False, **_looks(mat, folder))
    package = edit["_write_package"](mat)
    if len(package["blend"]) * 3 // 4 > BUDGET:
        done = 0
        for i, img in enumerate(_images(mat)):
            try:
                done += bool(img.packed_files) and _reduce(img, folder, i)
            except Exception as exc:  # noqa: BLE001 - this one stays big
                print("not reduced:", img.name, exc)
        if done:
            item["reduced"] = True
            package = edit["_write_package"](mat)
    item["package"] = package
    return item


# ---- lights --------------------------------------------------------------------------------------------------------

def lights_in(path):
    """The names of the file's lights."""
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.objects = list(src.objects)
    names = [o.name for o in dst.objects if o is not None and o.type == "LIGHT"]
    _empty()
    return names


def _ies_inside(light):
    """The photometric profiles of its nodes in the .blend itself. Returns those that are not there."""
    missing = []
    for tree in _trees(light):
        for n in tree.nodes:
            if n.type != "TEX_IES" or n.mode != "EXTERNAL" or not n.filepath:
                continue
            path = bpy.path.abspath(n.filepath)
            if os.path.isfile(path):
                n.filepath = ""
                n.mode = "INTERNAL"                    # (changing it lets go of the text: first)
                n.ies = bpy.data.texts.load(path, internal=True)
            else:
                missing.append(os.path.basename(n.filepath.replace("\\", "/")))
    return missing


def take_light(edit, path, name, _folder):
    """The light ``name`` of the file as ``edit_scene.read_lights`` tells one: its numbers, where it is in the file,
    and the light itself when it has something Render Studio's own have not (nodes, say)."""
    _empty()
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n == name]
    ob = dst.objects[0] if dst.objects else None
    if ob is None:
        raise ValueError(f"no light {name}")
    for item in list(_all_ids()):
        if isinstance(item, bpy.types.ID) and item.library is not None:
            item.make_local()
    lamp = ob.data
    if lamp.library_weak_reference is None and lamp.users > 1:
        lamp = ob.data = lamp.copy()
    _no_scripts()
    for thing in (ob, lamp):                           # marks of a scene Render Studio made: here it is just a light
        for key in [k for k in thing.keys() if k.startswith("rs_")]:
            del thing[key]
    if lamp.node_tree is not None:
        _fit_the_model(lamp)
        missing = _pack(lamp) + _ies_inside(lamp)
    else:
        missing = []
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()                    # its place counts its parents
    world = ob.matrix_world.copy()
    ob.parent = None
    ob.constraints.clear()
    ob.animation_data_clear()
    ob.hide_render = False
    size = world.to_scale()
    if lamp.type == "AREA":                            # a scaled lamp is a bigger lamp
        if lamp.shape in ("SQUARE", "DISK") and abs(size.x - size.y) > 1e-4 * max(size):
            lamp.size_y = lamp.size
            lamp.shape = "RECTANGLE" if lamp.shape == "SQUARE" else "ELLIPSE"
        lamp.size, lamp.size_y = lamp.size * abs(size.x), lamp.size_y * abs(size.y)
    place, turn, _s = world.decompose()
    ob.matrix_world = Matrix.LocRotScale(place, turn, None)
    if ob.name.startswith("IngeTrazo "):
        ob.name = ob.name[len("IngeTrazo "):]
    bpy.context.view_layer.update()
    item = next(i for i in edit["read_lights"]() if i["name"] == ob.name)
    return dict(item, name=name, missing=missing)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    lights = argv[0] == "lights"                       # «lights» first: the file's lights, not its materials
    if lights:
        argv = argv[1:]
    path, out = argv[0], argv[1]
    answer = {}
    try:
        names = lights_in(path) if lights else names_in(path)
        answer["lights" if lights else "materials"] = names
        wanted = names if len(names) == 1 else []
        if len(argv) > 2:
            with open(argv[2], encoding="utf-8") as fh:
                wanted = [n for n in json.load(fh) if n in names]
        if wanted:
            edit = _edit_scene()
            answer["taken"], answer["failed"] = [], []
            for name in wanted:
                try:
                    folder = tempfile.mkdtemp(prefix="material-", dir=os.path.dirname(os.path.abspath(out)))
                    answer["taken"].append((take_light if lights else take)(edit, path, name, folder))
                except Exception:  # noqa: BLE001 - the others are still taken
                    import traceback
                    print(traceback.format_exc())
                    answer["failed"].append(name)
    except Exception as exc:  # noqa: BLE001 - not a .blend, or of a newer Blender: said where it was asked
        answer = {"error": str(exc).strip()}
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(answer, fh)


main()
