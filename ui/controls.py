from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)


class FloatSlider(QWidget):
    """Compact dark-themed float slider with live formatted readout."""

    valueChanged = Signal(float)

    def __init__(
        self,
        label: str,
        minimum: float,
        maximum: float,
        value: float,
        decimals: int = 2,
        suffix: str = "",
        steps: int = 1000,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._min = float(minimum)
        self._max = float(maximum)
        self._steps = int(steps)
        self._decimals = int(decimals)
        self._suffix = suffix

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)

        self.name_label = QLabel(label)
        self.name_label.setMinimumWidth(92)
        self.name_label.setStyleSheet("color: #B0BACD;")

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, self._steps)
        self.slider.valueChanged.connect(self._on_slider_changed)

        self.val_label = QLabel()
        self.val_label.setObjectName("ValueLabel")
        self.val_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        layout.addWidget(self.name_label)
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.val_label)

        self.set_value(value, emit=False)

    def _float_to_pos(self, val: float) -> int:
        t = (val - self._min) / max(self._max - self._min, 1e-9)
        t = max(0.0, min(1.0, t))
        return int(round(t * self._steps))

    def _pos_to_float(self, pos: int) -> float:
        t = pos / float(max(self._steps, 1))
        return self._min + t * (self._max - self._min)

    def _format_val(self, val: float) -> str:
        return f"{val:.{self._decimals}f}{self._suffix}"

    def _on_slider_changed(self, pos: int) -> None:
        val = self._pos_to_float(pos)
        self.val_label.setText(self._format_val(val))
        self.valueChanged.emit(val)

    def value(self) -> float:
        return self._pos_to_float(self.slider.value())

    def set_value(self, val: float, emit: bool = False) -> None:
        val = max(self._min, min(self._max, float(val)))
        pos = self._float_to_pos(val)
        self.slider.blockSignals(not emit)
        self.slider.setValue(pos)
        self.slider.blockSignals(False)
        self.val_label.setText(self._format_val(val))


class EffectCard(QFrame):
    """Collapsible dark card for a toggleable shader effect or parameter group."""

    toggled = Signal(bool)

    def __init__(
        self,
        title: str,
        toggleable: bool = True,
        checked: bool = False,
        expanded: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("EffectCard")
        self._toggleable = toggleable
        self._expanded = expanded

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        self.checkbox: Optional[QCheckBox] = None
        if toggleable:
            self.checkbox = QCheckBox(title)
            self.checkbox.setChecked(checked)
            self.checkbox.toggled.connect(self._on_checked)
            header.addWidget(self.checkbox, 1)
            self._set_active_style(checked)
        else:
            lbl = QLabel(title)
            lbl.setStyleSheet("font-weight: 700; color: #E2E8F0;")
            header.addWidget(lbl, 1)

        self.fold_btn = QPushButton("▾" if expanded else "▸")
        self.fold_btn.setFixedSize(22, 22)
        self.fold_btn.setStyleSheet(
            "QPushButton { background: transparent; border: none; color: #8A94A8; padding: 0; }"
            "QPushButton:hover { color: #FFFFFF; }"
        )
        self.fold_btn.clicked.connect(self._toggle_fold)
        header.addWidget(self.fold_btn)
        root.addLayout(header)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(2, 4, 2, 2)
        self.body_layout.setSpacing(4)
        self.body.setVisible(expanded)
        root.addWidget(self.body)

    def _set_active_style(self, active: bool) -> None:
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def _on_checked(self, state: bool) -> None:
        self._set_active_style(state)
        self.toggled.emit(state)

    def _toggle_fold(self) -> None:
        self._expanded = not self._expanded
        self.body.setVisible(self._expanded)
        self.fold_btn.setText("▾" if self._expanded else "▸")

    def set_checked(self, state: bool) -> None:
        if self.checkbox is not None:
            self.checkbox.blockSignals(True)
            self.checkbox.setChecked(state)
            self.checkbox.blockSignals(False)
            self._set_active_style(state)

    def add_slider(
        self,
        label: str,
        minimum: float,
        maximum: float,
        value: float,
        on_change: Callable[[float], None],
        decimals: int = 2,
        suffix: str = "",
    ) -> FloatSlider:
        s = FloatSlider(label, minimum, maximum, value, decimals=decimals, suffix=suffix)
        s.valueChanged.connect(on_change)
        self.body_layout.addWidget(s)
        return s
