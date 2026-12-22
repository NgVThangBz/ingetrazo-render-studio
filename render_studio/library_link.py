# SPDX-License-Identifier: GPL-3.0-or-later
"""What Render Studio and its Library do for each other.

The Library (the ``asset_manager`` extension) finds ``panel.library_link``, a :class:`LibraryLink`, and asks it for the
lights of the drawing and the ready-made ones, to put a light in the model, and to write or bring a material with Render
Studio's own settings. The other way, :func:`keep_material` and :func:`keep_light` hand something to the Library's
panel. Each works without the other, or with one too old to know the link: then it says so."""
from __future__ import annotations

from . import lights as L
from .i18n import tr

_TYPE_NAMES = {"point": "Point", "spot": "Spot", "area": "Area", "sun": "Sun"}


class LibraryLink:
    version = 1

    def __init__(self, panel):
        self.panel = panel

    # -- lights
    def drawing_lights(self) -> list:
        """``[{"id", "name", "light"}]``: each light once (an object's light is in every copy of the object)."""
        out, seen = [], set()
        for e in L.all_lights(self.panel.app.scene):
            light = dict(e["light"] if e["source"] == "object" else e["world"])       # (a light object: as it is aimed)
            ident = light.get("id") or str(e["key"])
            if ident in seen:
                continue
            seen.add(ident)
            out.append({"id": ident, "name": light.get("name") or tr(_TYPE_NAMES.get(light["type"], "Point")),
                        "light": light})
        return sorted(out, key=lambda e: e["name"].lower())

    def ready_lights(self) -> list:
        return [{"id": key, "name": tr(label), "light": dict(L.from_preset(key), name=tr(label))}
                for key, _kind, label, _values in L.PRESETS]

    def place_light(self, light: dict) -> bool:
        """The light goes where the next click in the view says; a sun, over the model at once."""
        light = L.clean_light(dict(light, id=L.new_id(), pos=[0.0, 0.0, 0.0]))
        if light is None:
            return False
        tab = self.panel.lights_tab
        if light["type"] == "sun":
            tab._place_sun(light, aim=False)
        else:
            tab.begin_pick("new", light)
        return True

    # -- materials
    def material_to_file(self, name: str, path) -> bool:
        """The material ``name`` of the drawing, with its settings, as an ``.igmat``."""
        from . import material_tools
        if material_tools._igmat() is None:
            return False
        return bool(material_tools.save_material(self.panel.app, name, path))

    def has_settings(self, name: str) -> bool:
        from . import material_tools
        return bool(material_tools._specs(self.panel.app).get(name))

    def material_from_file(self, path, name: str = "") -> list:
        """What the material file ``path`` holds, brought into the drawing: the names it got there."""
        from . import material_tools
        names = material_tools.load_materials(self.panel.app, path)
        self.panel.document_changed()
        return names


def _library(owner, method: str):
    """The Library's ``method`` and "", or None and what to say (nothing when the person was already asked)."""
    from . import toolbar
    library = toolbar.library_panel()
    if library is None:
        toolbar.open_library(owner)                 # (says it is not installed, and offers the extension manager)
        return None, ""
    call = getattr(library, method, None)
    if call is None:
        return None, tr("This needs a newer version of the Library: update it in Extensions ▸ Extension manager.")
    return call, ""


def keep_material(owner, name: str) -> str:
    """The material ``name`` into the Library's catalog. Returns what to tell the person."""
    call, said = _library(owner, "keep_material")
    return call(name) if call is not None else said


def keep_light(owner, light: dict, name: str) -> str:
    call, said = _library(owner, "keep_light")
    return call(name, light) if call is not None else said
