# SPDX-License-Identifier: GPL-3.0-or-later
"""Sliders that change a colour, drawn as a colour scale: at each place of the groove, the colour you get with the handle
there (a material's main colour turned round the wheel, greyer or more vivid, warmer or cooler…). The handle sits on the
colour you get, so the colour is no longer moved blind.

``ColourScaleSlider`` is a plain ``QSlider`` (the same range, signals and value helpers as the others); only its groove is
drawn differently. Who makes it says what colour each value gives (``colour_of``, in the slider's own units).
``ReferenceSlider`` changes a reference colour (``set_reference``: the material's or the picture's main colour), and
``HueSlider`` is the hue's. The panel's own scales are at the end.
"""
from __future__ import annotations

import colorsys
import functools
import os

import numpy as np
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QSlider, QStyle, QStyleOptionSlider

#: When nothing better is known: a plain red, so the hue's groove reads as the colour wheel and the saturation's goes
#: from grey to a clear colour.
DEFAULT_REFERENCE = (0.85, 0.25, 0.2)
#: What «warmer» or «cooler» is shown on: a light grey, the colour a white wall takes.
WHITE_WALL = (0.75, 0.75, 0.75)
_STOPS = 37                     # one stop every 10° over −180…180°: smooth enough, and cheap


def _clip(rgb):
    return tuple(min(1.0, max(0.0, float(c))) for c in rgb[:3])


# -- what each kind of slider does to a colour ---------------------------------------------------------------------------
def hsv_turn(rgb, degrees: float):
    """``rgb`` (floats 0..1) with its hue shifted by ``degrees``, as Blender's Hue/Saturation node does."""
    h, s, v = colorsys.rgb_to_hsv(*_clip(rgb))
    return colorsys.hsv_to_rgb((h + degrees / 360.0) % 1.0, s, v)


def hsv_saturate(rgb, factor: float):
    """``rgb`` with its saturation times ``factor``, as Blender's Hue/Saturation node does."""
    h, s, v = colorsys.rgb_to_hsv(*_clip(rgb))
    return colorsys.hsv_to_rgb(h, min(1.0, s * max(0.0, factor)), v)


def readable(rgb):
    """``rgb`` clear enough for a scale to be read on it: a grey or dark colour (asphalt, concrete) gave a grey or dark
    groove. Its hue is kept, so the scale still says which way each colour goes; a pure grey is the default reference."""
    if rgb is None:
        return None
    h, s, v = colorsys.rgb_to_hsv(*_clip(rgb))
    if s * v >= 0.35:                                    # already a clear colour: as it is
        return rgb
    return DEFAULT_REFERENCE if s < 0.02 else colorsys.hsv_to_rgb(h, max(s, 0.65), max(v, 0.8))


def white_point(kelvin: float, base: float = 5500.0):
    """What a white wall lit at ``base`` kelvin looks like when the picture's white balance is ``kelvin``: higher is warmer
    (the picture takes ``kelvin`` for white, so a light bluer than that reads as white and daylight turns orange)."""
    from .lights import kelvin_to_rgb
    a, b = kelvin_to_rgb(base), kelvin_to_rgb(kelvin)
    rgb = [x / max(y, 1e-3) for x, y in zip(a, b)]
    top = max(rgb)
    return tuple(WHITE_WALL[0] * c / top for c in rgb)


# -- reading a picture's main colour -------------------------------------------------------------------------------------
def main_colour(pixels) -> tuple[float, float, float] | None:
    """The colour that stands for ``pixels`` (an array of 8-bit RGB or RGBA, …×3 or …×4): the mean of its most colourful
    quarter, so a brick wall with grey joints reads as brick, not as a muddy mean. ``None`` when there are no pixels."""
    a = np.asarray(pixels)
    a = a.reshape(-1, a.shape[-1])[:, :3]
    if a.size == 0:
        return None
    if len(a) > 20000:                                   # a big material: a sample is as good
        a = a[:: len(a) // 20000 + 1]
    a = a.astype(np.float32) / 255.0
    chroma = a.max(1) - a.min(1)
    keep = chroma >= np.quantile(chroma, 0.75)
    return tuple(float(c) for c in a[keep].mean(0))


def main_colour_of_file(path, size: int = 64):
    """``main_colour`` of a picture file, read small; ``None`` when it can't be read. Kept while the file stays the same."""
    try:
        stamp = os.stat(path).st_mtime_ns
    except OSError:
        return None
    return _main_colour_of_file(str(path), stamp, size)


@functools.lru_cache(maxsize=64)
def _main_colour_of_file(path, _stamp, size):
    from PySide6.QtGui import QImage
    img = QImage(str(path))
    if img.isNull():
        return None
    img = img.scaled(size, size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_RGB888)
    w, h, line = img.width(), img.height(), img.bytesPerLine()
    raw = np.frombuffer(img.constBits(), np.uint8, count=line * h).reshape(h, line)[:, : w * 3]
    return main_colour(raw.reshape(h, w, 3))


# -- the sliders ---------------------------------------------------------------------------------------------------------
class ColourScaleSlider(QSlider):
    """A horizontal slider whose groove is a colour scale: ``colour_of(units)`` gives the colour (floats 0..1) at a value in
    the slider's own units. ``units(raw)`` turns the slider's raw value into them: by default the ``lo``/``hi`` properties
    of :func:`widgets.slider` when it has them, else the raw value itself."""

    GROOVE = 5                  # px: the coloured groove's height when the style's own can't be measured
    _measured: dict = {}        # (style, height, background) → the height of a plain slider's groove

    def __init__(self, colour_of=None, units=None, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.colour_of = colour_of or (lambda _u: WHITE_WALL)
        if units is not None:
            self.units = units

    def units(self, raw: int) -> float:
        lo, hi = self.property("lo"), self.property("hi")
        if lo is None or hi is None:
            return float(raw)
        return float(lo) + (float(hi) - float(lo)) * raw / max(1, self.maximum())

    def colour_at(self, raw: int) -> QColor:
        """The colour with the slider at ``raw``."""
        return QColor.fromRgbF(*_clip(self.colour_of(self.units(raw))))

    def twin(self) -> "ColourScaleSlider":
        """Another slider with the same scale (the Expert page's mirror of this one)."""
        other = ColourScaleSlider(lambda u: self.colour_of(u), lambda raw: self.units(raw))
        other.setRange(self.minimum(), self.maximum())
        return other

    def _span(self, opt) -> tuple[float, float, float, float]:
        """Where the handle's middle is at the lowest and at the highest value, and where the groove starts and ends."""
        style = self.style()
        groove = style.subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)
        handle = style.subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
        half = handle.width() / 2.0
        return groove.left() + half, groove.left() + groove.width() - half, groove.left(), groove.left() + groove.width()

    def groove_height(self) -> int:
        return self.groove_place()[1]

    def groove_place(self) -> tuple[int, int]:
        """Where the other sliders' groove is (its top row and its height): a plain slider of the same height is drawn once
        (per style, height and background) and its groove measured, so the coloured ones match whatever style the program has."""
        bg = self.palette().window().color().name()
        key = (self.style().name(), self.height(), bg)
        if key not in self._measured:
            from PySide6.QtGui import QImage
            plain = QSlider(Qt.Horizontal)
            plain.setRange(0, 100)
            plain.setValue(0)                            # the handle on the left: the right of the groove is bare
            plain.setStyle(self.style())
            plain.setPalette(self.palette())
            plain.resize(120, max(self.height(), plain.sizeHint().height()))
            img = QImage(plain.size(), QImage.Format_ARGB32)
            img.fill(self.palette().window().color())
            plain.render(img)
            col, back = int(img.width() * 0.8), img.pixel(0, 0)
            rows = [y for y in range(img.height()) if img.pixel(col, y) != back]
            thick = (rows[-1] - rows[0] + 1) if rows else 0
            if 2 <= thick <= 12 and plain.height() == self.height():
                self._measured[key] = (rows[0], thick)
            else:
                self._measured[key] = ((self.height() - self.GROOVE) // 2, self.GROOVE)
        return self._measured[key]

    def paintEvent(self, ev):                    # noqa: N802 - Qt naming
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        x0, x1, g0, g1 = self._span(opt)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.35)
        grad = QLinearGradient(x0, 0, x1, 0)
        lo, hi = self.minimum(), self.maximum()
        for i in range(_STOPS):
            t = i / (_STOPS - 1)
            grad.setColorAt(t, self.colour_at(int(round(lo + (hi - lo) * t))))
        top, h = self.groove_place()
        rect = QRectF(g0 + 0.5, top + 0.5, g1 - g0 - 1.0, h - 1.0)          # where the plain sliders' groove is, pen included
        p.setPen(QPen(self.palette().mid().color(), 1))
        p.setBrush(grad)
        p.drawRoundedRect(rect, h / 2.0, h / 2.0)
        p.setOpacity(1.0)
        p.end()
        opt.subControls = QStyle.SC_SliderHandle        # the style draws only the handle, over the scale
        p = QPainter(self)
        self.style().drawComplexControl(QStyle.CC_Slider, opt, p, self)
        p.end()


class ReferenceSlider(ColourScaleSlider):
    """A colour scale over what a reference colour becomes: ``change(reference, units)`` (``hsv_turn``, ``hsv_saturate``…).
    The reference is the material's or the picture's main colour (``set_reference``)."""

    def __init__(self, change, units=None, default=DEFAULT_REFERENCE, parent=None):
        super().__init__(lambda u: self.change(self.reference, u), units, parent)
        self.change, self.default = change, default
        self.reference = default

    def set_reference(self, rgb) -> None:
        """The colour the scale changes (floats 0..1); ``None``: the default one."""
        self.reference = tuple(float(c) for c in rgb[:3]) if rgb else self.default
        self.update()


class HueSlider(ReferenceSlider):
    """The hue's slider: the reference colour turned round the wheel (``turn``: Blender's hue shift by default)."""

    def __init__(self, turn=hsv_turn, units=None, parent=None):
        super().__init__(turn, units, parent=parent)

    @property
    def turn(self):
        return self.change


# -- the scales of the panel's own settings ------------------------------------------------------------------------------
def panel_scale(key: str):
    """The colour scale of one of the panel's settings (a ``presets.SLIDERS`` name or a ``params`` key), or ``None`` when
    it doesn't change colours. Indicative: the picture is made by Blender, so it is shown on a white wall or a plain red.
    The white balance's directions were checked in Blender 5.3: a higher temperature warms, a higher tint is magenta."""
    if key == "saturation":                              # the picture's saturation: ×0 grey … ×1.6
        return lambda u: hsv_saturate(DEFAULT_REFERENCE, u)
    if key == "warmth":                                  # adds 1500 K a step to the white balance (panel.apply_fine_light)
        return lambda u: white_point(5500.0 + 1500.0 * u)
    if key == "image.kelvin":                            # the white balance itself: higher is warmer
        return lambda u: white_point(u)
    if key == "image.tint":                              # Blender's white-balance tint, on top of its own 10
        return lambda u: _clip(tuple(c * (1 + k * 0.004 * u) for c, k in zip(WHITE_WALL, (1, -1, 1))))
    return None


def scale_slider(key: str):
    """A ``ColourScaleSlider`` for ``key`` when it changes colours (see ``panel_scale``), else ``None``."""
    scale = panel_scale(key)
    return ColourScaleSlider(scale) if scale else None
