# SPDX-License-Identifier: GPL-3.0-or-later
"""The rendered sample of the materials' and the lights' windows: always in sight above the settings, which scroll under
it, and as tall as the person drags it (the grip between the two; a double click gives its first height back)."""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QSplitter, QSplitterHandle, QVBoxLayout, QWidget

MIN_HEIGHT = 90                 # px: a smaller sample says nothing
MIN_SETTINGS = 160              # …and what the settings under it always keep
MAX_SIDE = 960                  # the longest side Blender is asked for (it is a quick sample)


class SampleView(QLabel):
    """The picture, as big as its place lets it be, or the words that say there is none yet. ``wanted`` is said when its
    place has kept a new size for a moment: the picture is then rendered at that size."""
    wanted = Signal()

    def __init__(self, parent=None):
        super().__init__("", parent)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("color: gray")
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.picture = QPixmap()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self.wanted)

    def show_picture(self, picture: QPixmap) -> None:
        self.picture = QPixmap(picture)
        self.setText("")
        self.update()

    def say(self, words: str) -> None:
        self.picture = QPixmap()
        self.setText(words)

    def render_size(self) -> tuple[int, int]:
        """The size to render the sample at: the place's own."""
        w, h = max(80, self.width()), max(60, self.height())
        k = min(1.0, MAX_SIDE / max(w, h))
        return int(w * k), int(h * k)

    def resizeEvent(self, ev):  # noqa: N802 (Qt)
        super().resizeEvent(ev)
        self._timer.start()

    def paintEvent(self, ev):  # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 6, 6)
        p.fillPath(path, QColor(128, 128, 128, 30))
        if not self.picture.isNull():
            size = self.picture.size().scaled(self.size(), Qt.KeepAspectRatio)
            p.setClipPath(path)
            p.drawPixmap((self.width() - size.width()) // 2, (self.height() - size.height()) // 2,
                         size.width(), size.height(), self.picture)
        p.end()
        super().paintEvent(ev)


class _Grip(QSplitterHandle):
    def paintEvent(self, _ev):  # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(self.palette().mid().color(), 2, Qt.SolidLine, Qt.RoundCap))
        x, y = self.width() / 2, self.height() / 2
        for dy in (-2, 2):
            p.drawLine(int(x - 14), int(y + dy), int(x + 14), int(y + dy))
        p.end()

    def mouseDoubleClickEvent(self, _ev):  # noqa: N802 (Qt)
        self.splitter().set_height(self.splitter().first_height)


class SampleSplitter(QSplitter):
    """The sample over the settings; ``margin``: what it leaves at the right. Its height is the same in both windows, and
    kept."""
    setting = "render_studio/sample_height"
    first_height = 200

    def __init__(self, margin: int = 0, parent=None):
        super().__init__(Qt.Vertical, parent)
        setting, first_height = self.setting, self.first_height
        try:
            self.height_wanted = int(QSettings().value(setting, first_height))
        except (TypeError, ValueError):
            self.height_wanted = first_height
        self.setChildrenCollapsible(False)
        self.setHandleWidth(12)
        self.pane = QWidget()
        self.pane.setMinimumHeight(MIN_HEIGHT)
        self.pane_layout = QVBoxLayout(self.pane)
        self.pane_layout.setContentsMargins(0, 0, margin, 0)
        self.pane_layout.setSpacing(0)
        self.addWidget(self.pane)
        self.splitterMoved.connect(self._moved)

    def createHandle(self):  # noqa: N802 (Qt)
        grip = _Grip(self.orientation(), self)
        grip.setToolTip(self.grip_tip())
        return grip

    @staticmethod
    def grip_tip() -> str:
        from .i18n import tr
        return tr("Drag to change the sample's size. Double click: its first size.")

    def set_settings(self, widget) -> None:
        """What goes under the sample (the settings' scroll area)."""
        widget.setMinimumHeight(MIN_SETTINGS)
        self.addWidget(widget)
        self.setStretchFactor(0, 0)
        self.setStretchFactor(1, 1)

    def show_sample(self, on: bool) -> None:
        if self.pane.isVisibleTo(self) != bool(on):
            self.pane.setVisible(bool(on))
            self._place()

    def set_height(self, height: int) -> None:
        self.height_wanted = max(MIN_HEIGHT, int(height))
        QSettings().setValue(self.setting, self.height_wanted)
        self._place()

    def _moved(self, *_a) -> None:
        self.height_wanted = self.sizes()[0]
        QSettings().setValue(self.setting, self.height_wanted)

    def _place(self) -> None:
        room = self.height() - self.handleWidth()
        if self.count() > 1 and self.pane.isVisibleTo(self) and room > 0:
            top = max(MIN_HEIGHT, min(self.height_wanted, room - MIN_SETTINGS))
            self.setSizes([top, max(1, room - top)])

    def resizeEvent(self, ev):  # noqa: N802 (Qt)
        super().resizeEvent(ev)
        self._place()

    def minimumSizeHint(self):  # noqa: N802 (Qt)
        hint = super().minimumSizeHint()
        return QSize(hint.width(), min(hint.height(), MIN_HEIGHT + MIN_SETTINGS + self.handleWidth()))
