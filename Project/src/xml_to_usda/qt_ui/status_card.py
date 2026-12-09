"""Compact program status and source summary for the main window."""

from __future__ import annotations

from html import escape
from pathlib import PurePosixPath, PureWindowsPath

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..models import ConversionPhase, ConversionTelemetry
from .wind_profile_switch import WindProfileSwitch


_CONVERSION_STEPS = (
    ("Prepare", frozenset((ConversionPhase.PREPARING,))),
    ("Normalize XML", frozenset((ConversionPhase.XML_NORMALIZATION,))),
    (
        "Resolve Geometry",
        frozenset((ConversionPhase.PROTOTYPE_RESOLUTION, ConversionPhase.FBX_IMPORT)),
    ),
    ("Resolve Materials", frozenset((ConversionPhase.MATERIAL_RESOLUTION,))),
    ("Write USDA", frozenset((ConversionPhase.USDA_WRITING,))),
)
_SPINNER_FRAMES = ("◴", "◷", "◶", "◵")


class ProgramStatusCard(QFrame):
    SUCCESS_RESET_MS = 5_000

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("PanelCard")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self._conversion_active = False
        self._active_step_index: int | None = None
        self._spinner_index = 0

        card_layout = QVBoxLayout(self)
        card_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("ProgramStatusScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.viewport().setAutoFillBackground(False)
        card_layout.addWidget(self.scroll)

        host = QWidget(self.scroll)
        host.setObjectName("ProgramStatusHost")
        host.setMinimumWidth(0)
        layout = QVBoxLayout(host)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)
        self.scroll.setWidget(host)

        self.wind_profile_switch = WindProfileSwitch(host)
        layout.addWidget(self.wind_profile_switch)
        self.wind_structure_warning = QLabel(host)
        self.wind_structure_warning.setWordWrap(True)
        self.wind_structure_warning.setObjectName("ProgramStatusWarning")
        self.wind_structure_warning.hide()
        layout.addWidget(self.wind_structure_warning)
        layout.addSpacing(18)
        title = QLabel("Status", host)
        title.setObjectName("ProgramStatusTitle")
        layout.addWidget(title)

        state_row = QHBoxLayout()
        state_row.setSpacing(8)
        self.state_indicator = QLabel("●", host)
        self.state_indicator.setObjectName("ProgramStatusIndicator")
        self.state_indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.state_label = QLabel("Ready", host)
        self.state_label.setObjectName("ProgramStatusState")
        state_row.addWidget(self.state_indicator, 0)
        state_row.addWidget(self.state_label, 1)
        layout.addLayout(state_row)

        self.status_label = QLabel("SpeedAssembly is ready.", host)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)
        self.status_label.setMinimumWidth(0)
        self.status_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.status_label)

        self.progress = QProgressBar(host)
        self.progress.setObjectName("ProgramStatusProgress")
        self.progress.setTextVisible(False)
        self.progress.hide()
        layout.addWidget(self.progress)

        self.steps_frame = QFrame(host)
        self.steps_frame.setObjectName("ProgramStatusSteps")
        steps_layout = QVBoxLayout(self.steps_frame)
        steps_layout.setContentsMargins(0, 2, 0, 2)
        steps_layout.setSpacing(6)
        self.step_labels: list[QLabel] = []
        self.step_markers: list[QLabel] = []
        for name, _phases in _CONVERSION_STEPS:
            row = QHBoxLayout()
            row.setSpacing(6)
            marker = QLabel("○", self.steps_frame)
            marker.setObjectName("ProgramStatusStepMarker")
            marker.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label = QLabel(name, self.steps_frame)
            label.setObjectName("ProgramStatusStep")
            label.setProperty("stepState", "pending")
            label.setMinimumWidth(0)
            label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.step_markers.append(marker)
            self.step_labels.append(label)
            row.addWidget(marker, 0)
            row.addWidget(label, 1)
            steps_layout.addLayout(row)
        self.steps_frame.hide()
        layout.addWidget(self.steps_frame)

        summary_title = QLabel("Current setup", host)
        summary_title.setObjectName("ProgramStatusSectionTitle")
        layout.addWidget(summary_title)
        self.mode_label = self._summary_label(host, "Mode", "Skeletal Assembly")
        self.skinning_label = self._summary_label(host, "Skinning Quality", "1 weight")
        self.material_label = self._summary_label(host, "Materials", "Source materials")
        self.source_label = self._summary_label(host, "Source", "No XML selected")
        self.bone_gap_warning_label = QLabel(host)
        self.bone_gap_warning_label.setObjectName("ProgramStatusWarning")
        self.bone_gap_warning_label.setWordWrap(True)
        self.bone_gap_warning_label.setMinimumWidth(0)
        self.bone_gap_warning_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.bone_gap_warning_label.hide()
        self.vertical_skeleton_warning_label = QLabel(host)
        self.vertical_skeleton_warning_label.setObjectName("ProgramStatusWarning")
        self.vertical_skeleton_warning_label.setWordWrap(True)
        self.vertical_skeleton_warning_label.setMinimumWidth(0)
        self.vertical_skeleton_warning_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.vertical_skeleton_warning_label.hide()
        self.winding_warning_label = QLabel(host)
        self.winding_warning_label.setObjectName("ProgramStatusWarning")
        self.winding_warning_label.setWordWrap(True)
        self.winding_warning_label.setMinimumWidth(0)
        self.winding_warning_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.winding_warning_label.hide()
        layout.addWidget(self.mode_label)
        layout.addWidget(self.skinning_label)
        layout.addWidget(self.material_label)
        layout.addWidget(self.source_label)
        layout.addWidget(self.bone_gap_warning_label)
        layout.addWidget(self.vertical_skeleton_warning_label)
        layout.addWidget(self.winding_warning_label)
        layout.addStretch(1)

        self._reset_timer = QTimer(self)
        self._reset_timer.setSingleShot(True)
        self._reset_timer.timeout.connect(self.set_ready)
        self._spinner_timer = QTimer(self)
        self._spinner_timer.setInterval(140)
        self._spinner_timer.timeout.connect(self._advance_spinner)
        self.set_ready()

    @staticmethod
    def _summary_label(parent: QWidget, title: str, value: str) -> QLabel:
        label = QLabel(parent)
        label.setObjectName("ProgramStatusSummary")
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setWordWrap(True)
        label.setMinimumWidth(0)
        label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        label.setText(_summary_html(title, value))
        label.setToolTip(value)
        return label

    def set_summary(
        self,
        *,
        mode: str | None = None,
        skinning_quality: int | None = None,
        skinning: str | None = None,
        skinning_title: str = "Skinning Quality",
        materials: str | None = None,
        source: str | None = None,
        materials_tooltip: str | None = None,
    ) -> None:
        values = (
            (self.mode_label, "Mode", mode, None),
            (
                self.skinning_label,
                skinning_title,
                skinning if skinning is not None else (
                    None if skinning_quality is None else f"{skinning_quality} weight{'s' if skinning_quality != 1 else ''}"
                ),
                None,
            ),
            (self.material_label, "Materials", materials, materials_tooltip),
            (self.source_label, "Source", source, None),
        )
        for label, title, value, tooltip in values:
            if value is None:
                continue
            label.setText(_summary_html(title, value))
            label.setToolTip(tooltip or value)

    def set_message(self, text: str) -> None:
        self.status_label.setText(_compact_path(text))
        self.status_label.setToolTip(text)

    def set_bone_gap_warning(self, groups: tuple[str, ...]) -> None:
        if not groups:
            self.bone_gap_warning_label.clear()
            self.bone_gap_warning_label.setToolTip("")
            self.bone_gap_warning_label.hide()
            return
        if len(groups) == 1:
            text = f"⚠ Missing bones: {groups[0]}"
        else:
            text = f"⚠ Missing bones in {len(groups)} groups"
        self.bone_gap_warning_label.setText(text)
        self.bone_gap_warning_label.setToolTip(", ".join(groups))
        self.bone_gap_warning_label.show()

    def set_vertical_skeleton_warning(self, joints: tuple[str, ...]) -> None:
        if not joints:
            self.vertical_skeleton_warning_label.clear()
            self.vertical_skeleton_warning_label.setToolTip("")
            self.vertical_skeleton_warning_label.hide()
            return
        self.vertical_skeleton_warning_label.setText(
            "⚠ Strictly vertical skeleton · skeletal output will be tilted 1° around its pivot"
        )
        self.vertical_skeleton_warning_label.setToolTip(", ".join(joints))
        self.vertical_skeleton_warning_label.show()

    def set_winding_warning(self, warning: tuple[int, int, str] | None) -> None:
        label = self.winding_warning_label
        if warning is None:
            label.clear()
            label.setToolTip("")
            label.hide()
            return
        triangles, meshes, example = warning
        label.setText(f"⚠ Possible shading issue · Winding disagrees with vertex normals on {triangles:,} triangles")
        label.setToolTip(f"Affected source objects: {meshes:,}. First affected object: {escape(example)}.")
        label.show()

    def set_passive_message(self, text: str) -> None:
        if self.state_label.property("statusState") == "working":
            self.set_message(text)
            return
        self.set_ready(text)

    def set_ready(self, message: str = "SpeedAssembly is ready.") -> None:
        self._reset_timer.stop()
        self._conversion_active = False
        self._active_step_index = None
        self._set_state("ready", "Ready", "●")
        self.set_message(message)
        self.progress.hide()
        self.steps_frame.hide()

    def begin_activity(self, title: str, message: str) -> None:
        self._reset_timer.stop()
        self._conversion_active = False
        self._active_step_index = None
        self._set_state("working", title, _SPINNER_FRAMES[0])
        self.set_message(message)
        self.progress.setRange(0, 0)
        self.progress.show()
        self.steps_frame.hide()

    def begin_conversion(self, message: str) -> None:
        self._reset_timer.stop()
        self._conversion_active = True
        self._active_step_index = 0
        self._set_state("working", "Converting Tree", _SPINNER_FRAMES[0])
        self.set_message(message)
        self.progress.setRange(0, 0)
        self.progress.show()
        self.steps_frame.show()
        self._render_steps()

    def set_conversion_telemetry(self, telemetry: ConversionTelemetry) -> None:
        if not self._conversion_active:
            self.begin_conversion("Preparing conversion job...")
        step_index = self._step_index(telemetry.phase)
        if step_index is not None:
            self._active_step_index = step_index
        self.set_message(_format_telemetry(telemetry))
        if telemetry.total_units > 0:
            self.progress.setRange(0, max(1, int(telemetry.total_units)))
            self.progress.setValue(max(0, min(int(telemetry.completed_units), int(telemetry.total_units))))
        else:
            self.progress.setRange(0, 0)
        self.progress.show()
        self.steps_frame.show()
        self._render_steps(completed=telemetry.phase == ConversionPhase.COMPLETED)

    def finish(self, outcome: str, message: str) -> None:
        labels = {
            "success": ("Success", "✓"),
            "warning": ("Warning", "!"),
            "error": ("Error", "!"),
            "cancelled": ("Cancelled", "×"),
        }
        if outcome not in labels:
            raise ValueError(f"Unsupported program status outcome: {outcome}")
        title, indicator = labels[outcome]
        self._set_state(outcome, title, indicator)
        self.set_message(message)
        self.progress.hide()
        if self._conversion_active:
            self.steps_frame.show()
            completed = outcome in ("success", "warning")
            self._render_steps(completed=completed, failed=not completed)
        else:
            self.steps_frame.hide()
        self._conversion_active = False
        if outcome == "success":
            self._reset_timer.start(self.SUCCESS_RESET_MS)
        else:
            self._reset_timer.stop()

    def _render_steps(self, *, completed: bool = False, failed: bool = False) -> None:
        active_index = self._active_step_index if self._active_step_index is not None else 0
        for index, (marker_label, label) in enumerate(zip(self.step_markers, self.step_labels)):
            if completed or index < active_index:
                state, marker = "complete", "✓"
            elif index == active_index:
                state, marker = ("failed", "!") if failed else ("active", _SPINNER_FRAMES[self._spinner_index])
            else:
                state, marker = "pending", "○"
            marker_label.setText(marker)
            for widget in (marker_label, label):
                widget.setProperty("stepState", state)
                _refresh_style(widget)

    @staticmethod
    def _step_index(phase: ConversionPhase) -> int | None:
        if phase == ConversionPhase.COMPLETED:
            return len(_CONVERSION_STEPS) - 1
        for index, (_name, phases) in enumerate(_CONVERSION_STEPS):
            if phase in phases:
                return index
        return None

    def _set_state(self, state: str, title: str, indicator: str) -> None:
        self.state_indicator.setText(indicator)
        self.state_label.setText(title)
        for widget in (self.state_indicator, self.state_label):
            widget.setProperty("statusState", state)
            _refresh_style(widget)
        if state == "working":
            self._spinner_index = 0
            self._spinner_timer.start()
        else:
            self._spinner_timer.stop()

    def _advance_spinner(self) -> None:
        self._spinner_index = (self._spinner_index + 1) % len(_SPINNER_FRAMES)
        self.state_indicator.setText(_SPINNER_FRAMES[self._spinner_index])
        if self._conversion_active:
            self._render_steps()


def _summary_html(title: str, value: str) -> str:
    escaped_value = escape(value).replace("\n", "<br>")
    return f'<span style="font-weight:600">{escape(title)}</span><br>{escaped_value}'


def _compact_path(text: str) -> str:
    for separator in (" to ", ": "):
        prefix, found, candidate = text.rpartition(separator)
        if not found:
            continue
        raw_path = candidate.strip().rstrip("/\\")
        windows_path = PureWindowsPath(raw_path)
        posix_path = PurePosixPath(raw_path)
        if windows_path.is_absolute():
            name = windows_path.name
        elif posix_path.is_absolute():
            name = posix_path.name
        else:
            continue
        if name:
            return f"{prefix}{separator.rstrip()}\n{name}"
    return text


def _format_telemetry(telemetry: ConversionTelemetry) -> str:
    text = telemetry.message or telemetry.phase.value.replace("_", " ").title()
    details: list[str] = []
    if telemetry.total_units > 0:
        details.append(f"{telemetry.completed_units}/{telemetry.total_units}")
    if telemetry.output_bytes_written > 0:
        details.append(f"{telemetry.output_bytes_written:,} bytes")
    if telemetry.elapsed_seconds > 0:
        details.append(f"{telemetry.elapsed_seconds:.1f}s")
    return f"{text}  ·  {' · '.join(details)}" if details else text


def _refresh_style(widget: QWidget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()
