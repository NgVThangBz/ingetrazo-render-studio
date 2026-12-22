# SPDX-License-Identifier: GPL-3.0-or-later
"""When a change made by hand is finished. A slider being dragged only says its number; what the change costs (writing it in the
document, which the whole program follows, and rendering the sample) waits until it is let go. The same while an arrow key or a
number box's arrow is held down. The wheel has no «let go»: there a short pause ends the change.

``Hand(window)`` watches the window's sliders and number boxes. ``hand.settle(slot)`` gives a stand-in for a single-shot
``QTimer`` (``start``, ``stop``, ``isActive``): with the control held, its slot runs when it is released; else after the pause.
On release the slots run in the order they were made."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QAbstractSpinBox, QSlider, QWidget

PAUSE = 350                 # ms without a change that end it, where nothing is held down

_STEPS = {Qt.Key_Up, Qt.Key_Down, Qt.Key_PageUp, Qt.Key_PageDown}
_KEYS = {QSlider: _STEPS | {Qt.Key_Left, Qt.Key_Right, Qt.Key_Home, Qt.Key_End}, QAbstractSpinBox: _STEPS}


class Settle:
    """One thing to do when the change is finished."""

    def __init__(self, hand: "Hand", slot):
        self._hand, self._slot, self._due = hand, slot, False
        self._timer = QTimer(hand)
        self._timer.setSingleShot(True)
        self._timer.setInterval(PAUSE)
        self._timer.timeout.connect(self.run)

    def start(self) -> None:
        self._due = True
        if not self._hand.busy():
            self._timer.start()

    def stop(self) -> None:
        self._due = False
        self._timer.stop()

    def isActive(self) -> bool:                      # noqa: N802 - as QTimer's
        return self._due

    def run(self) -> None:
        """Now, when it is due."""
        if self._due:
            self.stop()
            self._slot()


class Hand(QObject):
    def __init__(self, window: QWidget):
        super().__init__(window)
        self._window = window
        self._held = None                            # (the control, "mouse" or the key) while something is held down
        self._finishing = False
        self._settles = []

    def settle(self, slot) -> Settle:
        self._settles.append(Settle(self, slot))
        return self._settles[-1]

    def watch(self) -> None:
        """Every slider and number box the window has now."""
        for kind in (QSlider, QAbstractSpinBox):
            for control in self._window.findChildren(kind):
                control.installEventFilter(self)

    def held(self) -> bool:
        """Whether a control is being dragged or held down."""
        return self._held is not None

    def busy(self) -> bool:
        """Whether what is due waits for the end of it (also while the ones before it are running)."""
        return self._held is not None or self._finishing

    def let_go(self) -> None:
        """As if the control had been released, for whoever runs what is due by itself."""
        self._held = None

    def finish(self) -> None:
        """Do now all that is due, without waiting."""
        self._held = None
        before, self._finishing = self._finishing, True
        try:
            for one in self._settles:
                one.run()
        finally:
            self._finishing = before

    def _release(self, control) -> None:
        # after the control has had the event itself, and unless it has been taken again meanwhile
        held = self._held

        def end():
            if held is not None and self._held is held:
                self.finish()
        QTimer.singleShot(0, self, end)

    def eventFilter(self, control, event) -> bool:   # noqa: N802 (Qt)
        kind = event.type()
        if kind in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
            if event.button() == Qt.LeftButton and control.isEnabled():
                self._held = (control, "mouse")
        elif kind == QEvent.MouseButtonRelease:
            if event.button() == Qt.LeftButton:
                self._release(control)
        elif kind == QEvent.KeyPress:
            keys = _KEYS[QSlider if isinstance(control, QSlider) else QAbstractSpinBox]
            if event.key() in keys and self._held is None:
                self._held = (control, event.key())
            elif event.key() in (Qt.Key_Return, Qt.Key_Enter) and isinstance(control, QAbstractSpinBox):
                control.interpretText()              # the number typed is the one wanted: at once, and the window's
                control.selectAll()                  # default button is not pressed by it
                self.finish()
                return True
        elif kind == QEvent.KeyRelease:
            if self._held is not None and self._held[1] == event.key() and not event.isAutoRepeat():
                self._release(control)
        elif self._held is not None and self._held[0] is control:
            if kind in (QEvent.Hide, QEvent.EnabledChange) or (kind == QEvent.FocusOut and self._held[1] != "mouse"):
                self._release(control)               # it will not say when it is let go
        return False
