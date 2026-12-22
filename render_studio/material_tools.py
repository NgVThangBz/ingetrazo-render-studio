# SPDX-License-Identifier: GPL-3.0-or-later
"""Make, copy and apply materials from the material editor, with IngeTrazo's own commands.

A material is an entry of the document's registry (``scene.materials``: a colour or a picture, a
translucency, a finish) that faces and objects wear by name; Render Studio keeps its render settings for
it (the editor's ``materials`` data). Each function here is ONE undo step: the registry entry, the paint on
the selection and the settings travel in one compound command, as the Paint tool does for one click.
"""
from __future__ import annotations

import base64
import copy
import json
import re

from core.group import Group
from core.history import (Command, CompoundCommand, SetFaceColorCommand, SetFaceMaterialTagCommand,
                          SetFaceOpacityCommand, SetFaceTextureCommand, SetGroupMaterialCommand)
from core.materials import Material
from core.mesh import Face

from . import studio_data


def unique_name(scene, base, specs=None) -> str:
    """``base``, or ``base (2)``, ``base (3)``… the first that no material of the document or of the
    editor's settings has."""
    base = (base or "").strip() or "Material"
    taken = set(getattr(scene, "materials", None) or {}) | set(specs or {})
    if base not in taken:
        return base
    n = 2
    while f"{base} ({n})" in taken:
        n += 1
    return f"{base} ({n})"


def _specs(app) -> dict:
    return dict((app.document_data({}) or {}).get("materials") or {})


def _spec_command(app, name, spec):
    """The command that stores ``spec`` as the settings of ``name`` (None where IngeTrazo has no such
    command: the caller writes it after)."""
    data = dict(app.document_data({}) or {})
    mats = dict(data.get("materials") or {})
    mats[name] = copy.deepcopy(spec)
    data["materials"] = mats
    cls = getattr(studio_data, "StudioDataCommand", None)
    return cls(app.key, data) if cls is not None and hasattr(app, "key") else None


def selection_count(scene) -> int:
    """How many faces and objects are selected (what applying would paint)."""
    return sum(1 for e in scene.selection if isinstance(e, (Face, Group)))


def paint_commands(scene, mat) -> tuple:
    """``(commands, count)`` that paint what is selected (faces, objects as a whole) with ``mat``, the
    way the Paint tool does."""
    faces = [e for e in scene.selection if isinstance(e, Face)]
    groups = [e for e in scene.selection if isinstance(e, Group)]
    cmds = []
    if faces:
        if mat.texture:
            cmds.append(SetFaceTextureCommand(faces, dict(mat.texture)))
        else:
            cmds += [SetFaceColorCommand(faces, tuple(mat.color or (0.8, 0.8, 0.8))),
                     SetFaceTextureCommand(faces, None)]
        cmds += [SetFaceOpacityCommand(faces, mat.opacity), SetFaceMaterialTagCommand(faces, mat.name, mat)]
    for g in groups:
        cmds.append(SetGroupMaterialCommand(g, mat.face_attrs()))
    return cmds, len(faces) + len(groups)


class DeleteMaterialCommand(Command):
    """Take an unused material out of the document's registry (undo puts it back as it was)."""

    def __init__(self, name) -> None:
        self.name = name
        self._old = None

    def do(self, scene) -> None:
        self._old = scene.materials.pop(self.name, None)
        scene.version += 1

    def undo(self, scene) -> None:
        if self._old is not None:
            scene.materials[self.name] = self._old
        scene.version += 1


def delete_material(app, name) -> bool:
    """Remove the material ``name`` from the document, one undo step. Only one that no face or object wears
    (it would leave them with a name that has no material); returns False when it is used or not there."""
    from . import materials as M
    scene = app.scene
    if name not in (getattr(scene, "materials", None) or {}):
        return False
    if M.used_materials(scene).get(name, 0):
        return False
    _run(app, [DeleteMaterialCommand(name)], name, None)
    return True


def _run(app, cmds, name, spec):
    vp = app.viewport
    spec_cmd = _spec_command(app, name, spec) if spec else None
    if spec_cmd is not None:
        cmds = cmds + [spec_cmd]
    vp.history.execute(cmds[0] if len(cmds) == 1 else CompoundCommand(cmds))
    if spec and spec_cmd is None:                    # an IngeTrazo without the command: its own step
        data = dict(app.document_data({}) or {})
        mats = dict(data.get("materials") or {})
        mats[name] = copy.deepcopy(spec)
        data["materials"] = mats
        app.set_document_data(data)
    notify = getattr(vp, "notify_scene_changed", None)
    if callable(notify):
        notify()
    vp.update()


def create_material(app, name, *, color=None, texture=None, opacity=None, apply=True, spec=None, finish=None):
    """A new material in the document, one undo step; painted on the selection when ``apply``.
    ``texture``: ``{"path", "sw", "sh"}`` (a picture), else ``color`` (RGB floats). Returns
    ``(final name, how many faces and objects it was painted on)``."""
    scene = app.scene
    name = unique_name(scene, name, _specs(app))
    mat = Material(name, color=None if texture else tuple(color or (0.8, 0.8, 0.8)),
                   texture=dict(texture) if texture else None, opacity=opacity, finish=finish)
    cmds = [SetFaceMaterialTagCommand([], name, mat)]        # an empty stamp only registers it
    painted = 0
    if apply:
        more, painted = paint_commands(scene, mat)
        cmds += more
    _run(app, cmds, name, spec)
    return name, painted


def duplicate_material(app, name, *, apply=False):
    """A copy of the material ``name`` (its colour or picture, translucency, finish and Render Studio
    settings) under a name of its own: ``name (2)``. One undo step; painted on the selection when
    ``apply``. Returns ``(new name, painted)`` or ``(None, 0)`` when the document has no such material."""
    scene = app.scene
    src = (getattr(scene, "materials", None) or {}).get(name)
    if src is None:
        return None, 0
    specs = _specs(app)
    new = unique_name(scene, name, specs)
    mat = Material(new, color=src.color, texture=copy.deepcopy(src.texture), opacity=src.opacity,
                   finish=getattr(src, "finish", None))
    cmds = [SetFaceMaterialTagCommand([], new, mat)]
    painted = 0
    if apply:
        more, painted = paint_commands(scene, mat)
        cmds += more
    spec = json.loads(json.dumps(specs[name])) if specs.get(name) else None
    _run(app, cmds, new, spec)
    return new, painted


def apply_to_selection(app, name):
    """Paint what is selected with the material ``name``, one undo step. Returns the count, or None
    when the document has no such material."""
    mat = (getattr(app.scene, "materials", None) or {}).get(name)
    if mat is None:
        return None
    cmds, painted = paint_commands(app.scene, mat)
    if cmds:
        _run(app, cmds, name, None)
    return painted


def _context(scene):
    """The faces and the groups or components of the current editing context (inside an open group, that
    group's): what IngeTrazo's own Select ▸ All with Same Material looks at."""
    ctx = getattr(scene, "edit_group", None)
    groups = getattr(scene, "groups", None) if ctx is None else getattr(ctx, "children", None)
    return list(getattr(scene, "faces", None) or ()), list(groups or ())


def _own_paint(entity):
    """The material a face, or a group or component painted whole, wears by name (None: unnamed)."""
    from .materials import _paint_name
    return ((_paint_name(entity) if isinstance(entity, Group) else None)
            or (getattr(entity, "attrs", None) or {}).get("mat"))


def _holds(group, name) -> bool:
    """True when something inside ``group`` (at any depth: a face, a group or component painted whole)
    wears the material ``name``. A mesh not built yet is read from the document."""
    from core.group import iter_placements
    try:
        from core.mesh import face_attrs
    except ImportError:                              # an older IngeTrazo: the built faces only
        def face_attrs(mesh):
            return (f.attrs for f in mesh.faces)
    for p, _m in iter_placements(group):
        if p is not group and _own_paint(p) == name:
            return True
        mesh = getattr(p, "mesh", None)
        if mesh is None:
            continue
        try:
            if any((a or {}).get("mat") == name for a in face_attrs(mesh)):
                return True
        except Exception:  # noqa: BLE001 - a mesh that cannot be read that way
            if any((getattr(f, "attrs", None) or {}).get("mat") == name for f in getattr(mesh, "faces", ()) or ()):
                return True
    return False


def with_material(scene, name) -> tuple:
    """``(wearers, holders)`` in the current editing context: the faces, groups and components that wear
    the material ``name`` themselves, and the groups and components that wear it only somewhere inside.
    What cannot be selected (hidden, locked, on a hidden or locked layer) is left out."""
    can = getattr(scene, "entity_selectable", None)

    def free(e):
        try:
            return can(e) if callable(can) else True
        except Exception:  # noqa: BLE001 - when in doubt, it can be selected
            return True

    faces, groups = _context(scene)
    wearers = [f for f in faces if (getattr(f, "attrs", None) or {}).get("mat") == name and free(f)]
    holders = []
    for g in groups:
        if not free(g):
            continue
        if _own_paint(g) == name:
            wearers.append(g)
        elif _holds(g, name):
            holders.append(g)
    return wearers, holders


def select_with_material(app, name) -> tuple:
    """Select everything in the current editing context that wears the material ``name`` (the selection is
    replaced). When nothing there wears it itself but some groups or components hold it inside, those are
    selected instead. Returns ``(wearers, holders)`` counts; ``(0, 0)`` leaves the selection as it was."""
    scene = app.scene
    wearers, holders = with_material(scene, name)
    picked = wearers or holders
    if not picked:
        return 0, len(holders)
    select = getattr(scene, "select", None)
    if callable(select):
        select(picked)
    else:                                            # an IngeTrazo without Scene.select
        scene.selection.clear()
        scene.selection.update(picked)
    vp = getattr(app, "viewport", None)
    for call in ("notify_scene_changed", "update"):
        fn = getattr(vp, call, None)
        if callable(fn):
            fn()
    return len(wearers), len(holders)


def can_rename() -> bool:
    """True when this IngeTrazo can rename a material (its own command, which repaints every face)."""
    try:
        from core.history import RenameMaterialCommand  # noqa: F401
    except ImportError:
        return False
    return True


def rename_material(app, name, new) -> str | None:
    """Rename the material ``name`` to ``new`` everywhere it is worn, its Render Studio settings with it:
    one undo step. Returns the new name, or None when it cannot be done (no such material, an empty name or
    one already taken, or an IngeTrazo without the command)."""
    scene = app.scene
    new = (new or "").strip()
    mats = getattr(scene, "materials", None) or {}
    specs = _specs(app)
    if name not in mats or not new or new == name or new in mats or new in specs or not can_rename():
        return None
    from core.history import RenameMaterialCommand
    cmds = [RenameMaterialCommand(name, new)]
    data = None
    if name in specs:
        data = dict(app.document_data({}) or {})
        moved = dict(data.get("materials") or {})
        moved[new] = moved.pop(name)
        data["materials"] = moved
        cls = getattr(studio_data, "StudioDataCommand", None)
        if cls is not None and hasattr(app, "key"):
            cmds.insert(0, cls(app.key, data))      # first: the rename's own bump stays a change of the model
            data = None
    vp = app.viewport
    vp.history.execute(cmds[0] if len(cmds) == 1 else CompoundCommand(cmds))
    if data is not None:                             # an IngeTrazo without the command: its own step
        app.set_document_data(data)
    notify = getattr(vp, "notify_scene_changed", None)
    if callable(notify):
        notify()
    vp.update()
    return new


def arm_paint_bucket(app, name):
    """Make ``name`` the Paint tool's material and pick the tool: the next click on a face or an
    object paints it. Returns True, or False when there is no such material or no Paint tool."""
    mat = (getattr(app.scene, "materials", None) or {}).get(name)
    win = getattr(app, "window", None)
    if mat is None or win is None or not hasattr(win, "_activate_tool"):
        return False
    from tools.paint import PaintTool
    PaintTool.current_is_default = False
    PaintTool.current_texture_plane = None
    if mat.texture:
        PaintTool.current_texture = dict(mat.texture)
    else:
        PaintTool.current_texture = None
        PaintTool.current_color = tuple(mat.color or (1.0, 1.0, 1.0))
    PaintTool.current_opacity = mat.opacity
    PaintTool.current_material = mat
    win._activate_tool("paint")
    sync = getattr(getattr(getattr(win, "tray", None), "materials", None), "sync_from_paint", None)
    if callable(sync):
        sync()
    return True


# ---- a material in a file of its own -------------------------------------------------------------------
#
# IngeTrazo's own material file is the ``.igmat`` (a ZIP: ``material.json`` and ``textures/``). Render Studio's
# settings for the material travel in that same file, under the material's ``"render_studio"`` key, with the
# pictures of its maps in ``rs-maps/``. IngeTrazo reads past them (it takes only the keys it knows), so the file
# is also an ordinary material file for the palette's Import… and *My materials*. An IngeTrazo without
# ``formats.igmat`` writes the older ``.rsmat`` (JSON and a folder of pictures); every build still reads it, and
# the ``.skm`` material files IngeTrazo can import are read too (their colour or picture, no settings).

FILE_FORMAT = "render-studio-material"          # the older .rsmat
LEGACY_EXTENSION = ".rsmat"
IGMAT = ".igmat"
SKM = ".skm"
SETTINGS_KEY = "render_studio"
MAPS_DIR = "rs-maps/"
PACKAGE = "rs-blender/material.blend"          # a material made in Blender, when it is big
_PACKAGE_INLINE = 1 << 20                       # …smaller than this it stays in material.json, as it always has
_EPOCH = (1980, 1, 1, 0, 0, 0)                  # fixed ZIP times: the same material gives the same bytes
_MAX_DOC = 8 << 20
_MAX_MAP = 256 << 20


def _igmat():
    """IngeTrazo's ``formats.igmat``, or None in a build that does not have it yet."""
    try:
        from formats import igmat
        return igmat
    except ImportError:
        return None


def extension() -> str:
    """The extension a saved material gets: ``.igmat``, or ``.rsmat`` in a build without material files."""
    return IGMAT if _igmat() is not None else LEGACY_EXTENSION


def save_filter() -> str:
    return ("IngeTrazo material (*.igmat)" if _igmat() is not None
            else f"Render Studio material (*{LEGACY_EXTENSION})")


def open_filter() -> str:
    """What «Load…» opens. The ``.blend`` is read by Blender (``blend_import``), the others here."""
    if _igmat() is None:
        return ";;".join((f"Material files (*{LEGACY_EXTENSION} *.blend)", f"Render Studio material (*{LEGACY_EXTENSION})",
                          "Blender (*.blend)"))
    return ";;".join(("Material files (*.igmat *.skm *.rsmat *.blend)", "IngeTrazo material (*.igmat)",
                      "SKM material (*.skm)", f"Render Studio material (*{LEGACY_EXTENSION})", "Blender (*.blend)"))


def _file_refs(spec) -> list:
    """The image files a material's Render Studio settings point to: ``[(holder dict, key)]``."""
    refs = []
    for m in ((spec or {}).get("maps") or {}).values():
        if isinstance(m, dict) and m.get("path"):
            refs.append((m, "path"))
    return refs


def _write_zip(path, entries) -> None:
    """``entries`` (``[(member, bytes, compress_type)]``) as the ZIP ``path``, atomically."""
    import os
    import zipfile
    from pathlib import Path
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with zipfile.ZipFile(tmp, "w") as zf:
        for member, data, ctype in entries:
            info = zipfile.ZipInfo(member, date_time=_EPOCH)
            info.compress_type = ctype
            zf.writestr(info, data)
    os.replace(tmp, path)


def _add_settings(path, spec) -> None:
    """Put the Render Studio settings ``spec`` (its map pictures copied in) into the ``.igmat`` ``path``, as
    those of the one material it holds."""
    import zipfile
    from pathlib import Path
    maps = {}
    for i, (holder, key) in enumerate(_file_refs(spec)):
        src = Path(str(holder[key]))
        if src.is_file():
            member = f"{MAPS_DIR}map-{i + 1}{src.suffix.lower()}"
            maps[member] = src.read_bytes()
            holder[key] = member
    package = spec.get("blender")
    if isinstance(package, dict) and len(package.get("blend") or "") > _PACKAGE_INLINE:
        # with its pictures inside: it would make material.json bigger than what IngeTrazo reads
        maps[PACKAGE] = base64.b64decode(package["blend"])
        package["blend"], package["file"] = "", PACKAGE
    entries = []
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            data = zf.read(info)
            if info.filename == "material.json":
                payload = json.loads(data.decode("utf-8"))
                payload["materials"][0][SETTINGS_KEY] = spec
                data = json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")
            entries.append((info.filename, data, info.compress_type))
    entries += [(member, maps[member], zipfile.ZIP_STORED) for member in sorted(maps)]
    _write_zip(path, entries)


def _copy_beside(src, folder, stem, used):
    """Copy the image ``src`` into ``folder`` and return the file name it has there ('' when it cannot be)."""
    from pathlib import Path
    import shutil
    src = Path(str(src))
    if not src.is_file():
        return ""
    name = f"{stem}{src.suffix.lower()}"
    n = 2
    while name in used:
        name = f"{stem}-{n}{src.suffix.lower()}"
        n += 1
    used.add(name)
    shutil.copyfile(src, Path(folder) / name)
    return name


def _save_rsmat(app, name, path) -> str:
    """The older file, for an IngeTrazo without ``.igmat``: JSON, its pictures copied beside it in a folder of
    the same name so the file can be moved, shared and loaded in another drawing."""
    from pathlib import Path
    mat = app.scene.materials[name]
    path = Path(path)
    if path.suffix.lower() != LEGACY_EXTENSION:
        path = path.with_suffix(LEGACY_EXTENSION)
    path.parent.mkdir(parents=True, exist_ok=True)
    pics = path.with_suffix("")                      # <file>/ : the pictures
    used: set = set()
    spec = json.loads(json.dumps(_specs(app).get(name) or {}))
    data = {"format": FILE_FORMAT, "version": 1, "name": name, "opacity": mat.opacity,
            "finish": getattr(mat, "finish", None)}
    if mat.color is not None:
        data["color"] = [float(c) for c in mat.color[:3]]
    texture = copy.deepcopy(mat.texture) if mat.texture else None

    def keep(src, stem):
        if not Path(str(src)).is_file():
            return ""
        pics.mkdir(exist_ok=True)
        got = _copy_beside(src, pics, stem, used)
        return f"{pics.name}/{got}" if got else ""
    if texture and texture.get("path"):
        rel = keep(texture["path"], "picture")
        if rel:
            texture["path"] = rel
        data["texture"] = texture
    for i, (holder, key) in enumerate(_file_refs(spec)):
        rel = keep(holder[key], f"map-{i + 1}")
        if rel:
            holder[key] = rel
    if spec:
        data["settings"] = spec
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(path)


def save_material(app, name, path) -> str:
    """Write the material ``name`` (its colour or picture, translucency, finish and Render Studio settings) to
    ``path`` as an ``.igmat``, a single file with its pictures inside so it can be moved, shared and loaded in
    another drawing or opened by IngeTrazo itself. Returns the file written, or '' when the document has no
    such material."""
    from pathlib import Path
    mat = (getattr(app.scene, "materials", None) or {}).get(name)
    if mat is None:
        return ""
    igmat = _igmat()
    if igmat is None:
        return _save_rsmat(app, name, path)
    path = Path(path)
    if path.suffix.lower() != IGMAT:
        path = path.with_suffix(IGMAT)
    path.parent.mkdir(parents=True, exist_ok=True)
    igmat.save_materials(path, [mat])
    spec = json.loads(json.dumps(_specs(app).get(name) or {}))
    if spec:
        _add_settings(path, spec)
    return str(path)


def read_material(path) -> dict | None:
    """The older ``.rsmat`` file ``path`` as a dict with its pictures' paths made absolute; None when it is not
    one."""
    from pathlib import Path
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("format") != FILE_FORMAT:
        return None

    def absolute(p):
        p = Path(str(p))
        return str(p if p.is_absolute() else (path.parent / p))
    if isinstance(data.get("texture"), dict) and data["texture"].get("path"):
        data["texture"]["path"] = absolute(data["texture"]["path"])
    for holder, key in _file_refs(data.get("settings")):
        holder[key] = absolute(holder[key])
    return data


def _read_settings(path) -> dict:
    """The Render Studio settings kept in the ``.igmat`` ``path``, ``{material name: settings}``, their map
    pictures taken out into IngeTrazo's texture cache (a picture the file lost keeps its path, which finds
    nothing)."""
    import zipfile
    from core.texture import cache_image
    out: dict = {}
    with zipfile.ZipFile(path) as zf:
        try:
            info = zf.getinfo("material.json")
            if info.file_size > _MAX_DOC:
                return out
            payload = json.loads(zf.read(info).decode("utf-8"))
        except (KeyError, ValueError):
            return out
        raws = payload.get("materials") if isinstance(payload, dict) else None
        for raw in raws if isinstance(raws, list) else []:
            if not isinstance(raw, dict) or not isinstance(raw.get("name"), str):
                continue
            spec = raw.get(SETTINGS_KEY)
            if not isinstance(spec, dict) or not spec:
                continue
            for holder, key in _file_refs(spec):
                member = str(holder[key])
                if not member.startswith(MAPS_DIR):
                    continue
                try:
                    if zf.getinfo(member).file_size > _MAX_MAP:
                        continue
                    holder[key] = str(cache_image(zf.read(member), member.rsplit("/", 1)[-1], "embedded"))
                except (KeyError, OSError):
                    pass
            package = spec.get("blender")
            if isinstance(package, dict) and package.pop("file", None) == PACKAGE:
                try:
                    if zf.getinfo(PACKAGE).file_size <= _MAX_MAP:
                        package["blend"] = base64.b64encode(zf.read(PACKAGE)).decode("ascii")
                except (KeyError, OSError):
                    pass
                if not package.get("blend"):
                    spec.pop("blender")                    # lost: the editor's settings are what is left
            out.setdefault(raw["name"].strip(), spec)
    return out


def read_materials(path) -> list | None:
    """The materials in the file ``path`` (``.igmat``, ``.skm`` or the older ``.rsmat``) as
    ``[(Material, Render Studio settings or None)]``; None when it is not a material file this build reads."""
    import zipfile
    from pathlib import Path
    path = Path(path)
    ext = path.suffix.lower()
    try:
        if ext == LEGACY_EXTENSION:
            data = read_material(path)
            if data is None:
                return None
            color = data.get("color")
            mat = Material((data.get("name") or "Material"), color=tuple(color) if color else None,
                           texture=data.get("texture") or None, opacity=data.get("opacity"),
                           finish=data.get("finish") or None)
            return [(mat, data.get("settings") or None)]
        if ext == IGMAT:
            igmat = _igmat()
            if igmat is None:
                return None
            mats = igmat.load_materials(path)
            settings = _read_settings(path)
            return [(m, settings.get(m.name)) for m in mats]
        if ext == SKM:
            try:
                from formats.skm import load_skm
            except ImportError:
                return None
            return [(m, None) for m in load_skm(path)]
    except (OSError, ValueError, zipfile.BadZipFile):      # MaterialFileError and SkmError are ValueErrors
        return None
    return None


def _restamp_keeping_place(name, mat):
    """IngeTrazo's restamp (``name`` → ``mat`` everywhere, one undo step), except that a face whose picture is the
    same file as ``mat``'s keeps its own texture: its place in the picture (an imported face's ``uvw``, as in a
    model whose one picture holds all its materials) would otherwise become the material's plain tiling. A face
    that gets ANOTHER picture takes the material's tiling: the old place belongs to the old picture."""
    from core.history import RestampMaterialCommand

    class RestampKeepingPlace(RestampMaterialCommand):
        def do(self, scene) -> None:
            super().do(scene)
            new = (self._new.texture or {}).get("path") if isinstance(self._new.texture, dict) else None
            if not new:
                return
            for f, old in self._old_faces or []:
                tex = old.get("texture")
                if isinstance(tex, dict) and tex.get("path") == new:
                    f.attrs["texture"] = dict(tex)

    return RestampKeepingPlace(name, mat)


def _replace_by(app, name, mat, spec=None) -> int | None:
    """Every face, group, component and edge that wears ``name`` wears ``mat`` instead (the whole model, nested
    ones included), and ``name`` leaves the document: one undo step, which gives it all back. ``mat`` is a
    material of the document, or a new one that this step brings in with its Render Studio settings ``spec``.
    Returns how many wore it, or None when there is no such material."""
    from core.history import RestampMaterialCommand
    from . import materials as M
    scene = app.scene
    if name not in (getattr(scene, "materials", None) or {}) or mat is None or mat.name == name:
        return None
    worn = M.used_materials(scene).get(name, 0)
    cmds = [_restamp_keeping_place(name, mat)]
    if spec:
        spec_cmd = _spec_command(app, mat.name, spec)
        if spec_cmd is not None:
            cmds.insert(0, spec_cmd)              # first: the restamp's own bump stays a change of the model
            spec = None
    _run(app, cmds, mat.name, spec)
    return worn


def replace_material(app, name, by) -> int | None:
    """Replace the material ``name`` by the document's material ``by`` everywhere (see :func:`_replace_by`)."""
    mat = (getattr(app.scene, "materials", None) or {}).get(by)
    return _replace_by(app, name, mat) if mat is not None else None


def replace_from_file(app, name, path) -> tuple:
    """Replace the material ``name`` everywhere by the first material of the file ``path``, brought in under a
    name of its own with its settings: one undo step. Returns ``(new name, how many wore it)``, ``(None, 0)``
    when it is not a material file or there is no such material."""
    return replace_by_first(app, name, read_materials(path))


def replace_by_first(app, name, found) -> tuple:
    """:func:`replace_from_file` with the file already read (``found``, as :func:`read_materials` gives it)."""
    if not found or name not in (getattr(app.scene, "materials", None) or {}):
        return None, 0
    src, spec = found[0]
    new = unique_name(app.scene, src.name or "Material", _specs(app))
    mat = Material(new, color=src.color, texture=copy.deepcopy(src.texture), opacity=src.opacity,
                   finish=getattr(src, "finish", None))
    worn = _replace_by(app, name, mat, spec)
    return (new, worn) if worn is not None else (None, 0)


# -- duplicates and where a material is used ---------------------------------------------------------------
_SUFFIX = re.compile(r"(?:\s*\(\d+\)|\s*#\d+|\.\d{3})$")


def base_name(name) -> str:
    """The name without the number a copy gets at its end («Oak (2)», «Oak#1», «Oak.001» are all «oak»), in lower
    case: copies of one material share it. A plain number is part of the name («Concrete 25», «Chair · 3», the
    parts of one picture that the furniture imports number): those are not copies."""
    out = (name or "").strip()
    while True:
        cut = _SUFFIX.sub("", out).strip()
        if cut == out or not cut:
            return out.casefold()
        out = cut


def _rounded(v):
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, (list, tuple)):
        return [_rounded(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _rounded(x) for k, x in v.items()}
    return v


def _recipe(mat, spec) -> str:
    """Everything that makes the material look the way it does, in the model and in the render: its colour,
    picture, translucency, finish, the core's render channels and maps, and the Render Studio settings."""
    own = {k: getattr(mat, k, None) for k in ("color", "texture", "opacity", "finish", "render", "maps")}
    return json.dumps(_rounded({"own": own, "spec": spec or None}), sort_keys=True, default=str)


def duplicate_sets(app) -> list:
    """The materials of the document that are copies of one another: lists of two or more names, the one that
    stays first (the shortest name). Copies have the same name but for a number at its end AND the same
    recipe (:func:`_recipe`), Render Studio settings included: two materials that only share a colour are
    never copies."""
    mats = getattr(app.scene, "materials", None) or {}
    specs = _specs(app)
    found: dict = {}
    for name, mat in mats.items():
        found.setdefault((base_name(name), _recipe(mat, specs.get(name))), []).append(name)
    out = [sorted(names, key=lambda n: (len(n), n.casefold())) for names in found.values() if len(names) > 1]
    return sorted(out, key=lambda names: names[0].casefold())


def duplicates_of(app, name) -> list:
    """The copies of the material ``name`` (see :func:`duplicate_sets`), without it."""
    for names in duplicate_sets(app):
        if name in names:
            return [n for n in names if n != name]
    return []


def _retag_command(name, keep):
    """The command that makes everything that wears ``name`` say ``keep`` instead, and takes ``name`` out of the
    registry. Only the name changes: each face keeps its own picture placement (an imported face's ``uvw``, a
    picture continued round a curve), which a restamp would replace by the material's plain tiling. ``keep`` is
    a copy of ``name`` (the same recipe), so nothing changes to the eye. Undo is the restamp's."""
    from core.history import RestampMaterialCommand

    class RetagMaterialCommand(RestampMaterialCommand):
        def do(self, scene) -> None:
            if self._old_faces is None:
                self._old_material = scene.materials.get(self._name)
                self._old_faces = [(f, {k: f.attrs.get(k) for k in self._KEYS}) for f in self._targets(scene)]
                self._old_groups = [(g, g.material) for g in self._painted_groups(scene)]
                self._old_target = scene.materials.get(self._new.name)
            scene.materials.pop(self._name, None)
            scene.materials[self._new.name] = self._new
            for f, _old in self._old_faces:
                f.attrs["mat"] = self._new.name
            for g, old in self._old_groups or []:
                g.material = {**(old or {}), "mat": self._new.name}
            self._count_meshes(scene)
            from core import history as H
            dirty = getattr(H, "_dirty_group_chunks", None)
            if callable(dirty):
                dirty(scene)
            scene.version += 1

    return RetagMaterialCommand(name, keep)


def _merge(app, pairs) -> int:
    """Each ``(copy, kept)`` of ``pairs``: everything that wears the copy wears the kept material, the copy and
    its Render Studio settings leave the document. ONE undo step. Returns how many places changed."""
    from . import materials as M
    scene = app.scene
    used = M.used_materials(scene)
    specs = _specs(app)
    gone = [c for c, _k in pairs]
    cmds = [_retag_command(c, scene.materials[k]) for c, k in pairs]
    data = None
    if any(n in specs for n in gone):
        data = dict(app.document_data({}) or {})
        data["materials"] = {k: v for k, v in specs.items() if k not in gone}
        cls = getattr(studio_data, "StudioDataCommand", None)
        if cls is not None and hasattr(app, "key"):
            cmds.insert(0, cls(app.key, data))      # first: the restamps' own bump stays a change of the model
            data = None
    vp = app.viewport
    vp.history.execute(cmds[0] if len(cmds) == 1 else CompoundCommand(cmds))
    if data is not None:                             # an IngeTrazo without the command: its own step
        app.set_document_data(data)
    notify = getattr(vp, "notify_scene_changed", None)
    if callable(notify):
        notify()
    vp.update()
    return sum(used.get(n, 0) for n in gone)


def merge_materials(app, keep, copies=None) -> int | None:
    """Everything that wears one of the ``copies`` of ``keep`` (all of them when None) wears ``keep`` instead,
    over the whole model, and the copies leave the document with their Render Studio settings (the same as
    ``keep``'s, or they would not be copies): one undo step. Only true copies (:func:`duplicate_sets`) are
    merged. Returns how many places changed, or None when there is nothing to merge."""
    found = duplicates_of(app, keep)
    copies = found if copies is None else [n for n in dict.fromkeys(copies) if n in found]
    if not copies:
        return None
    return _merge(app, [(c, keep) for c in copies])


def merge_all_duplicates(app) -> tuple:
    """Every set of copies merged into its first name (see :func:`duplicate_sets`), all in ONE undo step.
    Returns ``(materials gone, places changed)``; ``(0, 0)`` when there are none."""
    pairs = [(c, names[0]) for names in duplicate_sets(app) for c in names[1:]]
    return (len(pairs), _merge(app, pairs)) if pairs else (0, 0)


def material_places(scene, name) -> list:
    """Where the material ``name`` is used, over the whole model: ``[(label, faces, whole, groups)]``, the
    loose geometry first (label None) and then each object of the model's top level that holds it somewhere
    (copies of one component, which share their name, together). ``faces``: faces that wear it (a component's
    faces once, however many copies it has); ``whole``: groups and components painted whole with it;
    ``groups``: the top-level objects, to select them."""
    from core.group import iter_placements
    out = []
    loose = getattr(scene, "loose_mesh", None)
    if callable(loose):
        loose = loose()
    if loose is None:
        loose = getattr(scene, "mesh", None)
    n = sum(1 for f in getattr(loose, "faces", ()) or () if (getattr(f, "attrs", None) or {}).get("mat") == name)
    if n:
        out.append((None, n, 0, []))
    by_label: dict = {}
    seen_meshes: set = set()
    for g in getattr(scene, "groups", None) or ():
        faces = whole = 0
        for p, _m in iter_placements(g):
            if _own_paint(p) == name and isinstance(p, Group):
                whole += 1
            mesh = getattr(p, "mesh", None)
            if mesh is not None and id(mesh) not in seen_meshes:
                seen_meshes.add(id(mesh))
                faces += sum(1 for f in mesh.faces if (getattr(f, "attrs", None) or {}).get("mat") == name)
        if faces or whole or _holds(g, name):
            label = getattr(g, "name", None) or "?"
            row = by_label.setdefault(label, [label, 0, 0, []])
            row[1] += faces
            row[2] += whole
            row[3].append(g)
    out.extend(tuple(r) for r in sorted(by_label.values(), key=lambda r: (-(r[1] + r[2]), r[0].casefold())))
    return out


def select_entities(app, picked) -> int:
    """Replace the selection with ``picked`` (and tell the view). Returns how many."""
    scene = app.scene
    if not picked:
        return 0
    select = getattr(scene, "select", None)
    if callable(select):
        select(picked)
    else:                                            # an IngeTrazo without Scene.select
        scene.selection.clear()
        scene.selection.update(picked)
    vp = getattr(app, "viewport", None)
    for call in ("notify_scene_changed", "update"):
        fn = getattr(vp, call, None)
        if callable(fn):
            fn()
    return len(picked)


def loose_wearers(scene, name) -> list:
    """The loose faces (outside any group) that wear ``name``."""
    loose = getattr(scene, "loose_mesh", None)
    if callable(loose):
        loose = loose()
    if loose is None:
        loose = getattr(scene, "mesh", None)
    return [f for f in getattr(loose, "faces", ()) or () if (getattr(f, "attrs", None) or {}).get("mat") == name]


def load_materials(app, path) -> list:
    """Bring every material of the file ``path`` into the document, each under a name of its own (one undo step
    each; the selection is not painted). Returns the names, ``[]`` when it is not a material file."""
    return add_materials(app, read_materials(path))


def add_materials(app, found) -> list:
    """:func:`load_materials` with the file already read (``found``, as :func:`read_materials` gives it)."""
    names = []
    for mat, spec in found or []:
        name, _n = create_material(app, mat.name or "Material", color=mat.color, texture=mat.texture,
                                   opacity=mat.opacity, apply=False, spec=spec, finish=mat.finish)
        names.append(name)
    return names


def load_material(app, path):
    """The first material of the file ``path`` brought into the document (see :func:`load_materials`).
    Returns ``(name, 0)`` or ``(None, 0)`` when it is not a material file."""
    names = load_materials(app, path)
    return (names[0], 0) if names else (None, 0)


def set_material_picture(app, name, path, width=1.0):
    """A picture for the material ``name``, which is a flat colour so far, everywhere it is worn (one undo step).
    The picture repeats every ``width`` metres, its height following its proportions. Returns ``(done, message)``.
    A material that has a picture already changes it with ``texture_swap.swap_picture``."""
    from pathlib import Path
    from core.history import RestampMaterialCommand
    from core.texture import cache_image, is_image_file
    from PySide6.QtGui import QImage
    from .i18n import tr
    mat = (getattr(app.scene, "materials", None) or {}).get(name)
    if mat is None:
        return False, tr("Choose a material of the model first.")
    if mat.texture:
        return False, tr("«{name}» has a picture already: change it instead.", name=name)
    p = Path(path)
    if not is_image_file(p):
        return False, tr("{name} is not an image IngeTrazo can read.", name=p.name)
    try:
        cached = cache_image(p.read_bytes(), p.name, "imported")      # the model does not depend on the file staying put
    except OSError as exc:
        return False, tr("Could not read {name}: {error}", name=p.name, error=exc)
    img = QImage(str(cached))
    ratio = img.height() / img.width() if not img.isNull() and img.width() else 1.0
    sw = max(0.01, float(width))
    new = Material(name, color=None, texture={"path": str(cached), "sw": round(sw, 3), "sh": round(sw * ratio, 3)},
                   opacity=mat.opacity, finish=getattr(mat, "finish", None))
    vp = app.viewport
    vp.history.execute(RestampMaterialCommand(name, new))
    notify = getattr(vp, "notify_scene_changed", None)
    if callable(notify):
        notify()
    vp.update()
    return True, tr("«{name}» now uses {file}, on every face that wears it. One undo step.", name=name, file=p.name)


def _tell_the_paint_tool(app, name):
    """The material ``name`` as it is now in the Paint tool and in Properties ▸ Materials, when it is the one chosen
    there: they keep a copy of its picture and size, and would show (and paint with) the old ones."""
    try:
        from tools.paint import PaintTool
    except ImportError:
        return
    mat = app.scene.materials.get(name)
    if mat is None or getattr(PaintTool.current_material, "name", None) != name:
        return
    PaintTool.current_material = mat
    PaintTool.current_texture = dict(mat.texture) if mat.texture else None
    PaintTool.current_texture_plane = None
    panel = getattr(getattr(getattr(app, "window", None), "tray", None), "materials", None)
    sync = getattr(panel, "sync_from_paint", None)
    if callable(sync):
        sync()


def set_texture_size(app, name, width, height):
    """How big the picture of the material ``name`` is on the model (metres), on every face and object that wears
    it, one undo step; each face keeps its own turn, tint and placement. Returns True when it changed."""
    from .texture_size import ResizeTextureCommand
    mat = (getattr(app.scene, "materials", None) or {}).get(name)
    if mat is None or not mat.texture:
        return False
    tex = mat.texture
    sw, sh = max(0.01, float(width)), max(0.01, float(height))
    if abs(sw - float(tex.get("sw", 1.0))) < 1e-6 and abs(sh - float(tex.get("sh", 1.0))) < 1e-6:
        return False
    vp = app.viewport
    vp.history.execute(ResizeTextureCommand(name, sw, sh))
    _tell_the_paint_tool(app, name)
    notify = getattr(vp, "notify_scene_changed", None)
    if callable(notify):
        notify()
    vp.update()
    return True


def set_material_colour(app, name, rgb, force=False):
    """The flat colour of the material ``name`` changed everywhere it is worn (every face and object, nested
    ones too), one undo step. A material with a picture is left alone, unless ``force``: it then becomes a flat
    colour. Returns True when it changed."""
    from core.history import RestampMaterialCommand
    mat = (getattr(app.scene, "materials", None) or {}).get(name)
    if mat is None or (mat.texture and not force):
        return False
    rgb = tuple(float(c) for c in rgb[:3])
    new = Material(name, color=rgb, opacity=mat.opacity, finish=getattr(mat, "finish", None))
    vp = app.viewport
    vp.history.execute(RestampMaterialCommand(name, new))
    notify = getattr(vp, "notify_scene_changed", None)
    if callable(notify):
        notify()
    vp.update()
    return True
