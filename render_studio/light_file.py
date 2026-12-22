# SPDX-License-Identifier: GPL-3.0-or-later
"""A light in a file of its own (``.iglight``), to use it in another drawing or on another computer.

It is to a light what IngeTrazo's ``.igmat`` is to a material, one file with all it needs, a ZIP::

    light.json      {"format": 1, "name": "…", "light": {…, "ies": "profiles/<file>"}}
    profiles/       the light's photometric profile (.ies), as it is

with no place in the light (``id``, ``pos``, ``on``): it gets them where it is put. The Library keeps the same
file; the ``.rslight`` of before (the JSON by itself, its profile beside it) is still read."""
from __future__ import annotations

import hashlib
import json
import os
import zipfile
from pathlib import Path

from . import lights as L

SUFFIX = ".iglight"
OLD_SUFFIX = ".rslight"
FORMAT = 1                                       # the newest this version reads
_OLD_FORMAT = "render-studio-light"
_DOC = "light.json"
_PROFILES = "profiles/"
_PLACE = ("id", "pos", "on")                     # what a light in a drawing has and one in a file has not
_MAX = 64 << 20                                  # (a light edited in Blender carries its .blend)
_MAX_IES = 4 << 20


def write(path, light: dict, name: str) -> Path:
    path = Path(path)
    if path.suffix.lower() != SUFFIX:
        path = path.with_name(path.name + SUFFIX)
    data = {k: v for k, v in light.items() if k not in _PLACE}
    data["name"] = name
    ies, profile = data.pop("ies", "") or "", None
    if ies and Path(ies).is_file():
        profile = Path(ies).read_bytes()
        data["ies"] = _PROFILES + Path(ies).name
    # beside it first, then over it: a failure half way leaves the file that was there
    part = path.with_name(path.name + ".part")
    try:
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(_DOC, json.dumps({"format": FORMAT, "name": name, "light": data}, indent=1, ensure_ascii=False))
            if profile is not None:
                zf.writestr(data["ies"], profile)
        os.replace(part, path)
    except OSError:
        part.unlink(missing_ok=True)
        raise
    return path


def read(path) -> dict | None:
    """The light in the file, or None when it is not one."""
    path = Path(path)
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as zf:
                return _read_zip(zf, path)
        return _read_old(path)
    except (OSError, ValueError, KeyError, RuntimeError, NotImplementedError, zipfile.BadZipFile):
        return None


def _read_zip(zf, path: Path) -> dict | None:
    if zf.getinfo(_DOC).file_size > _MAX:
        return None
    data = json.loads(zf.read(_DOC).decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("format"), int) or data["format"] > FORMAT:
        return None
    light = _light(data, path)
    if light is None:
        return None
    member, light["ies"] = str(light.get("ies") or ""), ""
    if member.startswith(_PROFILES) and member in zf.namelist() and zf.getinfo(member).file_size <= _MAX_IES:
        light["ies"] = _keep_profile(zf.read(member), member)
    return L.clean_light(light)


def _read_old(path: Path) -> dict | None:
    if path.stat().st_size > _MAX:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    light = _light(data, path) if isinstance(data, dict) and data.get("format") == _OLD_FORMAT else None
    if light is None:
        return None
    ies = str(light.get("ies") or "")
    light["ies"] = str(path.parent / ies) if ies and ies == Path(ies).name and ":" not in ies else ""
    return L.clean_light(light)


def _light(data: dict, path: Path) -> dict | None:
    light = data.get("light")
    if not isinstance(light, dict) or light.get("type") not in L.TYPES:
        return None
    light = {k: v for k, v in light.items() if k not in _PLACE}
    light["name"] = str(data.get("name") or light.get("name") or path.stem)
    return light


def profiles_dir() -> Path:
    """Where the profiles that came inside a file stay: a drawing keeps the path of its lights' profiles, so not a
    temporary folder."""
    from PySide6.QtCore import QStandardPaths
    base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    return Path(base or Path.home() / ".ingetrazo") / "render_studio" / "light_profiles"


def _keep_profile(data: bytes, member: str) -> str:
    """The profile as a file (the same one for the same content), or "" when it cannot be written."""
    name = "".join(c for c in member.replace("\\", "/").rsplit("/", 1)[-1] if c.isalnum() or c in " ._-").strip(" .")
    if not name.lower().endswith(".ies"):
        name += ".ies"
    try:
        folder = profiles_dir()
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{hashlib.sha1(data).hexdigest()[:12]}-{name[-80:]}"
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
        return str(target)
    except OSError:
        return ""
