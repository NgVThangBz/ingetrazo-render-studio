# SPDX-License-Identifier: GPL-3.0-or-later
"""People who walk in a video. A top-level component marked ``ext["rs_walk"]`` (the Library marks the walking people it
inserts) stands still in the drawing and in a picture; in a video, with «People walking» on, it is left out of the model
and Blender puts in its place a figure with a skeleton and a walking cycle (``glb``, with its ``cycle``: stride, frames,
fps, speed; else ``<glb>.json``). It walks straight on, the way it faces (the figure faces -Y in its own axes), from where it
stands, at its own pace. A ``path`` (points in metres, Z up) makes it go along those points instead, back and forth."""
from __future__ import annotations

import json
from pathlib import Path

KEY = "rs_walk"
FAR = 1000.0                                   # metres: straight on, never turning back in a video


def info_of(group) -> dict | None:
    info = (getattr(group, "ext", None) or {}).get(KEY)
    if not isinstance(info, dict) or not info.get("glb"):
        return None
    if len(info.get("path") or ()) < 2 and getattr(group, "xform", None) is None:
        return None                              # no way to know where it stands and faces
    return info


def shown_walkers(scene) -> list:
    out = []
    for g in getattr(scene, "groups", ()) or ():
        info = info_of(g)
        if info and scene.entity_visible(g) and Path(info["glb"]).is_file():
            out.append(g)
    return out


def _cycle(info) -> dict:
    cyc = info.get("cycle")
    if isinstance(cyc, dict) and cyc.get("frames"):
        return cyc
    return json.loads(Path(info["glb"]).with_suffix(".json").read_text(encoding="utf-8"))


def _straight(group) -> list:
    """Where the component stands, and a point far ahead the way it faces (-Y of its axes), flat."""
    from PySide6.QtGui import QVector3D
    m = group.xform
    o = m.map(QVector3D(0, 0, 0))
    ahead = m.map(QVector3D(0, -1, 0)) - o
    ahead.setZ(0)
    if ahead.length() < 1e-6:
        ahead = QVector3D(0, -1, 0)
    ahead.normalize()
    far = o + ahead * FAR
    return [[o.x(), o.y(), o.z()], [far.x(), far.y(), far.z()]]


def job_block(scene) -> list:
    out = []
    for g in shown_walkers(scene):
        info = info_of(g)
        path = info.get("path")
        pts = [[float(c) for c in p[:3]] for p in path] if path and len(path) >= 2 else _straight(g)
        out.append({"name": g.name, "glb": str(Path(info["glb"])), "cycle": _cycle(info),
                    "start": float(info.get("start", 0.0)), "path": pts})
    return out
