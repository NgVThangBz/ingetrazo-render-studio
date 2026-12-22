# SPDX-License-Identifier: GPL-3.0-or-later
"""The size a material's picture has on the model, on every face that wears it at that size.

A face that was moved or turned, or that came from another program, carries its own map from the model to the
picture (``uvw``), and IngeTrazo draws it with that map alone: the tile size (``sw``, ``sh``) that
``EditTexturedMaterialCommand`` writes beside it changes nothing in sight. This subclass scales the map too.

A face whose picture shows at another size than the material's has a scale of its own (*Texture > Position*, or a
stretched object) and keeps it. IngeTrazo writes the same map whether a face was moved or its texture was placed by
hand, so the size it shows is all there is to tell them apart. A face that follows keeps its turn and tint, and the
picture grows from its own origin: by the same amount on all of them, so it still runs from one to the next.
"""
from __future__ import annotations

from core.history import EditTexturedMaterialCommand

#: How far (relative) the size a face shows may be from the material's to be the same: maps are fitted, with rounding.
_SAME = 0.01


def _size(tex) -> tuple:
    return float(tex.get("sw", 1.0) or 1.0), float(tex.get("sh", 1.0) or 1.0)


def _same(a, b) -> bool:
    return all(abs(x - y) <= _SAME * abs(y) for x, y in zip(a, b))


class ResizeTextureCommand(EditTexturedMaterialCommand):
    """The picture of the textured material ``name`` made ``width`` x ``height`` metres everywhere it is worn, but
    for the faces that have a scale of their own."""

    def __init__(self, name, width: float, height: float) -> None:
        super().__init__(name, None, 0, None)
        self._tile = (float(width), float(height))
        self._was: tuple | None = None          # the material's size before
        self._follow: set = set()               # ids of the textures with a map that showed that size

    def do(self, scene) -> None:
        mat = scene.materials.get(self._name)
        if self._was is None and mat is not None and mat.texture:
            from core.texture import placement_of
            self._was = _size(mat.texture)
            for face in self._targets(scene):
                tex = face.attrs.get("texture")
                shown = placement_of(tex, face.normal()) if tex and tex.get("uvw") else None
                if shown and _same(shown[:2], self._was):
                    self._follow.add(id(tex))
        super().do(scene)

    def edited(self, tex):
        if not tex or not (tex.get("uvw") or _same(_size(tex), self._was)):
            return tex
        out = {**tex, "sw": self._tile[0], "sh": self._tile[1]}    # (with a map: what «Reset Position» goes back to)
        if id(tex) in self._follow:
            ku, kv = self._was[0] / self._tile[0], self._was[1] / self._tile[1]
            out["uvw"] = [c * ku for c in tex["uvw"][:4]] + [c * kv for c in tex["uvw"][4:]]
        return out
