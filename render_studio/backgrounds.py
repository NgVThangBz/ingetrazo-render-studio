# SPDX-License-Identifier: GPL-3.0-or-later
"""Which pictures the lists of backgrounds (the 360° panoramas and the fixed pictures) offer.

A list has the person's FAVOURITES, which are there in every drawing, and the pictures THIS drawing uses: the one in its
settings and those its scenes were saved with. A picture that was only tried is not kept anywhere, so the lists do not fill
up. No picture is copied: a drawing and the favourites hold where each file is.

Before there were favourites, the lists kept the last six pictures chosen: those start as favourites, so none is lost.
"""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QSettings

_SETTINGS = "render_studio/"
KINDS = ("hdri", "backdrop")                       # as the settings of a drawing call them


def _paths(raw) -> list:
    """The paths in ``raw``, each once (Qt gives a list of one back as plain text)."""
    raw = [raw] if isinstance(raw, str) else raw if isinstance(raw, (list, tuple)) else []
    return list(dict.fromkeys(p for p in raw if isinstance(p, str) and p))


def favourites(kind: str) -> list:
    """The favourite pictures of ``kind``, in the order they were added (also those whose file is not there now: a disk that
    is not connected must not lose them)."""
    raw = QSettings().value(f"{_SETTINGS}{kind}_favourites", None)
    if raw is None:                                # from before the favourites
        return _paths(QSettings().value(f"{_SETTINGS}{kind}_recent", []))
    try:
        return _paths(json.loads(raw))
    except (TypeError, ValueError):
        return []


def set_favourite(kind: str, path: str, on: bool) -> None:
    kept = [p for p in favourites(kind) if p != path]
    QSettings().setValue(f"{_SETTINGS}{kind}_favourites", json.dumps(kept + [path] if on else kept))


def used(kind: str, scene, settings) -> list:
    """The pictures of ``kind`` a drawing uses: in its ``settings`` and in what each of its scenes keeps."""
    blocks = [settings]
    for view in getattr(scene, "saved_views", None) or ():
        blocks.append((getattr(view, "extras", None) or {}).get("render_studio"))
    found = [(b.get(kind) or {}).get("path") for b in blocks if isinstance(b, dict) and isinstance(b.get(kind) or {}, dict)]
    return _paths(found)


def offered(kind: str, scene, settings) -> list:
    """What the list of ``kind`` offers in this drawing: the favourites and what it uses, of the files that are there."""
    return [p for p in _paths(favourites(kind) + used(kind, scene, settings)) if Path(p).is_file()]
