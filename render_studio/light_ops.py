# SPDX-License-Identifier: GPL-3.0-or-later
"""Edits of Render Studio's lights, each ONE undo step.

A light can live in four places (see :mod:`lights`): the document's data
(free lights), a component of its own (:mod:`light_object`), an object's
``group.ext`` (lights on an object) or the Render tab's data. Moving a light from one to another — attach, detach, convert —
touches two of them, so one command keeps them all.
"""
from __future__ import annotations

import copy
import json

from . import light_object as LO, lights as L
from .i18n import tr

try:                                    # inside IngeTrazo
    from core.history import Command
except Exception:  # noqa: BLE001 - plain Python (tests of the format)
    class Command:                      # type: ignore[no-redef]
        pass


def _not_model(scene) -> None:
    """A version bump that is not the model's: the live preview keeps the model it
    exported (see ``panel.live_model_key``)."""
    scene._rs_not_model = getattr(scene, "_rs_not_model", 0) + 1


class LightsCommand(Command):
    """Set, in one step: the free lights (``free``), some groups' ``ext``
    (``groups`` = {group: new ext}) and the Render tab's data (``tab``).
    ``None`` for ``free``/``tab`` leaves that one alone.

    Light objects: ``set_`` = {group: {"xform", "mesh", "name"}} (any of them),
    ``add`` = groups put in the drawing, ``remove`` = groups taken out. The added ones, and those of ``file``, go to the
    lights' own layer if they have none (:func:`lights.light_layer`; made here the first time)."""

    def __init__(self, free=None, groups=None, tab=None, set_=None, add=(), remove=(), select=None, file=()) -> None:
        self.file = list(file)
        self._filed = None
        self.set = [(g, dict(v)) for g, v in (set_ or {}).items()]
        self.add, self.remove, self.select = list(add), list(remove), select
        self._was = []
        # (what the Browser and the Materials panel may keep: see core.history.Command)
        self.keeps_paint = not (self.add or self.remove or any("mesh" in v or "name" in v for _g, v in self.set))
        self.keeps_groups = not self.set
        self.free = None if free is None else json.loads(json.dumps(free))
        self.groups = [(g, copy.deepcopy(ext)) for g, ext in (groups or {}).items()]
        self.tab = None if tab is None else json.loads(json.dumps(tab))
        self.before = None

    def do(self, scene) -> None:
        data = scene.plugin_data
        self.before = (copy.deepcopy(data.get(L.KEY)), copy.deepcopy(data.get("render_blender")),
                       [(g, copy.deepcopy(getattr(g, "ext", None))) for g, _e in self.groups])
        if self.free is not None:
            block = dict(data.get(L.KEY) or {}) if isinstance(data.get(L.KEY), dict) else {}
            if self.free:
                block["lights"] = copy.deepcopy(self.free)
            else:
                block.pop("lights", None)
            if block:
                data[L.KEY] = block
            else:
                data.pop(L.KEY, None)
        if self.tab is not None:
            data["render_blender"] = copy.deepcopy(self.tab)
        for g, ext in self.groups:
            g.ext = copy.deepcopy(ext)
        self._was = []
        for g, values in self.set:
            self._was.append((g, {k: getattr(g, k) for k in values}))
            for k, v in values.items():
                setattr(g, k, v)
        self._places = []
        for g in self.remove:
            owner = _owner_list(scene, g)
            if owner is not None:
                self._places.append((g, owner, owner.index(g)))
                owner.remove(g)
                scene.selection.discard(g)
        scene.groups.extend(self.add)
        self._to_layer(scene)
        if self.select is not None:
            scene.selection.clear()
            scene.selection.add(self.select)
        scene.version += 1
        _not_model(scene)

    def _to_layer(self, scene) -> None:
        """The light objects without a layer go to the lights' own, which shows if there is a new one in it."""
        self._filed = None
        loose = [g for g in self.add + self.file if LO.is_one(g) and not getattr(g, "layer", None)]
        if not loose or not hasattr(scene, "layer"):
            return
        from core.layers import Layer
        name, made = L.light_layer(scene), None
        if name is None:
            name = tr(L.LIGHT_LAYER)
            made = Layer(name)
            scene.layers.append(made)
        layer = scene.layer(name)
        self._filed = (loose, made, layer, layer.visible)
        for g in loose:
            g.layer = name
        if self.add:
            layer.visible = True
        block = scene.plugin_data.get(L.KEY)
        scene.plugin_data[L.KEY] = dict(block if isinstance(block, dict) else {}, light_layer=name)

    def undo(self, scene) -> None:
        if self._filed is not None:
            loose, made, layer, shown = self._filed
            for g in loose:
                g.layer = None
            layer.visible = shown
            if made is not None and made in scene.layers:
                scene.layers.remove(made)
        for g in self.add:
            if g in scene.groups:
                scene.groups.remove(g)
            scene.selection.discard(g)
        for g, owner, at in reversed(self._places):
            owner.insert(min(at, len(owner)), g)
        for g, values in self._was:
            for k, v in values.items():
                setattr(g, k, v)
        mine, tab, exts = self.before
        data = scene.plugin_data
        for key, value in ((L.KEY, mine), ("render_blender", tab)):
            if value is None:
                data.pop(key, None)
            else:
                data[key] = copy.deepcopy(value)
        for g, ext in exts:
            g.ext = copy.deepcopy(ext)
        scene.version += 1
        _not_model(scene)


def _owner_list(scene, group):
    """The list ``group`` is in: the drawing's, or that of the object that holds it."""
    todo = [scene.groups]
    while todo:
        level = todo.pop()
        if any(g is group for g in level):
            return level
        todo.extend(g.children for g in level if getattr(g, "children", None))
    return None


def run(app, cmd) -> None:
    vp = app.viewport
    vp.history.execute(cmd)
    notify(app)


def notify(app) -> None:
    """The drawing (or what is selected in it) changed: tell the program."""
    vp = app.viewport
    said = getattr(vp, "notify_scene_changed", None)
    if callable(said):
        said()
    vp.update()


def show_figures(app, on: bool) -> None:
    """The light objects' layer, shown or hidden (the lights shine all the same). Like the eye of the Layers panel it is
    not an undo step; light objects still without a layer go to it first, which is one."""
    scene = app.scene
    loose = [g for g in L.light_objects(scene) if not getattr(g, "layer", None)]
    if loose and not on:
        run(app, LightsCommand(file=loose))
    name = L.light_layer(scene)
    if name is None or scene.layer(name).visible == bool(on):
        return
    from core.layers import set_visible
    set_visible(scene, [name], on)
    if not on:
        for ent in [e for e in scene.selection if not scene.entity_selectable(e)]:
            scene.selection.discard(ent)
    scene.version += 1
    _not_model(scene)
    notify(app)


# ---- reading ----------------------------------------------------------------------------

def entry(scene, key):
    """The :func:`lights.all_lights` entry named ``key``, or None."""
    for e in L.all_lights(scene):
        if e["key"] == key:
            return e
    return None


# ---- the edits ------------------------------------------------------------------------------

def add_free(app, light) -> tuple:
    free = L.free_lights(app.scene.plugin_data)
    light = L.clean_light(light)
    free.append(light)
    run(app, LightsCommand(free=free))
    return ("free", light["id"])


def add_object(app, light) -> tuple:
    """A new light as an object of the drawing (:mod:`light_object`), selected."""
    group = LO.make(light)
    run(app, LightsCommand(add=[group], select=group))
    return _key_of(group)


def add_objects(app, lights) -> list:
    """Several new lights as objects of the drawing, in one undo step."""
    groups = [LO.make(lt) for lt in lights]
    if groups:
        run(app, LightsCommand(add=groups, select=groups[0] if len(groups) == 1 else None))
    return [_key_of(g) for g in groups]


def _key_of(group) -> tuple:
    return ("object", (group.uid,), L.group_lights(group)[0]["id"])


def make_objects(app, keys) -> list:
    """Free lights become objects of the drawing, where they are, in one undo step. The keys they have then."""
    free = L.free_lights(app.scene.plugin_data)
    ids = {key[1] for key in keys if key[0] == "free"}
    groups = [LO.make(lt) for lt in free if lt["id"] in ids]
    if groups:
        run(app, LightsCommand(free=[lt for lt in free if lt["id"] not in ids], add=groups,
                               select=groups[0] if len(groups) == 1 else None))
    return [_key_of(g) for g in groups]


def _change_object(scene, group, path, new, all_copies) -> tuple:
    """``(ext, set_)`` of a light object's edit. ``all_copies``: the light of every copy changes, each where it is."""
    lid = L.group_lights(group)[0]["id"]
    made = LO.edited(scene, group, path, dict(new, id=lid))
    exts, sets = {group: made.pop("ext")}, {group: made}
    if all_copies:
        # the copies share one figure (a component's definition), and go on sharing it
        for other in L.siblings(scene, group) if len(path) == 1 else ():
            if other is group or not LO.is_one(other) or L.group_lights(other)[0]["id"] != lid:
                continue
            exts[other] = copy.deepcopy(exts[group])
            values = {k: made[k] for k in ("mesh", "name") if k in made}
            if values:
                sets[other] = values
    return exts, {g: v for g, v in sets.items() if v}


def apply_own(app, old: dict, new: list) -> None:
    """Render Studio's own lights as they come back from Blender (``old``: :func:`lights.own_lights`; ``new``: world
    lights by those names; one that is missing was deleted there, an unknown one is new), in one undo step."""
    scene, exts, sets, add = app.scene, {}, {}, []
    names = {lt["id"] for lt in new}
    for lt in new:
        e = old.get(lt["id"])
        if e is None:
            if not lt.get("blender"):
                add.append(LO.make(dict(lt, id=L.new_id())))
        elif e["source"] == "own":
            back = L.clean_light(dict(lt, id=e["light"]["id"]))
            if back != L.clean_light(e["world"]):
                x, s = _change_object(scene, e["group"], e["key"][1], back, False)
                exts.update(x)
                sets.update(s)
    free = [lt for lt in new if (lt["id"] in old and old[lt["id"]]["source"] == "free")
            or (lt["id"] not in old and lt.get("blender"))]
    gone = [e["group"] for name, e in old.items() if e["source"] == "own" and name not in names]
    run(app, LightsCommand(free=free, groups=exts, set_=sets, add=add, remove=gone))


def add_to_object(app, group, world_light) -> tuple:
    """Put ``world_light`` on the top-level object ``group``, in its axes."""
    frame = L.frame_at(app.scene, (group.uid,))
    local = L.clean_light(L.to_local(L.clean_light(world_light), frame))
    lts = L.group_lights(group) + [local]
    run(app, LightsCommand(groups={group: L.with_lights(group.ext, lts)}))
    return ("object", (group.uid,), local["id"])


def update(app, key, world_light, all_copies: bool = False) -> tuple:
    """Replace the light ``key`` with ``world_light`` (world coordinates, as
    the editor shows it). ``all_copies``: on a component, every top-level copy
    holding the same light gets the change (each in its own axes)."""
    scene = app.scene
    new = L.clean_light(world_light)
    if key[0] == "free":
        free = [new if lt["id"] == key[1] else lt for lt in L.free_lights(scene.plugin_data)]
        run(app, LightsCommand(free=free))
        return ("free", new["id"])
    if key[0] == "tab":
        data = copy.deepcopy((scene.plugin_data or {}).get("render_blender") or {})
        lts = list(data.get("lights") or [])
        i = key[1]
        if 0 <= i < len(lts):
            lts[i] = dict(lts[i], pos=new["pos"], dir=new["dir"], on=new["on"], name=new["name"],
                          power=L.blender_watts(new), angle=new["spot_angle"],
                          kelvin=new["kelvin"] if new["kelvin"] is not None else lts[i].get("kelvin"))
            data["lights"] = lts
            run(app, LightsCommand(tab=data))
        return key
    _kind, path, lid = key
    group = L.find_group(scene, path)
    if group is None:
        return key
    if LO.is_one(group):
        exts, sets = _change_object(scene, group, path, new, all_copies)
        run(app, LightsCommand(groups=exts, set_=sets))
        return key
    frame = L.frame_at(scene, path)
    local = L.clean_light(dict(L.to_local(new, frame), id=lid))
    targets = [group]
    if all_copies and len(path) == 1:
        targets = [g for g in L.siblings(scene, group) if any(lt["id"] == lid for lt in L.group_lights(g))]
    # Moved or turned inside its object: every copy moves it the same way, in
    # its own axes. Otherwise each copy keeps where its light is.
    moved = _moved(group, lid, local)
    changes = {}
    for g in targets:
        lts = []
        for lt in L.group_lights(g):
            if lt["id"] != lid:
                lts.append(lt)
            elif g is group or moved:
                lts.append(local)
            else:
                lts.append(dict(local, pos=lt["pos"], dir=lt["dir"], spin=lt["spin"]))
        changes[g] = L.with_lights(g.ext, lts)
    run(app, LightsCommand(groups=changes))
    return key


def _moved(group, lid, local) -> bool:
    """Whether the edit moved or turned the light inside its object."""
    old = next((lt for lt in L.group_lights(group) if lt["id"] == lid), None)
    if old is None:
        return False
    return any(abs(a - b) > 1e-6 for a, b in zip(old["pos"] + old["dir"] + [old["spin"]],
                                                   local["pos"] + local["dir"] + [local["spin"]]))


def delete(app, key, all_copies: bool = False) -> None:
    scene = app.scene
    if key[0] == "free":
        run(app, LightsCommand(free=[lt for lt in L.free_lights(scene.plugin_data) if lt["id"] != key[1]]))
    elif key[0] == "tab":
        data = copy.deepcopy((scene.plugin_data or {}).get("render_blender") or {})
        lts = list(data.get("lights") or [])
        if 0 <= key[1] < len(lts):
            del lts[key[1]]
            data["lights"] = lts
            run(app, LightsCommand(tab=data))
    else:
        _kind, path, lid = key
        group = L.find_group(scene, path)
        if group is None:
            return
        if LO.is_one(group):                    # that one only: its copies are objects of their own
            run(app, LightsCommand(remove=[group]))
            return
        targets = L.siblings(scene, group) if all_copies and len(path) == 1 else [group]
        changes = {g: L.with_lights(g.ext, [lt for lt in L.group_lights(g) if lt["id"] != lid])
                   for g in targets if any(lt["id"] == lid for lt in L.group_lights(g))}
        run(app, LightsCommand(groups=changes))


def attach(app, key, group) -> tuple:
    """A free (or Render tab) light goes onto the top-level object ``group``,
    staying where it is in the world."""
    e = entry(app.scene, key)
    if e is None or group is None:
        return key
    world = dict(e["world"])
    if key[0] == "tab":
        world["id"] = L.new_id()
    frame = L.frame_at(app.scene, (group.uid,))
    local = L.clean_light(L.to_local(world, frame))
    changes = {group: L.with_lights(group.ext, L.group_lights(group) + [local])}
    free = tab = None
    gone = []
    if key[0] == "free":
        free = [lt for lt in L.free_lights(app.scene.plugin_data) if lt["id"] != key[1]]
    elif key[0] == "tab":
        tab = _tab_without(app.scene, key[1])
    elif key[0] == "object":
        old = L.find_group(app.scene, key[1])
        if old is group:
            return key
        if old is not None and LO.is_one(old):
            gone = [old]
        elif old is not None:
            changes[old] = L.with_lights(old.ext, [lt for lt in L.group_lights(old) if lt["id"] != key[2]])
    run(app, LightsCommand(free=free, groups=changes, tab=tab, remove=gone, select=group if gone else None))
    return ("object", (group.uid,), local["id"])


def detach(app, key) -> tuple:
    """A light on an object becomes an object of its own, where it is now."""
    e = entry(app.scene, key)
    if e is None or e["source"] != "object":
        return key
    group = L.find_group(app.scene, key[1])
    world = L.clean_light(dict(e["world"], id=L.new_id()))
    alone = LO.make(world)
    changes = {group: L.with_lights(group.ext, [lt for lt in L.group_lights(group) if lt["id"] != key[2]])}
    run(app, LightsCommand(groups=changes, add=[alone], select=alone))
    return _key_of(alone)


def _tab_without(scene, index):
    data = copy.deepcopy((scene.plugin_data or {}).get("render_blender") or {})
    lts = list(data.get("lights") or [])
    if 0 <= index < len(lts):
        del lts[index]
    data["lights"] = lts
    return data


def convert_tab(app, index) -> tuple:
    """A Render tab light becomes a Render Studio light (free), in the same
    step taken out of the Render tab. IngeTrazo's own Render tab then no
    longer renders it."""
    e = entry(app.scene, ("tab", index))
    if e is None:
        return ("tab", index)
    light = L.clean_light(dict(e["light"], id=L.new_id()))
    free = L.free_lights(app.scene.plugin_data) + [light]
    run(app, LightsCommand(free=free, tab=_tab_without(app.scene, index)))
    return ("free", light["id"])
