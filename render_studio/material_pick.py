# SPDX-License-Identifier: GPL-3.0-or-later
"""Which material of the drawing a point of a picture shows.

A finished picture that kept its materials (Output ▸ Layers ▸ Materials) says it itself: a number for each pixel. Any other
picture (the live view's, or a finished one without that layer) is looked up in the model: the 3D view's own picking, from
the camera the picture was made with.
"""
from __future__ import annotations

#: There is no model at that point: the sky, or the ground of the render.
NOTHING = ""
#: It cannot be said: a panorama, or an IngeTrazo without what this needs.
UNKNOWN = False

_MEMOS = ("_face_any_memo", "_face_infer_memo")


def why_not(name) -> str | None:
    """What to tell when a point gave no material to edit (None: ``name`` is one)."""
    if name is None:
        return "That surface wears no named material (it is the default one)."
    if name is UNKNOWN:
        return "This picture cannot say which material is there. Pick it in the 3D view."
    if name == NOTHING:
        return "There is nothing of the model there. Click on something else."
    return None


def drawing_name(shown: str, known, ground: str | None = None) -> str | None:
    """The drawing's name of a material as the render calls it (``known``: the drawing's names; ``ground``: the material chosen for
    the ground). None when it is one of the render's own, or when two of the drawing are called the same there."""
    from .materials import export_name
    for own in ("studio lawn ", "studio grass "):              # the blades of a lawn
        if shown.startswith(own):
            shown = shown[len(own):]
    if shown == "IngeTrazo ground":
        return ground if ground in known else None
    base, dot, number = shown.rpartition(".")                  # Blender's own way to tell two of the same name apart
    for name in (shown, base if dot and number.isdigit() else None):
        same = [k for k in known if export_name(k) == name] if name else []
        if same:
            return same[0] if len(same) == 1 else None
    return None


def under(viewport, camera, pixel_of, ground: str | None = None):
    """The material of the face the 3D view would pick from ``camera``: its name, None for a face with none, ``NOTHING`` where no face
    is (``ground``, looking down, when the render has one). ``pixel_of(ratio)`` gives the view's pixel. Nothing is drawn, and the view's own camera is back at the end."""
    from core.group import effective_material
    from core.materials import effective_attrs
    from tools.paint import clicked_back_side
    from . import view_camera
    from .live import _copy_camera
    own, seen = viewport.camera, _copy_camera(camera)
    ratio = view_camera.frame_ratio(seen)                      # (of the shape the view had for that picture)
    seen.set_aspect(max(1, viewport.width()), max(1, viewport.height()))
    x, y = pixel_of(ratio)

    def forget():
        for memo in _MEMOS:                                    # (kept by place and direction only: not by the angle of view)
            if getattr(viewport, memo, None) is not None:
                setattr(viewport, memo, None)
    viewport.camera = seen
    forget()
    try:
        # as the snaps read it: also what is outside a group open for editing
        pick = getattr(viewport, "pick_face_inference", None) or viewport.pick_face_any
        face, place = pick(x, y)
        if face is None:
            _eye, way = viewport._pixel_to_ray(x, y) if ground else (None, None)
            return ground if way is not None and way.z() < -1e-4 else NOTHING
        attrs = effective_attrs(face.attrs, effective_material(place))
        if clicked_back_side(viewport, face, place, x, y):
            back = face.attrs.get("back")
            if isinstance(back, dict) and back.get("mat"):
                attrs = back
        return attrs.get("mat") or None
    finally:
        viewport.camera = own
        forget()
