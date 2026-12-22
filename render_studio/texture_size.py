# SPDX-License-Identifier: GPL-3.0-or-later
"""The size a material's picture has on the model, on every face that wears it.

A face that was moved, turned or stretched, or that came from another program, carries its own map from the
model to the picture (``uvw``), and IngeTrazo draws it with that map alone: the tile size (``sw``, ``sh``) that
``EditTexturedMaterialCommand`` writes beside it changes nothing in sight. This subclass scales the map too.

The picture grows from its own origin, by the same amount on all the faces it runs across without a break (a
curved wall, an imported object), so it still runs across them. Each face keeps its turn, its tint and its place.
"""
from __future__ import annotations

from statistics import median

from core.history import EditTexturedMaterialCommand


def _has_map(tex) -> bool:
    return bool(tex and tex.get("uvw") and len(tex["uvw"]) == 8)


def _runs(faces):
    """The ``faces`` (all with a map) in lists: those the picture runs across, from edge to edge, go together."""
    from core.texture import affine_uv
    parent = list(range(len(faces)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    edges: dict = {}
    for i, face in enumerate(faces):
        pts = list(face.vertices)
        uvs = affine_uv(face.attrs["texture"]["uvw"], pts)
        corners = [(round(p.x(), 4), round(p.y(), 4), round(p.z(), 4), round(u, 3), round(v, 3))
                   for p, (u, v) in zip(pts, uvs)]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            other = edges.setdefault((a, b) if a < b else (b, a), i)
            if other != i:
                parent[root(i)] = root(other)
    out: dict = {}
    for i, face in enumerate(faces):
        out.setdefault(root(i), []).append(face)
    return list(out.values())


class ResizeTextureCommand(EditTexturedMaterialCommand):
    """The picture of the textured material ``name`` made ``width`` x ``height`` metres everywhere it is worn."""

    def __init__(self, name, width: float, height: float) -> None:
        super().__init__(name, None, 0, None)
        self._tile = (float(width), float(height))
        self._shown: dict | None = None         # id of a face's texture -> the size its map shows

    def do(self, scene) -> None:
        if self._shown is None:
            self._shown = {}
            self._measure([f for f in self._targets(scene) if _has_map(f.attrs.get("texture"))])
        super().do(scene)

    def _measure(self, faces) -> None:
        from core.texture import placement_of
        for run in _runs(faces):
            sizes = [s for s in (placement_of(f.attrs["texture"], f.normal()) for f in run) if s]
            if sizes:
                shown = (median(s[0] for s in sizes), median(s[1] for s in sizes))
                for f in run:
                    self._shown[id(f.attrs["texture"])] = shown

    def edited(self, tex):
        if not tex:
            return tex
        out = {**tex, "sw": self._tile[0], "sh": self._tile[1]}
        shown = (self._shown or {}).get(id(tex))
        if shown and _has_map(tex):
            ku, kv = shown[0] / self._tile[0], shown[1] / self._tile[1]
            out["uvw"] = [c * ku for c in tex["uvw"][:4]] + [c * kv for c in tex["uvw"][4:]]
        return out
