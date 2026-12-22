# SPDX-License-Identifier: GPL-3.0-or-later
"""The Lights tab of Render Studio's panel.

The list shows every light of the document: Render Studio's own (free, and
those on objects — a floor lamp, a wall light, every copy of a component)
and the Render tab's. The tick switches one on or off. Under it, the chosen
light's settings, which change with its kind:

* point — power, colour, size of the bulb;
* spot — the same, its cone's angle and soft edge, and where it aims;
* area — shape (square, rectangle, disc, ellipse), size, spread, and where it faces;
* sun — strength in W/m², colour, the disc's size, and where it comes from.

New lights are placed with a click in the 3D view: on a face, a point light
sits a hand away from it and spots and areas shine away from it (a downlight
on a ceiling shines down). Each is an object of the drawing (:mod:`light_object`),
to move, turn and copy with IngeTrazo's own tools; with «On the object clicked» the
light goes on that object instead and moves, turns and copies with it.

Every change is one undo step, once the control is let go (:mod:`settle`).
"""
from __future__ import annotations

from .i18n import tr, translate_on_show  # noqa: F401

import logging
import os
from pathlib import Path

from PySide6.QtCore import QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QColorDialog, QComboBox, QDialog,
                               QDoubleSpinBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QMenu, QScrollArea, QSizePolicy, QSpinBox, QStyle, QTabBar, QToolButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from . import colour_scale, icons, settle, wheel_guard, widgets
from . import blender_edit as BlenderEdit
from . import material_view as MV
from .material_preview import MaterialPreview
from . import blend_import, library_link, light_file
from .sample_pane import SampleSplitter, SampleView
from . import light_object, light_ops as ops, light_view, lights as L

_SETTINGS = "render_studio/lights_"
_log = logging.getLogger(__name__)
#: The finer settings: out of the Light tab until their eye is opened (the Expert tab has them all).
_HIDDEN = {"p_beam", "p_field", "p_peak", "p_up", "p_oval", "name", "radius", "spot_blend", "spread", "sun_angle", "spin", "aim", "pos", "ies", "attach", "detach"}
#: What stays in view of a light edited in Blender: its name and its place.
_PROXY_KEEPS = {"name", "pick", "aim", "pos", "as_object"}
_ICON = 28                                       # px: a light's little picture in the list, as a material's
#: The window's own measures, those of the materials window.
_MARGIN, _GAP, _TOP_ROW = 10, 6, 28
#: The rendered sample of a light, and where each kind hangs in its little room.
_SAMPLE_SIZE = (420, 230)
_SAMPLE_PLACE = {"point": (0.0, 0.45, 1.5), "spot": (0.0, 0.5, 2.3), "area": (0.0, 0.45, 2.3), "sun": (0.0, 0.0, 3.0)}


def sample_light(lt: dict) -> dict:
    """The light as the sample's room shows it: its own kind, strength, colour, size and tilt, hung at the room's
    own place and turned to the back wall (moving it or turning it round does not change the sample; the sun comes
    from one side)."""
    out = dict(lt)
    out.pop("blender", None)
    _heading, tilt = L.angles_from_aim(lt["dir"])
    out["pos"] = list(_SAMPLE_PLACE[lt["type"]])
    out["dir"] = L.aim_from_angles(40.0 if lt["type"] == "sun" else 0.0, tilt)
    out["on"], out["name"], out["id"] = True, "sample", "sample"
    return out
KIND_LABEL = {"point": "Point light", "spot": "Spot", "area": "Area light", "sun": "Sun"}
SECTION = {"free": "Lights", "object": "On objects", "tab": "From IngeTrazo's Render tab"}
IES_FILTER = "IES profiles (*.ies *.IES)"


def _light_icon(lt: dict) -> QIcon:
    """The light in the list: its colour, with its kind over it."""
    pix = QPixmap(_ICON * 2, _ICON * 2)
    pix.setDevicePixelRatio(2.0)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setOpacity(1.0 if lt["on"] else 0.35)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor.fromRgbF(*[min(1.0, max(0.0, float(c))) for c in lt["color"]]))
    p.drawRoundedRect(1, 1, _ICON - 2, _ICON - 2, 3, 3)
    icons.icon("light_" + lt["type"]).paint(p, 5, 5, _ICON - 10, _ICON - 10)
    p.end()
    return QIcon(pix)


def _icon_button(icon: str, tip: str) -> QToolButton:
    """A flat button with only its drawing (the words are its tip)."""
    b = QToolButton()
    b.setIcon(icons.icon(icon))
    b.setIconSize(QSize(18, 18))
    b.setFixedSize(34, 28)
    b.setToolTip(tip)
    return b


def _narrow(w, least: int = 48):
    """A number box as narrow as the tray needs: Qt sizes it for its widest value
    (a range of ±1 000 000 asks for a lot), and a row of them would overflow."""
    w.setMinimumWidth(least)
    w.setSizePolicy(QSizePolicy.Ignored, w.sizePolicy().verticalPolicy())
    return w


def _spin(lo, hi, decimals, step, suffix="", tip=""):
    s = QDoubleSpinBox()
    s.setRange(lo, hi)
    s.setDecimals(decimals)
    s.setSingleStep(step)
    s.setSuffix(suffix)
    s.setKeyboardTracking(False)        # one change when the typing ends, not one per digit
    s.setToolTip(tip)
    return _narrow(s)


def kelvin_name(k: int) -> str:
    for top, name in ((1900, "candle"), (2400, "very warm (sodium, flame)"), (3000, "warm white (home)"),
                      (3600, "soft white"), (4500, "neutral white (office)"), (5600, "daylight"),
                      (7000, "cool daylight"), (99999, "blue sky")):
        if k <= top:
            return name
    return ""


class PolarView(QWidget):
    """The profile's polar diagram, as a lamp's data sheet draws it: how much light goes each way, straight ahead
    being down. The full line is the beam along (C0), the dashed one across (C90)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(130)
        self.setToolTip("The polar diagram of the profile, from its real figures: how much light goes each way. Down is "
                        "where the light looks; the dashed line is the beam across.")
        self._grid = None

    def set_grid(self, grid) -> None:
        self._grid = grid
        self.setVisible(grid is not None)
        self.update()

    def paintEvent(self, _ev):  # noqa: N802
        import math
        from PySide6.QtCore import QPointF, QRectF
        from PySide6.QtGui import QPen, QPolygonF
        grid = self._grid
        if grid is None:
            return
        vert, horiz, cd = grid["vertical"], grid["horizontal"], grid["candela"]
        top = max(max(row) for row in cd) or 1.0
        back = any(c > 0.02 * top for row in cd for v, c in zip(vert, row) if v > 95.0)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        reach = min(w / 2.0 - 6, h / 2.0 - 6 if back else h - 14.0)
        c = QPointF(w / 2.0, h / 2.0 if back else 7.0)
        ink = self.palette().windowText().color()
        faint = QColor(ink)
        faint.setAlpha(55)
        p.setPen(QPen(faint, 1.0))
        for part in (0.5, 1.0):
            r = QRectF(c.x() - reach * part, c.y() - reach * part, 2 * reach * part, 2 * reach * part)
            p.drawEllipse(r) if back else p.drawArc(r, 180 * 16, 180 * 16)
        for deg in range(0, 360 if back else 181, 30):
            a = math.radians(deg if back else deg - 90)
            p.drawLine(c, QPointF(c.x() + reach * math.sin(a), c.y() + reach * math.cos(a)))

        def curve(k):
            half = [(math.radians(v), reach * i / top) for v, i in zip(vert, cd[k])]
            pts = [QPointF(c.x() + r * math.sin(a), c.y() + r * math.cos(a)) for a, r in half]
            return QPolygonF(pts + [QPointF(2 * c.x() - q.x(), q.y()) for q in reversed(pts)])
        accent = icons._accent()
        across = min(range(len(horiz)), key=lambda i: abs(horiz[i] - 90.0))
        if len(horiz) > 1 and abs(horiz[across] - 90.0) < 20.0:
            p.setPen(QPen(ink, 1.3, Qt.DashLine))
            p.drawPolyline(curve(across))
        p.setPen(QPen(accent, 1.8))
        fill = QColor(accent)
        fill.setAlpha(45)
        p.setBrush(fill)
        p.drawPolygon(curve(0))
        p.end()


class LightPreview(QWidget):
    """A small drawing of the chosen light: its kind, its colour, how bright and how wide it shines,
    over a wall and a floor. Not a render: just enough to see what the settings do."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setToolTip(tr("A sketch of the light: its kind, colour, brightness and beam. The render shows the real thing."))
        self._lt = None

    def set_light(self, lt) -> None:
        self._lt = dict(lt) if lt else None
        self.update()

    def paintEvent(self, ev):  # noqa: N802
        from PySide6.QtCore import QPointF, QRectF
        from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen, QPolygonF, QRadialGradient
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(34, 36, 40))
        floor = int(h * 0.78)
        p.fillRect(0, floor, w, h - floor, QColor(52, 54, 58))
        lt = self._lt
        if not lt:
            p.end()
            return
        r, g, b = lt.get("color") or (1.0, 1.0, 1.0)
        base = QColor.fromRgbF(min(1, r), min(1, g), min(1, b))
        try:
            watts = L.blender_watts(lt)
        except Exception:  # noqa: BLE001
            watts = 100.0
        # brightness on a soft log scale: a candle to a floodlight
        import math
        level = max(0.15, min(1.0, 0.25 + 0.2 * math.log10(max(watts, 1e-3) + 1.0))) if lt["type"] != "sun" \
            else max(0.25, min(1.0, 0.3 + 0.25 * math.log10(max(lt["power"], 1e-3) + 1.0)))
        kind = lt["type"]
        cx = w / 2
        if kind == "sun":
            top = QPointF(cx, 14)
            beam = QPolygonF([QPointF(cx - 46, 14), QPointF(cx + 46, 14), QPointF(cx + 86, floor), QPointF(cx - 86, floor)])
            grad = QLinearGradient(0, 14, 0, floor)
            c1, c2 = QColor(base), QColor(base)
            c1.setAlphaF(0.55 * level)
            c2.setAlphaF(0.12 * level)
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(grad))
            p.drawPolygon(beam)
            p.setBrush(base)
            p.drawEllipse(top, 9, 9)
        elif (grid := L.distribution(lt)) is not None:         # shaped by its profile: how far it shines each way
            top = max(max(row) for row in grid["candela"]) or 1.0
            back = any(c > 0.02 * top for row in grid["candela"] for v, c in zip(grid["vertical"], row) if v > 95.0)
            y, reach = (h * 0.45, h * 0.42) if back else (22.0, floor - 24.0)
            half = [(math.radians(v), reach * c / top) for v, c in zip(grid["vertical"], grid["candela"][0])]
            side = [QPointF(cx + r * math.sin(a), y + r * math.cos(a)) for a, r in half]
            glow = QRadialGradient(QPointF(cx, y), reach)
            c1, c2 = QColor(base), QColor(base)
            c1.setAlphaF(0.75 * level)
            c2.setAlphaF(0.15 * level)
            glow.setColorAt(0, c1)
            glow.setColorAt(1, c2)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(glow))
            p.drawPolygon(QPolygonF(side + [QPointF(2 * cx - q.x(), q.y()) for q in reversed(side)]))
            p.setBrush(base)
            p.drawEllipse(QPointF(cx, y), 5, 5)
        elif kind == "spot":
            half = max(6.0, min(80.0, lt.get("spot_angle", 45.0) / 2.0))
            spread = (floor - 26) * math.tan(math.radians(half))
            spread = min(spread, w * 0.46)
            grad = QLinearGradient(0, 26, 0, floor)
            c1, c2 = QColor(base), QColor(base)
            c1.setAlphaF(0.6 * level)
            c2.setAlphaF(0.1 * level)
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(grad))
            p.drawPolygon(QPolygonF([QPointF(cx, 26), QPointF(cx - spread, floor), QPointF(cx + spread, floor)]))
            p.setBrush(QColor(200, 200, 205))
            p.drawRoundedRect(QRectF(cx - 11, 14, 22, 12), 3, 3)
        elif kind == "area":
            wide = max(24.0, min(w * 0.7, 30 + 60 * math.sqrt(max(lt.get("size", 0.5), 0.05))))
            grad = QLinearGradient(0, 24, 0, floor)
            c1, c2 = QColor(base), QColor(base)
            c1.setAlphaF(0.5 * level)
            c2.setAlphaF(0.08 * level)
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(grad))
            p.drawPolygon(QPolygonF([QPointF(cx - wide / 2, 24), QPointF(cx + wide / 2, 24),
                                     QPointF(cx + wide / 2 + 26, floor), QPointF(cx - wide / 2 - 26, floor)]))
            p.setBrush(base)
            if lt.get("shape") in ("disc", "ellipse"):
                p.drawEllipse(QRectF(cx - wide / 2, 16, wide, 9))
            else:
                p.drawRect(QRectF(cx - wide / 2, 16, wide, 8))
        else:                                                  # point
            y = floor * 0.42
            rad = floor * 0.7
            glow = QRadialGradient(QPointF(cx, y), rad)
            c1, c2 = QColor(base), QColor(base)
            c1.setAlphaF(0.65 * level)
            c2.setAlphaF(0.0)
            glow.setColorAt(0, c1)
            glow.setColorAt(1, c2)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(glow))
            p.drawEllipse(QPointF(cx, y), rad, rad)
            p.setBrush(base)
            p.drawEllipse(QPointF(cx, y), 7, 7)
        p.setPen(QPen(QColor(150, 150, 155)))
        label = {"point": "Point light", "spot": "Spot", "area": "Area light", "sun": "Sun"}.get(kind, "")
        p.drawText(8, h - 8, tr(label))
        p.end()


class LightEditor(QDialog):
    """The lights window, like the materials one: the list on the left, the chosen light on the right."""

    def __init__(self, tab, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Render Studio — lights"))
        self.resize(820, 700)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN)
        lay.addWidget(tab, 1)
        self.tab = tab
        wheel_guard.watch(self)          # (the wheel scrolls; it changes only a picked field)


class LightsTab(QWidget):
    """The tab. ``app`` is IngeTrazo's ExtensionApp."""

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.view_pick = None               # the light selected in the 3D view
        self._picking = None                # (purpose, kind or preset key)
        self._filling = False
        self._key = None                    # the light the editor shows
        self._hand = settle.Hand(self)
        self._timer = self._hand.settle(self._commit)      # a change is sent once its control is let go, as in Materials
        self._refresh_late = self._hand.settle(self.document_changed)
        st = QSettings()
        self.eyes = MV.Eyes(_SETTINGS + "eyes", _HIDDEN, {})
        self.blocks, self.cards = {}, {}
        self._applies = {}                  # setting -> whether the chosen light has it
        self._proxy = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(_GAP)
        root = QHBoxLayout()
        root.setSpacing(_MARGIN)
        outer.addLayout(root, 1)
        side = QWidget()
        side.setMinimumWidth(200)
        side.setMaximumWidth(300)
        root.addWidget(side, 2)
        self._build_side(side, st)
        right = QVBoxLayout()
        right.setSpacing(_GAP)
        root.addLayout(right, 3)
        self._scroll_room = self.style().pixelMetric(QStyle.PM_ScrollBarExtent) + _GAP
        self._build_head(right)
        page = QWidget()
        page.setStyleSheet(widgets.flat_style())
        self.page = QVBoxLayout(page)
        self.page.setContentsMargins(0, 0, _GAP, 0)
        self.page.setSpacing(6)
        self.editor = page                  # (greyed as a whole when there is nothing to edit)
        self.split = SampleSplitter(self._scroll_room)
        self._build_editor()
        self.page.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(page)
        self.scroll = scroll
        self.split.set_settings(scroll)
        right.addWidget(self.split, 1)
        self._build_foot(right, outer)
        self._hand.watch()
        self._ready = True
        self.set_expert(str(st.value(_SETTINGS + "expert", "false")).lower() == "true")
        self.refresh()

    # -- the window's parts ----------------------------------------------------------------
    def _build_side(self, side, st):
        lay = QVBoxLayout(side)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(_GAP)
        self.search = QLineEdit()
        self.search.setFixedHeight(_TOP_ROW)
        self.search.setPlaceholderText("Search a light…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(lambda _t: self._filter_list())
        lay.addWidget(self.search)
        self.show_box = QCheckBox("Show in the 3D view")
        self.show_box.setToolTip("The lights' figures and beams in the drawing. Hidden, the lights still shine in the render. "
                                 "The figures have a layer of their own, «Render Studio lights»: its eye in the Layers panel "
                                 "does the same.")
        self.show_box.setChecked(str(st.value(_SETTINGS + "show", "true")).lower() in ("true", "1"))
        self.show_box.toggled.connect(self._show_toggled)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tree.setMinimumHeight(110)
        self.tree.currentItemChanged.connect(self._chosen)
        self.tree.itemChanged.connect(self._ticked)
        self.tree.setIconSize(QSize(_ICON, _ICON))
        self.tree.setIndentation(12)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)      # right click: what can be done with that one
        self.tree.customContextMenuRequested.connect(self._list_menu)
        lay.addWidget(self.tree, 1)
        lay.addWidget(self.show_box)
        add = QGridLayout()
        add.setContentsMargins(0, 0, 0, 0)
        add.setSpacing(3)
        self.add_btns = {}
        for i, kind in enumerate(L.TYPES):
            b = MV.tool_button("+ " + {"point": "Point", "spot": "Spot", "area": "Area", "sun": "Sun"}[kind],
                               "light_" + kind,
                               {"point": "A bulb that lights all round. Click where it goes.",
                                "spot": "A cone of light (downlight, track spot, street lamp). Click where it goes: "
                                        "on a ceiling it shines down.",
                                "area": "A glowing rectangle, square or disc (LED panel, tube, window fill). Click "
                                        "a face: it lies on it and shines away from it.",
                                "sun": "Parallel light from far away, in W/m² (a second sun, moonlight). Added "
                                       "over the model."}[kind], under=True)
            b.clicked.connect(lambda _c=False, k=kind: self.begin_add(k))
            self.add_btns[kind] = b
            add.addWidget(b, i // 2, i % 2)
        self.on_object = QCheckBox("On the object clicked")
        self.on_object.setToolTip("The new light goes on the object (group or component) whose face you click: "
                                  "it moves, turns and is copied with it. Off: the light is an object of its own, "
                                  "with a small figure that is not in the render; IngeTrazo's Move, Rotate and copy "
                                  "work on it.")
        self.on_object.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.on_object.setChecked(str(st.value(_SETTINGS + "on_object", "false")).lower() in ("true", "1"))
        self.on_object.toggled.connect(lambda on: QSettings().setValue(_SETTINGS + "on_object", bool(on)))
        lay.addWidget(self.on_object)
        self.ready_btn = MV.tool_button("Ready-made…", "light_spot", "Add a ready-made light: a candle, bulbs, downlights, "
                                        "panels, a moon… Then click where it goes.", under=True)
        self.ready_btn.setPopupMode(QToolButton.InstantPopup)
        ready = QMenu(self.ready_btn)
        for key, kind, label, _v in L.PRESETS:
            ready.addAction(icons.icon("light_" + kind), tr(label)).triggered.connect(
                lambda _c=False, k=key: QTimer.singleShot(0, lambda: self.add_ready(k)))
        self.ready_btn.setMenu(ready)
        self.dup_btn = MV.tool_button("Duplicate", "mat_duplicate", "A copy of the chosen light, beside it.", under=True)
        self.dup_btn.clicked.connect(self.duplicate)
        self.save_btn = MV.save_button("Keep the chosen light in the Library, to have it in every drawing. The arrow: save it "
                                       "to disk, to take it to another computer.", self._save_places())
        self.save_btn.clicked.connect(self.save_current)
        self.load_btn = MV.tool_button("Load…", "folder", "Bring a saved light into this drawing, or the lights of a Blender "
                                       "file (.blend): click where they go.",
                                       under=True)
        self.load_btn.clicked.connect(self.load_from_file)
        self.del_btn = MV.tool_button("Delete", "trash", "Take the chosen light out of the drawing.", under=True)
        self.del_btn.clicked.connect(self.delete)
        # the same places as in the materials window: add and duplicate, save and load, and Delete alone, only when it can
        for i, b in enumerate((self.ready_btn, self.dup_btn, self.save_btn, self.load_btn), len(L.TYPES)):
            add.addWidget(b, i // 2, i % 2)
        add.addWidget(self.del_btn, 4, 0, 1, 2)
        self.del_btn.setVisible(False)
        lay.addLayout(add)

    def _build_head(self, right):
        top = QWidget()
        top.setFixedHeight(_TOP_ROW)
        head = QHBoxLayout(top)
        head.setContentsMargins(0, 0, self._scroll_room, 0)
        head.setSpacing(4)
        self.tabs = QTabBar()
        self.tabs.addTab(tr("Light"))            # (a tab bar's words are not translated by the tree)
        self.tabs.addTab(tr("Expert"))
        self.tabs.setDrawBase(False)
        self.tabs.currentChanged.connect(lambda _i: self._apply_view())
        head.addWidget(self.tabs, 0, Qt.AlignBottom)
        head.addStretch(1)
        self.expert_btn = QToolButton()
        self.expert_btn.setCheckable(True)
        self.expert_btn.setText("Expert mode")
        self.expert_btn.setIcon(icons.icon("tools"))
        self.expert_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.expert_btn.setToolTip("Every setting of the light, with an eye each: open, it is also in the Light tab.")
        self.expert_btn.toggled.connect(self.set_expert)
        self.help_btn = QToolButton()
        self.help_btn.setIcon(icons.icon("comp_help"))
        self.help_btn.setToolTip("The kinds of light, placing them, lights on objects, power, IES profiles")
        self.help_btn.clicked.connect(self._help)
        for b in (self.expert_btn, self.help_btn):
            b.setIconSize(QSize(16, 16))
            b.setStyleSheet(widgets.flat_style() + widgets.SMALL_BUTTON)
            head.addWidget(b, 0, Qt.AlignVCenter)
        right.addWidget(top)
        self.expert_bar = QWidget()
        bar = QHBoxLayout(self.expert_bar)
        bar.setContentsMargins(0, 0, self._scroll_room, 0)
        self.expert_search = QLineEdit()
        self.expert_search.setPlaceholderText("Search a setting…")
        self.expert_search.setClearButtonEnabled(True)
        self.expert_search.textChanged.connect(lambda _t: self._apply_view())
        bar.addWidget(self.expert_search, 1)
        self.default_view_btn = MV.tool_button("Default view", "undo", "The Light tab shows what it showed at first. "
                                               "No value of any light changes.")
        self.default_view_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.default_view_btn.setMinimumWidth(150)
        self.default_view_btn.clicked.connect(self._default_view)
        bar.addWidget(self.default_view_btn)
        self.expert_bar.setStyleSheet(widgets.flat_style())
        self.expert_bar.setVisible(False)
        right.addWidget(self.expert_bar)

    def _block(self, key, label, *items, into=None, eye=True):
        block = MV.Block(key, label)
        for item in items:
            block.add(item)
        block.value.setVisible(False)
        block.eye_clicked.connect(self._set_eye)
        block.has_eye = eye
        self.blocks[key] = block
        if into is None:
            self.page.addWidget(block)
        else:
            into[0].body_layout.addWidget(block)
            into[1].append(key)
        return block

    def _card(self, key, title, icon):
        card = widgets.Card(tr(title), "light_" + key, icon=icon, kind="column")
        card.body_layout.setSpacing(0)
        card.add_more_button(tr("Every setting of this group (Expert)"), lambda k=key: self.open_expert(k))
        self.page.addWidget(card)
        self.cards[key] = (card, [])
        return self.cards[key]

    def _build_editor(self):
        self.editor_title = QLabel("")
        self.editor_title.setWordWrap(True)
        self.editor_title.setStyleSheet("font-weight: bold; font-size: 14px")
        self.page.addWidget(self.editor_title)
        self.where = QLabel("")
        self.where.setWordWrap(True)
        self.where.setStyleSheet("color: gray; font-size: 11px")
        self.page.addWidget(self.where)
        # a proxy (a light edited in Blender): kept whole; its settings are put away, only its name and place stay
        self.lock_box = QWidget()
        lbx = QVBoxLayout(self.lock_box)
        lbx.setContentsMargins(0, 0, 0, 0)
        self.lock_label = QLabel(tr("A light edited in Blender: the render uses it exactly as you left it. Only its "
                                    "name and its place can change here; the rest is hidden."))
        self.lock_label.setWordWrap(True)
        self.lock_label.setStyleSheet("color: #8a5a00")
        self.unlock_btn = MV.tool_button("Unlock (back to a Render Studio light)", "mat_unlock",
                                         "Drop the Blender light and go back to the settings of this window (the kind, "
                                         "power, colour… it had when it came back). What only Blender had (its nodes) "
                                         "is lost; Undo brings it back.")
        self.unlock_btn.setIconSize(QSize(22, 22))
        self.unlock_btn.setMinimumHeight(44)
        accent = icons._accent()
        self.unlock_btn.setStyleSheet(
            "QToolButton {{ border: 1px solid rgb({r},{g},{b}); border-radius: 3px; background: palette(button); "
            "font-weight: bold; color: palette(button-text); }}"
            "QToolButton:hover {{ background: palette(light); }}".format(r=accent.red(), g=accent.green(),
                                                                                 b=accent.blue()))
        self.unlock_btn.clicked.connect(self.unlock)
        lbx.addWidget(self.lock_label)
        lbx.addWidget(self.unlock_btn)
        self.lock_box.setVisible(False)
        self.page.addWidget(self.lock_box)
        self.preview = LightPreview()                    # the sketch: shown when there is no Blender to render with
        self.preview.setVisible(False)
        self.split.pane_layout.addWidget(self.preview)
        self.sample = SampleView()
        self.sample.setToolTip("The light alone in a small room, rendered by Blender: its beam, colour, brightness, size "
                               "and shadows. Its place and heading are the room's. With EEVEE, or with Cycles when the "
                               "light has a shape of its own (IES), which only Cycles shows.")
        self.sample.setVisible(False)
        self.sample.wanted.connect(self._place_changed)
        self.split.pane_layout.addWidget(self.sample)
        self.split.show_sample(False)
        self.sampler = MaterialPreview(lambda: self.find_blender() if callable(self.find_blender) else None, self,
                                       kind="light", size=_SAMPLE_SIZE)
        self.sampler.ready.connect(self._sample_ready)
        self.sampler.said.connect(self._sample_said)

        self.name = QLineEdit()
        self.name.setPlaceholderText("(no name)")
        self.name.editingFinished.connect(self._changed)
        self._block("name", "Name", self.name)
        short = dict(KIND_LABEL, area="Area")          # (a button is narrow: its tip has the whole name)
        self.kind = MV.DataButtons([(k, tr(short[k]), "light_" + k) for k in L.TYPES])
        for k in L.TYPES:
            self.kind.button(k).setToolTip(tr(KIND_LABEL[k]) + "\n" + tr("Changing the kind keeps the place, aim, "
                                                                         "power and colour."))
        self.kind.currentIndexChanged.connect(self._changed)
        self._block("kind", "Kind", self.kind)

        light = self._card("light", "Light", "light_point")
        prow = QHBoxLayout()
        self.power = _spin(0.0, 1e7, 2, 50.0)
        self.power.valueChanged.connect(self._changed)
        self.unit = QComboBox()
        self.unit.addItem("lm", "lm")
        self.unit.addItem("W (Blender)", "W")
        self.unit.setToolTip("Lumens, as a lamp's box says; or Blender's own watts (radiant power, not the "
                             "electrical watts of a bulb). Switching keeps the brightness.")
        self.unit.currentIndexChanged.connect(self._unit_changed)
        self.unit.setFixedWidth(104)
        prow.addWidget(self.power, 1)
        prow.addWidget(self.unit)
        self.power_row = QWidget()
        self.power_row.setLayout(prow)
        prow.setContentsMargins(0, 0, 0, 0)
        self.power_note = QLabel("")
        self.power_note.setWordWrap(True)          # the sun's note is a sentence: never wider than the tray
        self.power_note.setStyleSheet("color: gray; font-size: 11px")
        self._block("power", "Power", self.power_row, self.power_note, into=light)

        # the temperature bar across; under it the kelvins and the button for a colour of one's own
        krow = QVBoxLayout()
        krow.setContentsMargins(0, 0, 0, 0)
        krow.setSpacing(2)
        self.kelvin = colour_scale.ColourScaleSlider(L.kelvin_to_rgb)    # the light's colour along it, as the other colour sliders
        self.kelvin.setRange(L.MIN_KELVIN, L.MAX_KELVIN)
        self.kelvin.setSingleStep(100)
        self.kelvin.setPageStep(500)
        self.kelvin.setMinimumWidth(40)
        self.kelvin.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.kelvin_spin = QSpinBox()
        self.kelvin_spin.setRange(L.MIN_KELVIN, L.MAX_KELVIN)
        self.kelvin_spin.setSingleStep(100)
        self.kelvin_spin.setSuffix(" K")
        self.kelvin_spin.setKeyboardTracking(False)
        self.kelvin.valueChanged.connect(self.kelvin_spin.setValue)
        self.kelvin_spin.valueChanged.connect(self.kelvin.setValue)
        self.kelvin_spin.valueChanged.connect(self._kelvin_named)
        self.kelvin_spin.valueChanged.connect(self._changed)
        krow.addWidget(self.kelvin)
        line = QHBoxLayout()
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(self.kelvin_spin)
        self.kelvin_label = QLabel("")
        self.kelvin_label.setStyleSheet("color: gray; font-size: 11px")
        self.kelvin_label.setWordWrap(True)
        self.kelvin_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        line.addStretch(1)
        self.colour_btn = _icon_button("mat_colour", "A colour of your own instead of a temperature")
        self.colour_btn.clicked.connect(self._pick_colour)
        line.addWidget(self.colour_btn)
        krow.addLayout(line)
        krow.addWidget(self.kelvin_label)
        self.kelvin_row = QWidget()
        self.kelvin_row.setLayout(krow)
        self._block("colour", "Colour", self.kelvin_row, into=light)
        self.custom = None                  # [r, g, b] when a colour of its own was chosen
        self.shadow = QCheckBox("Casts shadows")
        self.shadow.toggled.connect(self._changed)
        self._block("shadow", "", self.shadow, into=light)
        dist = self._card("profile", "Shape of the light (IES)", "light_spot")
        self.shaping = MV.DataButtons([("none", tr("Even"), "light_point"), ("own", tr("My own"), "pencil"),
                                       ("file", tr("From a file"), "folder")])
        self.shaping.button("none").setToolTip(tr("As Blender's lights shine: a bulb all round, a spot evenly over its cone."))
        self.shaping.button("own").setToolTip(tr("Set the angles a lamp's data sheet gives. With a file chosen, they start from "
                                                 "that file's."))
        self.shaping.button("file").setToolTip(tr("A manufacturer's photometric file (.ies): the shape of its light"))
        self.shaping.activated.connect(self._shaping_chosen)
        irow = QHBoxLayout()
        irow.setContentsMargins(0, 0, 0, 0)
        irow.setSpacing(3)
        self.ies = QLineEdit()
        self.ies.setReadOnly(True)
        self.ies.setPlaceholderText("none")
        ies_btn = _icon_button("folder", "A manufacturer's photometric file (.ies): the shape of its light")
        ies_btn.clicked.connect(self._choose_ies)
        ies_clear = _icon_button("trash", "No profile")
        ies_clear.clicked.connect(lambda: (self.ies.setText(""), self._set_profile(None)))
        irow.addWidget(self.ies, 1)
        irow.addWidget(ies_btn)
        irow.addWidget(ies_clear)
        self.ies_row = QWidget()
        self.ies_row.setLayout(irow)
        self.cycles_note = QLabel("")
        self.cycles_note.setWordWrap(True)
        self.ies_note = QLabel("")
        self.ies_note.setWordWrap(True)
        self.ies_note.setStyleSheet("color: gray; font-size: 11px")
        self.ies_use = MV.tool_button("Use the file's power and size", "swap", "The light takes the lumens and the opening's "
                                      "size the file gives.")
        self.ies_use.clicked.connect(self._use_file_figures)
        self.polar = PolarView()
        self._block("ies", "IES profile", self.cycles_note, self.shaping, self.ies_row, self.ies_note, self.ies_use, self.polar,
                    into=dist)
        limits = {key: (lo, hi, default) for key, lo, hi, default in L.PROFILE}
        self.profile = {}
        for key, name, tip in (("beam", "Beam angle (50 %)", "Inside it the light keeps over half of its peak: the angle lamps "
                                                             "are sold by. Cycles only."),
                               ("field", "Field angle (10 %)", "Inside it there is over a tenth of the peak: the wider than the "
                                                               "beam, the softer its edge. Cycles only."),
                               ("peak", "Peak off the axis", "How far from straight ahead the strongest light goes: 0° in the "
                                                             "middle; 30° or more, the «batwing» of an office or street lamp. "
                                                             "Cycles only."),
                               ("up", "Light backwards", "The part of the light that goes the other way: a lamp that also lights "
                                                         "the ceiling. Cycles only."),
                               ("oval", "Beam across", "The beam's width the other way, as a part of the beam: under 100 % it is "
                                                       "oval, as a wall washer's. Cycles only.")):
            lo, hi, default = limits[key]
            part = key in ("up", "oval")
            box = _spin(lo * (100 if part else 1), hi * (100 if part else 1), 0 if part else 1, 5.0, " %" if part else "°", tip)
            box.setValue(default * (100 if part else 1))
            box.valueChanged.connect(self._changed)
            self.profile[key] = box
            self._block("p_" + key, name, box, into=dist)

        beam = self._card("beam", "Beam and size", "light_area")
        self.shape = MV.DataButtons([(k, tr(k.capitalize()), "shape_" + k.replace("disk", "disc")) for k in L.SHAPES])
        self.shape.currentIndexChanged.connect(self._changed)
        self._block("shape", "Shape", self.shape, into=beam)
        self.size = _spin(0.001, 100.0, 3, 0.05, " m", "Its width (the diameter of a disc).")
        self.size_y = _spin(0.001, 100.0, 3, 0.05, " m", "Its length (rectangle, ellipse).")
        self.spot_angle = _spin(1.0, 180.0, 1, 5.0, "°", "How wide the cone opens.")
        self.spot_blend = _spin(0.0, 1.0, 2, 0.05, "", "0 = a hard edge, 1 = it fades from the centre.")
        self.radius = _spin(0.0, 10.0, 3, 0.01, " m", "The bulb's size: bigger gives softer shadows.")
        self.spread = _spin(1.0, 180.0, 1, 5.0, "°", "How widely it spreads its light: 180° all over, less "
                            "like a grid louvre (Cycles only).")
        self.sun_angle = _spin(0.0, 90.0, 2, 0.1, "°", "The sun's disc: bigger gives softer shadows "
                               "(the real sun: 0.53°).")
        self.spin = _spin(-360.0, 360.0, 1, 15.0, "°", "Turns an area light about the way it faces.")
        for key, label, control in (("size", "Width", self.size), ("size_y", "Length", self.size_y),
                                    ("spot_angle", "Beam angle", self.spot_angle),
                                    ("spot_blend", "Soft edge", self.spot_blend),
                                    ("radius", "Bulb size", self.radius), ("spread", "Spread", self.spread),
                                    ("sun_angle", "Disc", self.sun_angle), ("spin", "Turn", self.spin)):
            control.valueChanged.connect(self._changed)
            self._block(key, label, control, into=beam)

        place = self._card("place", "Place and aim", "mat_selection")
        mrow = QHBoxLayout()
        mrow.setContentsMargins(0, 0, 0, 0)
        mrow.setSpacing(3)
        self.move_btn = MV.tool_button("Move…", "light_move", "Click its new place in the 3D view")
        self.move_btn.clicked.connect(lambda: self.begin_pick("move"))
        self.aim_btn = MV.tool_button("Aim…", "light_aim", "Click the point it should look at")
        self.aim_btn.clicked.connect(lambda: self.begin_pick("aim"))
        mrow.addWidget(self.move_btn)
        mrow.addWidget(self.aim_btn)
        self.pick_row = QWidget()
        self.pick_row.setLayout(mrow)
        self._block("pick", "", self.pick_row, into=place)
        arow = QHBoxLayout()
        arow.setContentsMargins(0, 0, 0, 0)
        self.heading = _spin(0.0, 360.0, 1, 5.0, "°", "Compass heading: 0° north (+Y), 90° east.")
        self.heading.setWrapping(True)
        self.tilt = _spin(-90.0, 90.0, 1, 5.0, "°", "Below the horizon: 90° straight down, 0° level, "
                          "-90° straight up.")
        for w in (self.heading, self.tilt):
            w.valueChanged.connect(self._changed)
        arow.addWidget(self.heading)
        arow.addWidget(self.tilt)
        self.aim_row = QWidget()
        self.aim_row.setLayout(arow)
        self._block("aim", "Aim: heading, tilt", self.aim_row, into=place)
        prow2 = QHBoxLayout()
        prow2.setContentsMargins(0, 0, 0, 0)
        self.xyz = [_spin(-1e6, 1e6, 2, 0.1) for _ in range(3)]
        for w, axis in zip(self.xyz, "XYZ"):
            w.setToolTip(tr("{axis} in the world, in metres", axis=axis))
            w.setButtonSymbols(QDoubleSpinBox.NoButtons)
            w.valueChanged.connect(self._changed)
            prow2.addWidget(w)
        self.pos_row = QWidget()
        self.pos_row.setLayout(prow2)
        self._block("pos", "Place X Y Z (m)", self.pos_row, into=place)

        obj = self._card("object", "Object", "mat_paint")
        self.as_object_btn = MV.tool_button("Make it an object of the drawing", "mat_selection",
                                            "The light gets a small figure in the drawing, to select, move, turn and copy it "
                                            "with IngeTrazo's own tools. The figure is not in the render, and the light "
                                            "stays as it is.")
        self.as_object_btn.clicked.connect(self.make_object)
        self.attach_btn = MV.tool_button("Put on selected object", "light_attach",
                                         "The light goes on the object selected in the model (it stays where it is)")
        self.attach_btn.clicked.connect(self.attach_to_selection)
        self.detach_btn = MV.tool_button("Free it", "light_detach", "The light leaves its object and stays where it is, as an "
                                         "object of its own")
        self.detach_btn.clicked.connect(self.detach)
        self.convert_btn = MV.tool_button("Make it a Render Studio light", "swap",
                                          "It moves out of IngeTrazo's Render tab (which then no longer renders it) "
                                          "and gets every setting of this tab")
        self.convert_btn.clicked.connect(self.convert)
        self.all_copies = QCheckBox("Every copy of the component")
        self.all_copies.setToolTip("A change reaches this light on every copy of the component (each keeps its "
                                   "own place unless you move it inside the object).")
        self.all_copies.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.all_copies.setChecked(True)
        for key, control in (("as_object", self.as_object_btn), ("convert", self.convert_btn), ("all_copies", self.all_copies),
                             ("attach", self.attach_btn), ("detach", self.detach_btn)):
            self._block(key, "", control, into=obj)

    def _build_foot(self, right, outer):
        foot = QHBoxLayout()
        foot.setContentsMargins(0, 0, self._scroll_room, 0)
        self._import = None                 # the .blend being read, if any
        self.find_blender = None            # set by the panel: the Blender to open (or None)
        self.edit_scene = None              # set by the panel: opens the whole scene in Blender, to edit the lights in it
        self.blender_btn = MV.tool_button(
            "Edit in Blender…", "mat_blender",
            "For experts: open the lights in Blender, over a floor and a cube, and work there; each time you save "
            "(Ctrl+S) they come back here. A light that gets something Render Studio's lights do not have (nodes, "
            "other settings) comes back as a Blender light, kept whole in the list. Only Render Studio's own lights "
            "(those not on another object, not the Render tab's).")
        self.blender_btn.clicked.connect(self.edit_in_blender)
        foot.setSpacing(4)
        self.reset_btn = MV.tool_button("Default values", "undo", "The chosen light's settings go back to those of a new light of "
                                        "its kind. Its name, its place and where it looks stay.")
        self.reset_btn.clicked.connect(self.reset_current)
        for b in (self.reset_btn, self.blender_btn):
            b.setMinimumHeight(36)
            foot.addWidget(b)
        right.addLayout(foot)
        self.blender_note = MV.StatusLine()
        outer.addWidget(self.blender_note)
        self._session = None

    # -- the Expert tab and the eyes ----------------------------------------------------------
    def expert_view(self) -> bool:
        return self.expert_btn.isChecked() and self.tabs.currentIndex() == 1

    def set_expert(self, on: bool) -> None:
        """Expert mode: the Expert tab is there (off: only the Light tab)."""
        on = bool(on)
        if self.expert_btn.isChecked() != on:
            self.expert_btn.setChecked(on)               # (comes back here)
            return
        QSettings().setValue(_SETTINGS + "expert", "true" if on else "false")
        self.tabs.setTabVisible(1, on)
        self.tabs.setCurrentIndex(1 if on else 0)
        self._apply_view()

    def open_expert(self, card_key: str) -> None:
        self.set_expert(True)
        self.tabs.setCurrentIndex(1)
        card = self.cards[card_key][0]
        card.set_open(True)
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(card.y()))

    def _set_eye(self, key: str, on: bool) -> None:
        self.eyes.set(key, on)
        self._apply_view()

    def _default_view(self) -> None:
        self.eyes.reset()
        self._apply_view()

    def _apply_view(self) -> None:
        """What is in sight: what the chosen light has (a proxy: only its name and place) and, in the Light tab,
        has its eye open. The Expert tab shows all of it, with the eyes."""
        if not getattr(self, "_ready", False):
            return
        expert = self.expert_view()
        self.expert_bar.setVisible(expert)
        words = MV.plain(self.expert_search.text()).split() if expert else []
        have = {k for k, on in self._applies.items() if on} if self._key is not None else set()
        if self._proxy:
            have &= _PROXY_KEEPS

        def visible(key, title):
            block = self.blocks[key]
            text = MV.plain(f"{title} {block.name.text()} {getattr(block, 'words', '')}")
            on = key in have and (expert or self.eyes.on(key)) and all(w in text for w in words)
            block.setVisible(on)
            block.show_eye(expert and block.has_eye, self.eyes.on(key))
            return on

        for key in ("name", "kind"):
            visible(key, "")
        for card, keys in self.cards.values():
            shown = [visible(key, card.title()) for key in keys]
            card.setVisible(any(shown))
            card.force_open(bool(words))
        picture = bool(have) and not self._proxy
        rendered = picture and self.isVisible() and self._can_render()
        self.sample.setVisible(rendered)
        self.preview.setVisible(picture and not rendered)
        self.split.show_sample(picture)
        if rendered:
            self._request_sample()

    # -- the rendered sample -------------------------------------------------------------------
    def _can_render(self) -> bool:
        return callable(self.find_blender) and self.find_blender() is not None

    def _place_changed(self) -> None:
        """The sample has another size: rendered again at that one."""
        if self.sample.isVisible():
            self._request_sample()

    def _request_sample(self) -> None:
        e = ops.entry(self.app.scene, self._key) if self._key is not None else None
        if e is None:
            return
        try:
            payload = [L.with_profile(lt) for lt in
                       BlenderEdit.lights_to_blender([L.clean_light(sample_light(e["world"]))])]
        except Exception:  # noqa: BLE001 - no sample for this one
            _log.exception("no sample of the light")
            return
        self.sampler.ask(payload, self.sample.render_size())

    def _sample_ready(self, picture, seconds) -> None:
        self.sample.show_picture(picture)
        self.sample_seconds = seconds

    def _sample_said(self, what) -> None:
        if what == "starting":
            self.sample.say(tr("Starting Blender for the sample…"))
        elif what == "failed":
            self.sample.say(tr("The sample could not be rendered."))

    def hideEvent(self, ev):  # noqa: N802 (Qt)
        super().hideEvent(ev)
        if not ev.spontaneous() and getattr(self, "_ready", False):
            self.sampler.stop()                  # out of sight: its Blender goes
            self._stop_import()

    def _help(self):
        from . import ui_help
        ui_help.show(self, "lights")

    def edit_in_blender(self):
        if callable(getattr(self, "edit_scene", None)):        # the panel opens the render's scene, the model in it
            return self.edit_scene()
        from .blender_session import BlenderSession
        found = self.find_blender() if callable(self.find_blender) else None
        if found is None:
            self._say(tr("Blender was not found: choose it in the Render Studio panel."))
            return None
        if self._session is not None:
            self._session.stop()
        self._session = BlenderSession(self.app, "lights", found, self)
        self._session.changed.connect(self._say)
        self._session.failed.connect(self._say)
        if self._session.start():
            self._say(tr("Opened in Blender. Edit the lights there and save (Ctrl+S): they come back here."))
        return self._session

    def _say(self, text):
        self.blender_note.setText(text)
        self.refresh()

    # ---- the list ------------------------------------------------------------------------
    def show_in_view(self) -> bool:
        """Whether the lights are drawn: the eye of their layer, if the drawing has it (the Layers panel's or a scene's
        too), else the box."""
        name = L.light_layer(self.app.scene)
        layer = self.app.scene.layer(name) if name else None
        return self.show_box.isChecked() if layer is None else bool(layer.visible)

    def _follow_layer(self) -> None:
        shown = self.show_in_view()
        if shown != self.show_box.isChecked():
            self.show_box.blockSignals(True)
            self.show_box.setChecked(shown)
            self.show_box.blockSignals(False)

    def _show_toggled(self, on):
        QSettings().setValue(_SETTINGS + "show", bool(on))
        ops.show_figures(self.app, on)
        self.app.viewport.update()

    def selected_key(self):
        return self._key

    def refresh(self, select=None) -> None:
        """Show the document's lights (after an edit, an undo, another tab)."""
        if self._timer.isActive():
            return                          # an edit of ours is still to be written
        self._follow_layer()
        want = select if select is not None else self._key
        entries = L.all_lights(self.app.scene)
        self._filling = True
        self.tree.blockSignals(True)
        self.tree.clear()
        found = None
        sections = {}
        for n, e in enumerate(entries, 1):
            src = "free" if e["source"] == "own" else e["source"]
            if src not in sections:
                head = QTreeWidgetItem([tr(SECTION[src])])
                head.setFlags(Qt.ItemIsEnabled)
                f = head.font(0)
                f.setBold(True)
                head.setFont(0, f)
                self.tree.addTopLevelItem(head)
                head.setExpanded(True)
                sections[src] = head
            lt = e["world"]
            text = light_view._label(lt, n)
            if src == "object" and e["group"] is not None:
                text += "  " + tr("— on «{name}»", name=e["group"].name)
            item = QTreeWidgetItem([text])
            item.setData(0, Qt.UserRole, e["key"])
            item.setData(0, Qt.UserRole + 1, lt["name"] or text.split("  ")[0].rsplit(" · ", 1)[0])
            item.setIcon(0, _light_icon(lt))
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
            item.setCheckState(0, Qt.Checked if lt["on"] else Qt.Unchecked)
            if not lt["on"]:
                item.setForeground(0, QColor(140, 140, 140))
            sections[src].addChild(item)
            if e["key"] == want:
                found = item
        if not entries:
            empty = QTreeWidgetItem([tr("No lights yet: add one with the buttons below.")])
            empty.setFlags(Qt.ItemIsEnabled)
            self.tree.addTopLevelItem(empty)
        self.tree.blockSignals(False)
        self._filling = False
        self._filter_list()
        if found is not None:
            self.tree.setCurrentItem(found)
        self._show(found and found.data(0, Qt.UserRole))
        self.app.viewport.update()

    def select(self, key) -> None:
        """Choose the light ``key`` in the list (from the 3D view, say)."""
        if getattr(self, "_stale", False):      # changed while out of sight
            self._stale = False
            self.refresh()
        it = self._item(key)
        if it is not None:
            self.tree.setCurrentItem(it)
        else:
            self._show(None)

    def _name_of(self, e) -> str:
        """The light's name, or what the list calls one without."""
        item = self._item(e["key"])
        return e["world"]["name"] or (item.data(0, Qt.UserRole + 1) if item is not None else "") \
            or tr(KIND_LABEL[e["world"]["type"]])

    def _filter_list(self) -> None:
        words = MV.plain(self.search.text()).split()
        for i in range(self.tree.topLevelItemCount()):
            head = self.tree.topLevelItem(i)
            for j in range(head.childCount()):
                head.child(j).setHidden(not all(w in MV.plain(head.child(j).text(0)) for w in words))

    # ---- the list's right click ------------------------------------------------------------
    def _list_menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        if item is None or item.data(0, Qt.UserRole) is None:
            return
        self.tree.setCurrentItem(item)            # the menu's light is the chosen one
        self.list_menu().exec(self.tree.viewport().mapToGlobal(pos))

    def list_menu(self) -> QMenu:
        """The right click on a light of the list: the quick tools for that one, in the order of the materials' menu."""
        self._flush()
        e = ops.entry(self.app.scene, self._key)
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        if e is None:
            return menu
        tab, on_object, proxy = e["source"] == "tab", e["source"] == "object", bool(e["world"].get("blender"))

        def add(icon, text, slot, able=True):
            act = menu.addAction(icons.icon(icon), tr(text))
            act.setEnabled(bool(able))
            # (once the menu has closed: a dialog, or the list built anew, inside its own loop misbehaves)
            act.triggered.connect(lambda _c=False: QTimer.singleShot(0, slot))
            return act
        on = menu.addAction(tr("Switched on"))
        on.setCheckable(True)
        on.setChecked(bool(e["world"]["on"]))
        key = self._key
        on.triggered.connect(lambda now: QTimer.singleShot(0, lambda: self._tick_apply(key, now)))
        add("light_move", "Move…", lambda: self.begin_pick("move"))
        add("light_aim", "Aim…", lambda: self.begin_pick("aim"), e["world"]["type"] != "point" and not proxy)
        menu.addSeparator()
        add("pencil", "Rename…", self.rename_current, not tab)
        add("mat_duplicate", "Duplicate", self.duplicate, not tab)
        for icon, text, slot in self._save_places():
            add(icon, text, slot)
        menu.addSeparator()
        if tab:
            add("swap", "Make it a Render Studio light", self.convert)
        else:
            if e["source"] == "free":
                add("mat_selection", "Make it an object of the drawing", self.make_object)
            act = add("light_attach", "Put on selected object", self.attach_to_selection, self.selected_object() is not None)
            act.setToolTip(tr("The light goes on the object selected in the model (it stays where it is)"))
            add("light_detach", "Free it", self.detach, on_object)
        menu.addSeparator()
        add("trash", "Delete", self.delete)
        return menu

    def rename_current(self):
        """Ask for the chosen light's name (none: the list names it by its kind)."""
        self._flush()
        e = ops.entry(self.app.scene, self._key)
        if e is None or e["source"] == "tab":
            return
        new, accepted = QInputDialog.getText(self, tr("Rename the light"), tr("New name:"), text=self._name_of(e))
        new = (new or "").strip()
        if accepted and new != self._name_of(e):
            self.refresh(select=ops.update(self.app, self._key, dict(e["world"], name=new), self._copies(e)))

    def reset_current(self):
        """The chosen light as a new one of its kind; its name, its place and where it looks stay."""
        self._flush()
        e = ops.entry(self.app.scene, self._key)
        if e is None or e["source"] == "tab" or e["world"].get("blender"):
            return
        old = e["world"]
        new = L.new_light(old["type"], **{k: old[k] for k in ("id", "name", "on", "pos", "dir", "spin")})
        self.refresh(select=ops.update(self.app, self._key, new, self._copies(e)))

    def _item(self, key):
        for i in range(self.tree.topLevelItemCount()):
            head = self.tree.topLevelItem(i)
            for j in range(head.childCount()):
                if head.child(j).data(0, Qt.UserRole) == key:
                    return head.child(j)
        return None

    def _chosen(self, item, _prev=None):
        if self._filling:
            return
        self._flush()
        key = item.data(0, Qt.UserRole) if item is not None else None
        self._show(key)
        self.app.viewport.update()
        QTimer.singleShot(0, self._select_object)       # (the list is built anew by it: not inside its own signal)

    def _select_object(self) -> None:
        """The chosen light, when it is an object of the drawing, selected there too: ready to move."""
        e = ops.entry(self.app.scene, self._key) if self._key is not None else None
        scene = self.app.scene
        if e is None or e["source"] != "own" or e["group"] not in scene.groups or scene.selection == {e["group"]} \
                or getattr(scene, "edit_group", None) is not None or not scene.entity_selectable(e["group"]):
            return
        self._followed = e["group"].uid
        scene.select([e["group"]])
        ops.notify(self.app)

    def _follow_selection(self):
        """The key of the light object just selected in the drawing (None: nothing new to follow)."""
        chosen = list(getattr(self.app.scene, "selection", ()) or ())
        group = chosen[0] if len(chosen) == 1 and light_object.is_one(chosen[0]) else None
        uid = getattr(group, "uid", None)
        if uid == getattr(self, "_followed", None):
            return None
        self._followed = uid
        return next((e["key"] for e in L.all_lights(self.app.scene) if e["group"] is group), None) if group is not None else None

    def _ticked(self, item, _col):
        key = item.data(0, Qt.UserRole)
        if self._filling or key is None:
            return
        on = item.checkState(0) == Qt.Checked
        # The edit tells the document it changed, and the list is rebuilt
        # (``refresh`` clears the tree): that deleted ``item`` while Qt was
        # still inside its own signal, and the app crashed. So it waits for
        # the next turn, when Qt is out of the item.
        QTimer.singleShot(0, lambda: self._tick_apply(key, on))

    def _tick_apply(self, key, on) -> None:
        e = ops.entry(self.app.scene, key)
        if e is None:
            return
        if on != e["world"]["on"]:
            self._flush()
            ops.update(self.app, key, dict(e["world"], on=on), self._copies(e))

    # ---- the editor ------------------------------------------------------------------------
    def _show(self, key) -> None:
        """Fill the editor with the light ``key`` (None: nothing chosen)."""
        self._key = key
        e = ops.entry(self.app.scene, key) if key is not None else None
        self.editor.setEnabled(e is not None)
        if e is None:
            self.editor_title.setText(tr("Choose a light in the list, or click one in the 3D view."))
            self.editor_title.setToolTip("")
            self.where.setVisible(False)
            self.preview.set_light(None)
            self._proxy = False
            self.lock_box.setVisible(False)
            for b in (self.dup_btn, self.save_btn, self.reset_btn):
                b.setEnabled(False)
            self.del_btn.setVisible(False)
            self._apply_view()
            return
        lt = e["world"]
        self._filling = True
        widgets = [self.name, self.kind, self.power, self.unit, self.kelvin, self.kelvin_spin, self.radius,
                   self.spot_angle, self.spot_blend, self.shape, self.size, self.size_y, self.spread,
                   self.sun_angle, self.heading, self.tilt, self.spin, *self.xyz, self.shadow, *self.profile.values()]
        for w in widgets:
            w.blockSignals(True)
        try:
            self.editor_title.setText(self._name_of(e))
            self.name.setText(lt["name"])
            self.kind.setCurrentIndex(self.kind.findData(lt["type"]))
            self.unit.setCurrentIndex(self.unit.findData(lt["unit"]))
            self.power.setValue(lt["power"])
            k = lt["kelvin"] if lt["kelvin"] is not None else L.DEFAULT_KELVIN
            self.custom = None if lt["kelvin"] is not None else list(lt["color"])
            self.kelvin.setValue(k)
            self.kelvin_spin.setValue(k)
            self.radius.setValue(lt["radius"])
            self.spot_angle.setValue(lt["spot_angle"])
            self.spot_blend.setValue(lt["spot_blend"])
            self.shape.setCurrentIndex(self.shape.findData(lt["shape"]))
            self.size.setValue(lt["size"])
            self.size_y.setValue(lt["size_y"])
            self.spread.setValue(lt["spread"])
            self.sun_angle.setValue(lt["sun_angle"])
            heading, tilt = L.angles_from_aim(lt["dir"])
            self.heading.setValue(heading)
            self.tilt.setValue(tilt)
            self.spin.setValue(lt["spin"])
            for w, v in zip(self.xyz, lt["pos"]):
                w.setValue(v)
            self.shadow.setChecked(lt["shadow"])
            self.ies.setText(lt["ies"])
            for key, box in self.profile.items():
                if lt["profile"]:
                    box.setValue(lt["profile"][key] * (100.0 if key in ("up", "oval") else 1.0))
        finally:
            for w in widgets:
                w.blockSignals(False)
            self._filling = False
        self._kelvin_named(k)
        src = e["source"]
        says = {
            "free": tr("A Render Studio light, where it is placed."),
            "own": tr("A light that is an object of the drawing: select it there to move, turn or copy it."),
            "object": tr("On «{name}»: it moves, turns and is copied with it. Place and aim are in the world.",
                         name=e['group'].name if e['group'] is not None else '?'),
            "tab": tr("A light of IngeTrazo's Render tab: both renders use it. Here only what that tab knows "
                      "can change (place, aim, power, colour, beam); make it a Render Studio light for the rest."),
        }[src]
        self.editor_title.setToolTip(says)
        self.where.setText(says)
        self.where.setVisible(src == "tab")                # (only what warns is in plain view)
        self._proxy = bool(lt.get("blender"))
        self._layout_for(lt, src, e)
        self._set_proxy(self._proxy)

    def _set_proxy(self, on: bool) -> None:
        """A light edited in Blender: every setting is locked but the name and the place."""
        self._proxy = bool(on)
        self.lock_box.setVisible(self._proxy)
        locked = (self.kind, self.power, self.unit, self.kelvin, self.kelvin_spin, self.colour_btn, self.radius,
                  self.spot_angle, self.spot_blend, self.shape, self.size, self.size_y, self.spread, self.sun_angle,
                  self.heading, self.tilt, self.spin, self.shadow, self.ies_row, self.aim_btn, self.all_copies,
                  self.convert_btn)
        for w in locked:
            w.setEnabled(not self._proxy)
        if self._proxy:
            self.aim_btn.setVisible(False)       # (its place can change, not where it looks)
        self._apply_view()

    def unlock(self) -> None:
        """Back to a light of Render Studio's: the Blender light is dropped, its numbers stay."""
        e = ops.entry(self.app.scene, self._key)
        if e is None or not e["world"].get("blender") or e["source"] not in ("free", "own"):
            return
        lt = dict(e["world"])
        lt.pop("blender", None)
        self._flush()
        ops.update(self.app, self._key, L.clean_light(lt))
        self.refresh(select=self._key)

    def _layout_for(self, lt, src, e) -> None:
        kind = lt["type"]
        self._applies = {"name": True, "colour": True, "power": True, "pos": True, "pick": True}

        def show(key, widget, on):
            widget.setVisible(on)                   # what the light has; the eyes then say what is in sight
            self._applies[key] = on

        tab = src == "tab"
        show("kind", self.kind, not tab)
        show("radius", self.radius, kind in ("point", "spot") and not tab)
        show("spot_angle", self.spot_angle, kind == "spot")
        show("spot_blend", self.spot_blend, kind == "spot" and not tab)
        for key, w in (("shape", self.shape), ("size", self.size), ("spread", self.spread)):
            show(key, w, kind == "area")
        show("size_y", self.size_y, kind == "area" and lt["shape"] in ("rectangle", "ellipse"))
        show("sun_angle", self.sun_angle, kind == "sun")
        shaped = kind in L.IES_TYPES and not tab and bool(lt["profile"] or lt["ies"])
        show("aim", self.aim_row, kind != "point" or shaped)         # (a bulb with a profile looks somewhere)
        self.aim_btn.setVisible(kind != "point" or shaped)
        show("spin", self.spin, kind == "area" or shaped)
        show("shadow", self.shadow, not tab)
        self._applies["ies"] = kind in L.IES_TYPES and not tab
        for key, box in self.profile.items():
            show("p_" + key, box, self._applies["ies"] and bool(lt["profile"]) and not (key == "up" and kind == "spot"))
        if self._applies["ies"]:
            self._show_profile(lt)
        self.colour_btn.setVisible(not tab)
        # (the panel, built after this window, lets all its combos shrink: this one got no room in its row at all)
        self.unit.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.unit.setVisible(kind != "sun" and not tab)
        self.power.setSuffix(" W/m²" if kind == "sun" else (" W" if tab else ""))
        self.power.setDecimals(3 if kind == "sun" or lt["unit"] == "W" else 0)
        self.power.setSingleStep(0.5 if kind == "sun" else (10.0 if lt["unit"] == "W" else 50.0))
        if kind == "sun":
            self.power_note.setText("Blender's sun strength: a clear day's sun is 1000 W/m² of real light; "
                                    "the looks use a few W/m². Moonlight ≈ 0.05.")
        elif lt["unit"] == "lm":
            self.power_note.setText(tr("≈ {w:.3g} W in Blender", w=L.blender_watts(lt)))
        else:
            self.power_note.setText(f"≈ {L.lumens(lt):,.0f} lm".replace(",", " "))
        on_obj = src == "object"
        own = src == "own"
        copies = (on_obj or own) and len(e["key"][1]) == 1 and len(L.siblings(self.app.scene, e["group"])) > 1
        show("all_copies", self.all_copies, bool(copies))
        show("attach", self.attach_btn, not tab)
        show("as_object", self.as_object_btn, src == "free")
        show("detach", self.detach_btn, on_obj)
        show("convert", self.convert_btn, tab)
        self.dup_btn.setEnabled(not tab)
        self.save_btn.setEnabled(True)
        self.reset_btn.setEnabled(not tab and not lt.get("blender"))
        self.del_btn.setVisible(True)
        self.preview.set_light(lt)

    def _kelvin_named(self, k):
        if self.custom is not None:
            r, g, b = self.custom
            self.kelvin_label.setText(tr("Own colour ({r}, {g}, {b}); move the slider for a temperature again",
                                         r=int(r * 255), g=int(g * 255), b=int(b * 255)))
        else:
            self.kelvin_label.setText(tr(kelvin_name(int(k))))

    def _pick_colour(self):
        e = ops.entry(self.app.scene, self._key)
        if e is None:
            return
        r, g, b = e["world"]["color"]
        c = QColorDialog.getColor(QColor.fromRgbF(r, g, b), self, tr("Light colour"))
        if c.isValid():
            self.custom = [round(c.redF(), 4), round(c.greenF(), 4), round(c.blueF(), 4)]
            self._kelvin_named(0)
            self._changed()
            self._flush()

    def _choose_ies(self):
        start = str(QSettings().value(_SETTINGS + "ies_dir", "") or "")
        path, _f = QFileDialog.getOpenFileName(self, "IES profile", start, IES_FILTER)
        if not path:
            return
        if L.read_ies(path) is None:
            self.ies_note.setText("That file is not an IES profile Render Studio can read.")
            self.ies_note.setVisible(True)
            return
        QSettings().setValue(_SETTINGS + "ies_dir", os.path.dirname(path))
        self.ies.setText(path)
        self._set_profile(None)

    def _engine_now(self):
        """The engine the render will use, when the panel can tell ("cycles", "eevee" or None)."""
        try:
            return self.final_engine() if callable(getattr(self, "final_engine", None)) else None
        except Exception:  # noqa: BLE001
            return None

    def _show_profile(self, lt) -> None:
        """The card of the light's shape: what gives it, its figures and its diagram."""
        mode = "own" if lt["profile"] else "file" if lt["ies"] else "none"
        self.shaping.blockSignals(True)
        self.shaping.setCurrentIndex(self.shaping.findData(mode))
        self.shaping.blockSignals(False)
        eevee = self._engine_now() == "eevee"
        self.cycles_note.setText(tr("Only with Cycles. The render is now set to EEVEE, which does not show it: change the "
                                    "engine in Quality.") if eevee else tr("Only with Cycles: EEVEE does not show it."))
        self.cycles_note.setStyleSheet("color: #8a5a00" if eevee and mode != "none" else "color: gray; font-size: 11px")
        grid = L.distribution(lt)
        self.ies_row.setVisible(mode == "file")
        self.ies_use.setVisible(mode == "file" and grid is not None)
        if mode == "file" and grid is None:
            self.ies_note.setText(tr("The file is not there, or it is not an IES profile: the light shines evenly."))
        elif mode == "file":
            has = L.profile_of(grid)
            self.ies_note.setText(tr("The file: beam {beam:.0f}°, field {field:.0f}°, {lm:.0f} lm, opening {cm:.0f} cm. The power "
                                     "set here stays the total; the profile gives its shape.", beam=has["beam"],
                                     field=has["field"], lm=grid["lumens"] or grid["flux"], cm=100.0 * grid["opening"]))
        self.ies_note.setVisible(mode == "file")
        self.polar.set_grid(grid)

    def _shaping_chosen(self, _i) -> None:
        e = ops.entry(self.app.scene, self._key)
        if self._filling or e is None:
            return
        self._flush()
        lt = ops.entry(self.app.scene, self._key)["world"]
        mode = self.shaping.currentData()
        if mode == "own":
            if lt["profile"]:
                return
            grid = L.distribution(lt)               # (from the file's figures, or the spot's own cone)
            beam = {"beam": lt["spot_angle"] * 0.8, "field": lt["spot_angle"]} if lt["type"] == "spot" else {}
            self._set_profile(L.profile_of(grid) if grid is not None else L.clean_profile(beam))
        elif mode == "none":
            self.ies.setText("")
            self._set_profile(None)
        elif lt["ies"]:
            self._set_profile(None)
        else:
            self._choose_ies()
            self.refresh(select=self._key)          # (nothing chosen: the buttons as they were)

    def _set_profile(self, profile) -> None:
        """Write the chosen light's profile (None: the file's, if there is one)."""
        self._timer.stop()
        e = ops.entry(self.app.scene, self._key)
        if e is None:
            return
        new = L.clean_light(dict(e["world"], ies=self.ies.text().strip(), profile=profile))
        self.refresh(select=ops.update(self.app, self._key, new, self._copies(e)))

    def _use_file_figures(self) -> None:
        self._flush()
        e = ops.entry(self.app.scene, self._key)
        grid = L.distribution(e["world"]) if e is not None else None
        if grid is None:
            return
        new = dict(e["world"], unit="lm", power=round(grid.get("lumens") or grid["flux"], 1))
        if grid.get("opening"):
            new["radius"] = round(grid["opening"] / 2.0, 4)
        self.refresh(select=ops.update(self.app, self._key, L.clean_light(new), self._copies(e)))

    def _unit_changed(self, _i):
        if self._filling:
            return
        e = ops.entry(self.app.scene, self._key)
        if e is None:
            return
        self._flush()
        new = L.convert_unit(e["world"], self.unit.currentData())
        ops.update(self.app, self._key, new, self._copies(e))

    def _changed(self, *_a):
        if self._filling or self._key is None:
            return
        if self.sender() is self.kelvin_spin:
            self.custom = None
            self._kelvin_named(self.kelvin_spin.value())
        self._timer.start()

    def _flush(self):
        self._hand.let_go()
        self._timer.run()

    def _copies(self, e) -> bool:
        return e["source"] in ("object", "own") and self.all_copies.isChecked()

    def edited_light(self, e) -> dict:
        """The light as the editor now shows it (world coordinates)."""
        lt = dict(e["world"])
        kind = self.kind.currentData() if e["source"] != "tab" else lt["type"]
        if kind != lt["type"]:
            d = L.DEFAULTS[kind]
            lt.update({k: v for k, v in d.items() if k not in ("power", "unit", "kelvin")})
            if kind == "sun":
                lt["unit"], lt["power"] = "W", d["power"]
            elif lt["type"] == "sun":
                lt["unit"], lt["power"] = d["unit"], d["power"]
            lt["type"] = kind
        else:
            lt["power"] = self.power.value()
        lt["name"] = self.name.text().strip()
        if self.custom is not None:
            lt["kelvin"], lt["color"] = None, list(self.custom)
        else:
            lt["kelvin"] = int(self.kelvin_spin.value())
        for key, box in (("radius", self.radius), ("spot_angle", self.spot_angle), ("spot_blend", self.spot_blend),
                         ("size", self.size), ("size_y", self.size_y), ("spread", self.spread),
                         ("sun_angle", self.sun_angle), ("spin", self.spin)):
            if abs(box.value() - lt[key]) > 0.51 * 10.0 ** -box.decimals():       # (not the rounding of what it shows)
                lt[key] = box.value()
        lt.update(shape=self.shape.currentData(), shadow=self.shadow.isChecked(), ies=self.ies.text().strip())
        if lt.get("profile"):
            lt["profile"] = {key: box.value() / (100.0 if key in ("up", "oval") else 1.0) for key, box in self.profile.items()}
        heading, tilt = L.angles_from_aim(e["world"]["dir"])
        if abs(heading - self.heading.value()) > 0.05 or abs(tilt - self.tilt.value()) > 0.05:
            lt["dir"] = L.aim_from_angles(self.heading.value(), self.tilt.value())
        pos = [w.value() for w in self.xyz]
        if any(abs(a - b) > 5e-4 for a, b in zip(pos, e["world"]["pos"])):
            lt["pos"] = pos
        return lt

    def _commit(self):
        e = ops.entry(self.app.scene, self._key)
        if e is None:
            return
        new = L.clean_light(self.edited_light(e))
        if new == L.clean_light(e["world"]):
            return
        self._key = ops.update(self.app, self._key, new, self._copies(e))
        if self.sample.isVisibleTo(self):
            self._request_sample()

    # ---- adding, moving, aiming ------------------------------------------------------------
    def add_ready(self, key: str):
        """A ready-made light: the next click says where (a sun, over the model)."""
        if L.PRESET_BY_KEY[key][1] == "sun":
            self._place_sun(L.from_preset(key))
        else:
            self.begin_pick("new", key)

    def begin_add(self, kind: str):
        if kind == "sun":
            self._place_sun(L.new_light("sun"))
        else:
            self.begin_pick("new", kind)

    def _place_sun(self, light, aim: bool = True):
        """A sun needs no place (its light comes from far away): it is drawn
        over the model, coming from the south-east at 45° (``aim`` False: from where it says)."""
        pos = [0.0, 0.0, 5.0]
        try:
            lo, hi = self.app.scene.bounds()
            if lo is not None:
                pos = [(lo.x() + hi.x()) / 2, (lo.y() + hi.y()) / 2, hi.z() + 2.0]
        except Exception:  # noqa: BLE001
            pass
        light = dict(light, pos=pos)
        if aim:
            light["dir"] = L.aim_from_angles(315.0, 45.0)
        self._flush()
        self.refresh(select=ops.add_object(self.app, light))

    def begin_pick(self, purpose: str, what=None):
        if purpose not in ("new", "several") and self._key is None:
            return
        self._flush()
        self._picking = (purpose, what)
        prompts = {"new": tr("Click where the light goes"),
                   "several": tr("Click the floor in the middle of where the lights go"),
                   "move": tr("Click the light's new place"),
                   "aim": tr("Click the point the light looks at")}
        tool = light_view.make_pick_tool(prompts[purpose], self._picked, self._end_pick)
        vp = self.app.viewport
        vp.set_active_tool(tool)
        win = getattr(self.app, "window", None)
        if win is not None and hasattr(win, "statusBar"):
            win.statusBar().showMessage(prompts[purpose] + tr(" — Esc cancels"))
        vp.setFocus()

    def place(self, light, point, normal):
        """``light`` set at a clicked ``point``: off a face it was clicked on by a
        little (a hand for a bulb, a centimetre for a panel), and shining away from
        it; in the air, a spot or a panel shines down."""
        out = dict(light)
        n = normal
        off = {"point": 0.1, "spot": 0.03, "area": 0.01}.get(light["type"], 0.0)
        if n is not None:
            out["pos"] = [p + off * c for p, c in zip(point, n)]
            if light["type"] in ("spot", "area"):
                out["dir"] = list(n)
        else:
            out["pos"] = list(point)
        return out

    def _picked(self, point, normal, owner):
        purpose, what = self._picking or (None, None)
        try:
            if purpose == "new":
                base = (what if isinstance(what, dict) else              # one of the Library's
                        L.from_preset(what) if what in L.PRESET_BY_KEY else L.new_light(what))
                light = self.place(base, point, normal)
                if self.on_object.isChecked() and owner is not None:
                    key = ops.add_to_object(self.app, owner, light)
                else:
                    key = ops.add_object(self.app, light)
                self.refresh(select=key)
            elif purpose == "several":
                keys = ops.add_objects(self.app, blend_import.moved_to(what, list(point)))
                self.refresh(select=keys[0])
                self.blender_note.setText(f"{tr('{n} lights loaded.', n=len(keys))} {self.blender_note.text()}".strip())
            elif purpose in ("move", "aim"):
                e = ops.entry(self.app.scene, self._key)
                if e is not None:
                    lt = dict(e["world"])
                    if purpose == "move":
                        lt = self.place(lt, point, normal if lt["type"] != "sun" else None)
                        if lt["type"] in ("spot", "sun") and normal is not None:
                            lt["dir"] = e["world"]["dir"]       # a moved spot keeps its aim
                    else:
                        d = [a - b for a, b in zip(point, lt["pos"])]
                        if sum(c * c for c in d) > 1e-12:
                            lt["dir"] = d
                    self._key = ops.update(self.app, self._key, lt, self._copies(e))
                    self.refresh()
        finally:
            self._end_pick()

    def _end_pick(self):
        self._picking = None
        win = getattr(self.app, "window", None)
        if win is not None and hasattr(win, "statusBar"):
            win.statusBar().clearMessage()
            activate = getattr(win, "_activate_tool", None)
            if callable(activate):
                activate("select")

    # ---- the buttons -----------------------------------------------------------------------
    def duplicate(self):
        e = ops.entry(self.app.scene, self._key)
        if e is None or e["source"] == "tab":
            return
        self._flush()
        e = ops.entry(self.app.scene, self._key)
        copy_ = dict(e["world"], id=L.new_id(), pos=[c + d for c, d in zip(e["world"]["pos"], (0.5, 0.0, 0.0))])
        if e["source"] == "object" and e["group"] is not None and len(e["key"][1]) == 1:
            key = ops.add_to_object(self.app, e["group"], copy_)
        else:
            key = (ops.add_free if e["source"] == "free" else ops.add_object)(self.app, copy_)
        self.refresh(select=key)

    def _chosen_light(self) -> tuple:
        """The chosen light as it is, and the name to keep it under; (None, "") with none."""
        self._flush()
        e = ops.entry(self.app.scene, self._key) if self._key is not None else None
        if e is None:
            return None, ""
        return dict(e["world"]), self._name_of(e)

    def _save_places(self) -> tuple:
        return (("comp_manager", "Save to the Library", self.save_current), ("save", "Save to disk…", self.save_to_disk))

    def save_current(self):
        """The chosen light into the Library's catalog."""
        light, name = self._chosen_light()
        said = library_link.keep_light(self, light, name) if light is not None else ""
        if said:
            self.blender_note.setText(said)

    def save_to_disk(self):
        """The chosen light to a file of its own, to use in another drawing."""
        light, name = self._chosen_light()
        if light is None:
            return
        start = Path(str(QSettings().value(_SETTINGS + "dir", "") or Path.home()))
        path, _f = QFileDialog.getSaveFileName(self, tr("Save the light"), str(start / ("".join(
            "-" if ch in '/\\:*?"<>|' else ch for ch in name) + light_file.SUFFIX)), self._file_filter())
        if not path:
            return
        try:
            done = light_file.write(path, light, name)
        except OSError as exc:
            self.blender_note.setText(tr("Could not save: {error}", error=exc))
            return
        QSettings().setValue(_SETTINGS + "dir", str(done.parent))
        self.blender_note.setText(tr("Saved {name} in {path}", name=name, path=done))

    @staticmethod
    def _file_filter(*suffixes) -> str:
        return f"{tr('Lights')} ({' '.join('*' + s for s in suffixes or (light_file.SUFFIX,))})"

    def load_from_file(self):
        """A saved light into this drawing: it goes where the next click says (a sun, over the model)."""
        start = str(QSettings().value(_SETTINGS + "dir", "") or Path.home())
        path, _f = QFileDialog.getOpenFileName(self, tr("Load a light"), start, self._file_filter(
            light_file.SUFFIX, light_file.OLD_SUFFIX, blend_import.EXTENSION))
        if not path:
            return
        if blend_import.is_blend(path):
            self._read_blend(path)
            return
        light = light_file.read(path)
        if light is None:
            self.blender_note.setText(tr("That file is not a light file."))
            return
        QSettings().setValue(_SETTINGS + "dir", str(Path(path).parent))
        if light["type"] == "sun":
            self._place_sun(light, aim=False)
        else:
            self.begin_pick("new", light)

    # -- a .blend: Blender reads it while the window stays usable --
    def _read_blend(self, path):
        """The lights of the .blend ``path``, those chosen when it has more than one."""
        found = self.find_blender() if callable(self.find_blender) else None
        if found is None:
            self.blender_note.setText(tr("Blender was not found: choose it in the Render Studio panel."))
            return
        self._stop_import()
        job = self._import = blend_import.BlendImport(found, path, self, kind="lights")

        def over(text=""):
            self._import = None
            self.load_btn.setEnabled(True)
            self.blender_note.setText(text)

        def done(items):
            over()
            QSettings().setValue(_SETTINGS + "dir", str(Path(path).parent))
            try:
                self._load_lights(blend_import.to_lights(items))
            except Exception as exc:  # noqa: BLE001 - say it, never crash the app
                _log.exception("could not load %s", Path(path).name)
                self.blender_note.setText(tr("Could not take the changes: {error}", error=exc))
                return
            self.blender_note.setText(blend_import.remarks(items))
        job.done.connect(done)
        job.failed.connect(over)
        job.stopped.connect(over)
        self.load_btn.setEnabled(False)
        self.blender_note.setText(tr("Reading {name} with Blender…", name=Path(path).name))
        job.start()

    def _stop_import(self):
        if self._import is not None:
            self._import.stop()
            self._import = None
            self.load_btn.setEnabled(True)
            self.blender_note.setText("")

    def _load_lights(self, lights):
        """One light goes where the next click says, as a saved one; several keep their arrangement around the click."""
        if len(lights) == 1 and lights[0]["type"] != "sun":
            self.begin_pick("new", lights[0])
        elif len(lights) == 1:
            self._place_sun(lights[0], aim=False)
        elif lights:
            self.begin_pick("several", lights)

    def delete(self):
        if self._key is None:
            return
        self._timer.stop()
        e = ops.entry(self.app.scene, self._key)
        if e is not None:
            ops.delete(self.app, self._key, self._copies(e))
        self._key = None
        self.refresh()

    def delete_key(self, key):
        """Supr on a light picked in the 3D view."""
        self._timer.stop()
        e = ops.entry(self.app.scene, key)
        if e is not None:
            ops.delete(self.app, key, self._copies(e))
        if key == self._key:
            self._key = None
        self.view_pick = None
        self.refresh()

    def selected_object(self):
        scene = self.app.scene
        groups = [g for g in getattr(scene, "selection", ()) or () if g in (scene.groups or ())]
        return groups[0] if len(groups) == 1 else None

    def attach_to_selection(self):
        group = self.selected_object()
        if group is None:
            self.blender_note.setText(tr("Select ONE object (a group or a component) in the model first."))
            return
        self._flush()
        self.refresh(select=ops.attach(self.app, self._key, group))

    def make_object(self):
        """The chosen light, kept apart until now, becomes an object of the drawing."""
        self._flush()
        if self._key is not None and self._key[0] == "free":
            self.refresh(select=ops.make_objects(self.app, [self._key])[0])

    def detach(self):
        self._flush()
        self.refresh(select=ops.detach(self.app, self._key))

    def convert(self):
        if self._key is None or self._key[0] != "tab":
            return
        self.refresh(select=ops.convert_tab(self.app, self._key[1]))

    # ---- the 3D view's pick -------------------------------------------------------------
    def on_view_pick(self, key):
        e = ops.entry(self.app.scene, key) if key is not None else None
        if e is not None and e["source"] == "own":          # the object it is, as any other
            QTimer.singleShot(0, lambda: self._pick_object(e["group"]))
            return
        self.view_pick = key
        if key is not None:
            self.select(key)
        self.app.viewport.update()

    def _pick_object(self, group):
        vp, scene = self.app.viewport, self.app.scene
        clear = getattr(vp, "clear_extension_pick", None)
        if callable(clear):
            clear(notify=False)
        top = group if group in scene.groups else next(
            (e["key"][1][0] for e in L.all_lights(scene) if e["group"] is group), None)
        if isinstance(top, str):                             # inside another object: that one
            top = L.find_group(scene, (top,))
        if top is not None and getattr(scene, "edit_group", None) is None:
            scene.select([top])
            ops.notify(self.app)

    def document_changed(self):
        self.view_pick = None
        if self._hand.held():
            self._refresh_late.start()      # never under the hand: it would put the controls back
            return
        if not self.isVisible():
            # Called on every edit and selection: with the tab out of sight
            # nobody reads the list, and building it walks the whole model.
            self._stale = True
            return
        self._stale = False
        self.refresh(select=self._follow_selection())

    def showEvent(self, ev):  # noqa: N802
        super().showEvent(ev)
        if getattr(self, "_stale", False):
            self._stale = False
            self.refresh(select=self._follow_selection())
        QTimer.singleShot(0, self._apply_view)      # (now in sight: its sample)
