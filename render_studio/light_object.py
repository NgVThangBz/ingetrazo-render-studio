# SPDX-License-Identifier: GPL-3.0-or-later
"""A light as an object of the drawing: a component with a small figure of the light, which IngeTrazo's own tools
select, move, turn, copy, hide and delete like any other.

The component's origin is the light's place and its -Z where it shines, so its placement says all about where the light
is and nothing has to follow it. ``group.ext["render_studio"]`` holds the light, ``light_object`` (it is one of these)
and ``hide_in_render``: the figure stays in the drawing and out of the render, its outlines included, as that of a light
imported from a .skp. See :func:`lights.light_object_world`.
"""
from __future__ import annotations

import math

from . import lights as L
from .i18n import tr

NAMES = {"point": "Point light", "spot": "Spot", "area": "Area light", "sun": "Sun"}


def is_one(group) -> bool:
    return L.is_light_object(group)


# ---- the figure ---------------------------------------------------------------------------------

def _ring(radius, z, n, ry=None):
    ry = radius if ry is None else ry
    return [(radius * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n), z) for i in range(n)]


def _turned(profile, n):
    """The faces of a shape turned about Z: ``profile`` is ``(radius, z)`` from one end to the other (0: a tip)."""
    faces = []
    for (ra, za), (rb, zb) in zip(profile, profile[1:]):
        a, b = _ring(ra, za, n), _ring(rb, zb, n)
        for i in range(n):
            j = (i + 1) % n
            if ra <= 0:
                faces.append([a[0], b[i], b[j]])
            elif rb <= 0:
                faces.append([a[i], a[j], b[0]])
            else:
                faces.append([a[i], a[j], b[j], b[i]])
    if profile[0][0] > 0:
        faces.append(_ring(*profile[0], n)[::-1])
    if profile[-1][0] > 0:
        faces.append(_ring(*profile[-1], n))
    return faces


def figure(light: dict) -> list:
    """The faces of a light's figure, in its component's axes (metres; it shines along -Z)."""
    kind = light["type"]
    if kind == "area":                                         # the panel, at its real size
        sx, sy = light["size"] / 2.0, light["size_y"] / 2.0
        if light["shape"] in ("disk", "ellipse"):
            return [_ring(sx, 0.0, 24, sy)]
        return [[(-sx, -sy, 0.0), (sx, -sy, 0.0), (sx, sy, 0.0), (-sx, sy, 0.0)]]
    if kind == "spot":                                         # a lamp 3 cm deep: under a ceiling it touches it
        return _turned([(0.1, 0.0), (0.06, 0.03)], 16)
    if kind == "sun":                                          # an arrow that comes from the sun
        return _turned([(0.0, -0.5), (0.14, -0.22), (0.05, -0.22), (0.05, 0.4)], 12)
    return _turned([(0.0, -0.09), (0.064, -0.064), (0.09, 0.0), (0.064, 0.064), (0.035, 0.09), (0.035, 0.13)], 16)


def _figure_key(light: dict) -> tuple:
    """What the figure depends on."""
    kind = light["type"]
    look = (tuple(round(c, 3) for c in light["color"]), light["on"])
    return (kind, *look) if kind != "area" else (kind, *look, light["shape"], light["size"], light["size_y"])


def make_mesh(light: dict):
    from PySide6.QtGui import QVector3D
    from core.mesh import Mesh
    mesh = Mesh()
    colour = [round(0.25 + 0.75 * c, 4) for c in light["color"]] if light["on"] else [0.6, 0.6, 0.6]
    for pts in figure(light):
        mesh.add_face([QVector3D(*p) for p in pts]).attrs["color"] = list(colour)
    if light["type"] != "area":
        for edge in mesh.edges:                                # a round body: its outline, not its facets
            normals = [f.normal() for f in edge.faces]
            if len(normals) == 2 and QVector3D.dotProduct(normals[0], normals[1]) > 0.35:
                edge.soft = True
    return mesh


# ---- the component --------------------------------------------------------------------------------

def _matrix(rows):
    from PySide6.QtGui import QMatrix4x4
    return QMatrix4x4(*[float(c) for row in rows for c in row])


def _bare(light: dict, scale=(1.0, 1.0)) -> dict:
    """The light as its component keeps it: at the origin, shining down, its size before the component's own scale."""
    out = L.clean_light(dict(light, pos=[0.0, 0.0, 0.0], dir=[0.0, 0.0, -1.0], spin=0.0))
    if out["type"] == "area" and scale != (1.0, 1.0):
        out = L.clean_light(dict(out, size=out["size"] / scale[0], size_y=out["size_y"] / scale[1],
                                 shape={"square": "rectangle", "disk": "ellipse"}.get(out["shape"], out["shape"])
                                 if abs(scale[0] - scale[1]) > 1e-4 else out["shape"]))
    return out


def label(light: dict) -> str:
    return light["name"] or tr(NAMES[light["type"]])


def make(light: dict):
    """The component of the world ``light`` (not in the scene yet)."""
    from core.group import Group
    light = L.clean_light(light)
    bare = _bare(light)
    group = Group(make_mesh(bare), name=label(light))
    group.xform = _matrix(L.light_object_frame(light))
    group.ext = {L.KEY: {"light_object": True, "hide_in_render": True, "lights": [bare]}}
    if hasattr(group, "casts_shadows"):              # (IngeTrazo 0.6.6 and later)
        group.casts_shadows = False
    return group


def _scale(frame) -> tuple:
    return tuple(max(1e-6, L._length([frame[r][c] for r in range(3)])) for c in range(3))


def edited(scene, group, path, light: dict) -> dict:
    """What changes of ``group`` when its light becomes the world ``light``: any of ``{"xform", "mesh", "ext", "name"}``.
    A component scaled by hand keeps its scale."""
    light = L.clean_light(light)
    old = L.group_lights(group)[0]
    frame = L.frame_at(scene, path)
    was = L.light_object_world(old, frame)
    scale = _scale(frame) if frame is not None else (1.0, 1.0, 1.0)
    out = {}
    bare = _bare(light, scale[:2])
    if any(abs(a - b) > 1e-6 for a, b in zip(was["pos"] + was["dir"] + [was["spin"]],
                                             light["pos"] + light["dir"] + [light["spin"]])):
        rows = L.light_object_frame(light)
        rows = [[rows[r][c] * (scale[c] if c < 3 else 1.0) for c in range(4)] for r in range(3)] + [rows[3]]
        around = L.frame_at(scene, path[:-1]) if len(path) > 1 else None
        if around is not None:                                 # inside another object: in that one's axes
            rows = L._mul(L.invert(around), rows)
        out["xform"] = _matrix(rows)
    if _figure_key(bare) != _figure_key(old):
        out["mesh"] = make_mesh(bare)
    out["ext"] = L.with_lights(group.ext, [bare])
    if group.name == label(old) or light["name"] != old["name"]:      # (a name given in the Browser stays)
        out["name"] = label(light)
    return out
