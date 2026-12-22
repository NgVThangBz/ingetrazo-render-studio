# SPDX-License-Identifier: GPL-3.0-or-later
"""«Load…» with a .blend file: its materials (or its lights) brought into the drawing as if they had been edited in Blender.

A Blender without a window reads the file (``blender/import_blend.py``: it never opens it, so no script of it
runs) and answers with a package per material: a small .blend with that material and its pictures. The material's
settings keep the package under ``"blender"``, exactly as «Edit in Blender…» leaves it: the render uses it as it is,
the editor says so and hides its own settings, and «Edit in Blender…» opens it. A light comes as Render Studio's own;
only one with something those have not (nodes, say) brings its package.
"""
from __future__ import annotations

import json
import logging
import re
import shutil
import tempfile
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, Signal
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QVBoxLayout)

from . import materials as M
from .i18n import tr

_log = logging.getLogger(__name__)
SCRIPT = Path(__file__).parent / "blender" / "import_blend.py"
EXTENSION = ".blend"


def is_blend(path) -> bool:
    return Path(str(path)).suffix.lower() == EXTENSION


def _flat_picture(rgb) -> bytes:
    """A small picture of one colour."""
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QColor, QImage
    img = QImage(16, 16, QImage.Format_RGB32)
    img.fill(QColor.fromRgbF(*rgb))
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def to_material(item):
    """``(Material, Render Studio settings)`` of a material taken from a .blend. IngeTrazo shows its picture, one metre
    wide to start with, or its colour. A material without a picture of its colour but with others (a normal map)
    gets one of a flat colour: only a face with a picture has the coordinates they are laid with."""
    from core.materials import Material
    from core.texture import cache_image
    rgb = tuple(max(0.0, min(1.0, float(c))) for c in item["color"][:3])
    name = (item.get("name") or "").strip() or "Material"
    texture = None
    if item.get("picture"):
        src = Path(item["picture"])
        path = cache_image(src.read_bytes(), "blend-" + src.name, "imported")
        texture = {"path": str(path), "sw": 1.0, "sh": round(max(0.01, float(item.get("ratio") or 1.0)), 3)}
    elif item.get("uvs"):
        texture = {"path": str(cache_image(_flat_picture(rgb), "blend-colour.png", "imported")), "sw": 1.0, "sh": 1.0}
    glass = float(item.get("transmission") or 0.0) >= 0.5
    opacity = float(item.get("alpha", 1.0))
    if glass:
        opacity = min(opacity, 1.0 - M.DEFAULT_TRANSPARENCY["glass"])
    spec = dict(M.DEFAULT)
    for key, hi in (("roughness", 1.0), ("metallic", 1.0), ("glow", 50.0)):
        spec[key] = round(max(0.0, min(hi, float(item.get(key, spec[key])))), 3)
    if glass:
        spec["type"] = "glass"
    spec["blender"] = item["package"]
    return Material(name, color=None if texture else rgb, texture=texture,
                    opacity=round(max(0.02, opacity), 3) if opacity < 0.999 else None), spec


def to_lights(items) -> list:
    """The lights taken from a .blend as Render Studio's own, where they were in it."""
    from . import blender_edit as BE
    out = []
    for item in items:
        for lt in BE.lights_from_blender([], [dict(item, id="")]):
            # its own name; the one Blender gives by itself («Spot», «Area.001») says nothing its kind does not
            plain = re.fullmatch(r"(Light|Point|Spot|Area|Sun)([ .]\d+)?", item["name"])
            out.append(dict(lt, name="" if plain else item["name"]))
    return out


def moved_to(lights, point) -> list:
    """``lights`` as they were among themselves, their middle over ``point`` and the floor of their file (its zero) at
    its height. A sun lights from everywhere, so its place does not count for the middle."""
    placed = [lt for lt in lights if lt["type"] != "sun"] or lights
    xs, ys = ([lt["pos"][i] for lt in placed] for i in (0, 1))
    move = (point[0] - (min(xs) + max(xs)) / 2, point[1] - (min(ys) + max(ys)) / 2, point[2])
    return [dict(lt, pos=[a + b for a, b in zip(lt["pos"], move)]) for lt in lights]


def remarks(items) -> str:
    """What the person should know of what was taken: '' when it all came as it was."""
    said = []
    missing = sorted({m for i in items for m in i.get("missing") or ()}, key=str.lower)
    if missing:
        said.append(tr("Pictures not found: {names}.", names=", ".join(missing[:3]) + ("…" if len(missing) > 3 else "")))
    if any(i.get("reduced") for i in items):
        said.append(tr("Its pictures were reduced to 2048 pixels, so the drawing stays light."))
    if any(i.get("drivers") for i in items):
        said.append(tr("Values driven by a script stay fixed."))
    return " ".join(said)


class ChooseDialog(QDialog):
    """Which of the file's materials or lights: several with «Load…», one to replace another."""

    def __init__(self, parent, file_name, names, several=True, kind="materials"):
        super().__init__(parent)
        lights = kind == "lights"
        self.setWindowTitle(tr("Load a light") if lights else tr("Load a material"))
        self.resize(360, 420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        label = QLabel(tr("{file} has {n} lights. Choose which to load:", file=file_name, n=len(names)) if lights else
                       tr("{file} has {n} materials. Choose which to load:", file=file_name, n=len(names)))
        label.setWordWrap(True)
        lay.addWidget(label)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        lay.addWidget(self.search)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection if several else QAbstractItemView.SingleSelection)
        if several:
            self.list.setToolTip(tr("Ctrl or Shift and a click choose several."))
        for name in sorted(names, key=str.lower):
            self.list.addItem(QListWidgetItem(name))
        self.list.setCurrentRow(0)
        self.list.itemDoubleClicked.connect(lambda _i: self.accept())
        lay.addWidget(self.list, 1)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Load"))
        self.buttons.button(QDialogButtonBox.Cancel).setText(tr("Cancel"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.list.itemSelectionChanged.connect(self._enable)
        lay.addWidget(self.buttons)

    def _enable(self):
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(bool(self.chosen()))

    def _filter(self, text):
        words = text.casefold().split()
        for i in range(self.list.count()):
            item = self.list.item(i)
            hide = not all(w in item.text().casefold() for w in words)
            item.setHidden(hide)
            if hide:
                item.setSelected(False)                # what is not seen is not loaded
        self._enable()

    def chosen(self) -> list:
        return [self.list.item(i).text() for i in range(self.list.count()) if self.list.item(i).isSelected()]


class BlendImport(QObject):
    """One .blend being read. ``done(items)`` with what was taken; ``failed(text)``; ``stopped()`` when the person
    chose none. The window stays usable meanwhile."""
    done = Signal(list)
    failed = Signal(str)
    stopped = Signal()

    def __init__(self, found, path, parent=None, *, several=True, choose=None, kind="materials"):
        super().__init__(parent)
        self.found, self.path, self.several = found, Path(path), several
        self.kind = kind                                 # or "lights"
        self.choose = choose or self._ask                # (tests answer for the person)
        self.folder = None
        self._proc = None
        self._over = False

    def _ask(self, names):
        dlg = ChooseDialog(self.parent(), self.path.name, names, self.several, self.kind)
        return dlg.chosen() if dlg.exec() == QDialog.Accepted else []

    def start(self) -> None:
        self.folder = Path(tempfile.mkdtemp(prefix="rs-import-"))
        self._run()

    def _run(self, names=None) -> None:
        from .blender_session import BlenderSession
        out = self.folder / ("list.json" if names is None else "taken.json")
        args = [*self.found.command[1:], "-b", "--factory-startup", "--disable-autoexec", "--python", str(SCRIPT), "--",
                *(["lights"] if self.kind == "lights" else []), str(self.path), str(out)]
        if names is not None:
            chosen = self.folder / "names.json"
            chosen.write_text(json.dumps(names), encoding="utf-8")
            args.append(str(chosen))
        proc = self._proc = QProcess(self)
        proc.setProcessEnvironment(BlenderSession._env())
        proc.setProcessChannelMode(QProcess.MergedChannels)
        proc.finished.connect(lambda _c, _s, p=proc: self._read(p, out, names is None))
        proc.errorOccurred.connect(lambda e: self._end(self.failed, tr("Blender did not start."))
                                   if e == QProcess.FailedToStart else None)
        proc.start(self.found.command[0], args)

    def _read(self, proc, out, listing) -> None:
        if self._over:
            return
        said = bytes(proc.readAll()).decode("utf-8", "replace")
        try:
            answer = json.loads(out.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _log.warning("no answer about %s: %s", self.path.name, said[-2000:])
            answer = {"error": ""}
        if "error" in answer:
            _log.warning("%s not read: %s", self.path.name, answer["error"])
            self._end(self.failed, tr("Could not read {name}. It may be damaged, or saved by a newer Blender than the "
                                      "one Render Studio uses.", name=self.path.name))
        elif answer.get("taken"):
            self._end(self.done, answer["taken"])
        elif not answer.get(self.kind):
            self._end(self.failed, tr("{name} has no lights.", name=self.path.name) if self.kind == "lights" else
                      tr("{name} has no materials.", name=self.path.name))
        elif not listing or "taken" in answer:
            _log.warning("%s: nothing taken: %s", self.path.name, said[-2000:])
            self._end(self.failed, tr("Could not read the Blender file."))
        else:
            names = self.choose(answer[self.kind])
            if self._over:
                return
            if names:
                self._run(names)
            else:
                self._end(self.stopped)

    def _end(self, signal, *args) -> None:
        if self._over:
            return
        self._over = True
        signal.emit(*args)
        shutil.rmtree(self.folder, ignore_errors=True)
        self.deleteLater()

    def stop(self) -> None:
        """Forget it (the window closes, another file is asked for)."""
        if self._over:
            return
        self._over = True
        if self._proc is not None and self._proc.state() != QProcess.NotRunning:
            self._proc.kill()
            self._proc.waitForFinished(2000)
        shutil.rmtree(self.folder, ignore_errors=True)
        self.deleteLater()
