# SPDX-License-Identifier: GPL-3.0-or-later
"""A light in a file of its own (``.rslight``), to use it in another drawing or on another computer: the same file the
Library keeps, so each opens the other's. A light's profile (.ies) goes beside it."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import lights as L

SUFFIX = ".rslight"
FORMAT = "render-studio-light"
_PLACE = ("id", "pos", "on")                     # what a light in a drawing has and one in a file has not
_MAX = 64 << 20


def write(path, light: dict, name: str) -> Path:
    path = Path(path)
    if path.suffix.lower() != SUFFIX:
        path = path.with_name(path.name + SUFFIX)
    data = {k: v for k, v in light.items() if k not in _PLACE}
    ies = data.pop("ies", "") or ""
    if ies and Path(ies).is_file():
        target = path.with_name(Path(ies).name)
        if Path(ies).resolve() != target.resolve():
            if target.exists() and target.read_bytes() != Path(ies).read_bytes():      # another light's: left alone
                target = path.with_name(f"{path.stem}-{Path(ies).name}")
            shutil.copyfile(ies, target)
        data["ies"] = target.name
    data["name"] = name
    path.write_text(json.dumps({"format": FORMAT, "version": 1, "name": name, "light": data}, indent=1,
                               ensure_ascii=False), encoding="utf-8")
    return path


def read(path) -> dict | None:
    """The light in the file, or None when it is not one."""
    path = Path(path)
    try:
        if path.stat().st_size > _MAX:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    light = data.get("light") if isinstance(data, dict) and data.get("format") == FORMAT else None
    if not isinstance(light, dict) or light.get("type") not in L.TYPES:
        return None
    light = {k: v for k, v in light.items() if k not in _PLACE}
    light["name"] = str(data.get("name") or light.get("name") or path.stem)
    ies = str(light.get("ies") or "")
    light["ies"] = str(path.parent / ies) if ies and ies == Path(ies).name and ":" not in ies else ""
    return L.clean_light(light)
