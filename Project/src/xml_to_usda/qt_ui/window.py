"""Frameless PySide6 shell for the primary operator UI.

Layer: UI.

This shell keeps the glassmorphism direction isolated from the retired Tk
GUI while reusing the same conversion, discovery, wind, and settings services.
"""

from __future__ import annotations

import os
import time
import contextlib
import traceback
from html import escape
from collections import OrderedDict
from copy import deepcopy
from dataclasses import dataclass, replace
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, QSignalBlocker, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QCursor, QFont, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QAbstractSlider,
    QAbstractSpinBox,
    QLayout,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QApplication,
    QScrollBar,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QStyleOptionButton,
    QStylePainter,
    QTabBar,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..cache_maintenance import (
    CacheMaintenanceSummary,
    clear_application_cache,
    summarize_application_cache,
    sweep_application_cache,
)
from ..diagnostics_bundle import build_diagnostics_bundle_request, export_diagnostics_bundle
from ..discovery_service import SourceDiscoveryRequest, SourceDiscoveryResult
from ..fbx_payload_cache import (
    FbxPayloadCacheSummary,
    clear_fbx_payload_cache,
    summarize_fbx_payload_cache,
    sweep_fbx_payload_cache,
)
from ..gui_formatters import format_wind_group_summary, format_wind_json_result
from ..models import CleanupPolicy, ConversionMode, ConversionRequest, DynamicWindData, OutputMode, PrototypeSourceMode, ScatteredRigMode
from ..output_resolution import OutputPathError
from ..proxy_mesh_service import (
    ProxyMeshError,
    ProxyMeshResult,
    ProxyMeshSettings,
    ProxyMeshSourceRequest,
    derive_proxy_usda_output_path,
    prepare_proxy_mesh_source_request,
    proxy_source_signature,
    update_proxy_collision,
)
from ..viewport_scene import ViewportScene
from ..fracture_export_service import FractureCapMaterialSetting, FractureExportRequest
from ..fracture_preview_service import (
    FracturePreviewSettings,
    FracturePreviewSourceRequest,
    prepare_fracture_preview_source_request,
)
from ..fracture_viewport_scene import build_fracture_viewport_scene
from ..runtime_paths import resolve_runtime_paths
from ..version import application_title, build_details
from ..wind_external_skeleton import ExternalSkeletonChoicesResult
from ..wind_operator_state import restore_wind_data, update_wind_session, wind_group_records
from ..wind_profiles import FORCE_BASED, LEGACY
from ..settings_service import (
    FACTORY_DEFAULT_PRESET_NAME,
    factory_default_preset,
    load_gui_preset,
    save_gui_preset,
    sorted_gui_presets,
)
from .adjust_ui import AdjustUiDialog
from .background_jobs import QtBackgroundJobsController
from .dependencies import QtUiDependencies
from .dialogs import SupportDialog, TextDialog
from .documentation import open_documentation
from .operator_state import (
    SETTINGS_DIR,
    SETTINGS_PATH,
    apply_preset_to_operator_state,
    load_base_material_records,
    load_operator_state,
    load_part_source_records,
    load_wind_group_records,
    preset_from_operator_state,
    save_nested_input_settings,
)
from .panels import GeometryTabPanel, MaterialsTabPanel, WindTabPanel
from .persistence import (
    UiShellState,
    default_ui_theme_export_path,
    default_ui_theme_overrides_path,
    save_ui_shell_state,
    save_ui_theme_overrides,
)
from .fracture_preview import FracturePreviewDialog
from .part_preview import PartPrototypePreviewDialog
from .preview_shell import configure_preview_dialog, focus_preview_dialog
from .proxy_preview import ProxyPreviewDialog
from .status_card import ProgramStatusCard
from .wind_preview import WindPreviewDialog
from .widget_style import install_widget_style
from .theme import (
    BUTTON_OUTLINE_COLOR,
    ResolvedTheme,
    ThemeOverrides,
    ThemeSpec,
    build_stylesheet,
    compute_screen_scale,
    compute_cover_source_rect,
    load_bundled_theme,
    resolve_theme_asset,
    scale_theme_for_runtime,
    theme_to_payload,
    write_theme_payload,
)
from ..runtime_trace import RuntimeTraceLogger as QtTraceLogger, trace_path_for_settings_dir


class RoundedTabBar(QTabBar):
    """Paint shell tabs directly because QTabBar does not clip QSS radii reliably."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tab_fill = QColor()
        self._selected_fill = QColor()
        self._hover_fill = QColor()
        self._text_color = QColor()
        self._radius = 0
        self._tab_gap = 0
        self._hovered_index = -1
        self.setMouseTracking(True)

    def apply_theme(self, theme: ResolvedTheme) -> None:
        self._tab_fill = QColor(theme.colors["tab_fill"])
        self._selected_fill = QColor(theme.colors["tab_selected_fill"])
        self._hover_fill = QColor(theme.colors.get("tab_hover_fill", theme.colors["accent_fill"]))
        self._text_color = QColor(theme.colors["tab_text"])
        self._radius = int(theme.radii.get("tab", theme.radii["button"]))
        self._tab_gap = int(theme.spacing["control_gap"])
        self.updateGeometry()
        self.update()

    def tabSizeHint(self, index: int) -> QSize:  # type: ignore[override]
        size = super().tabSizeHint(index)
        return QSize(size.width() + self._tab_gap, size.height())

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        for index in range(self.count()):
            rect = self.tabRect(index)
            painted_rect = QRectF(rect).adjusted(0.5, 0.5, -self._tab_gap - 0.5, -0.5)
            fill = self._selected_fill if index == self.currentIndex() else self._hover_fill if index == self._hovered_index else self._tab_fill
            painter.setBrush(fill)
            painter.setPen(QPen(QColor(BUTTON_OUTLINE_COLOR), 1.0))
            painter.drawRoundedRect(painted_rect, self._radius, self._radius)
            painter.setPen(self._text_color)
            font = self.font()
            font.setWeight(QFont.Weight.DemiBold if index == self.currentIndex() else QFont.Weight.Normal)
            painter.setFont(font)
            painter.drawText(painted_rect, Qt.AlignmentFlag.AlignCenter, self.tabText(index))
            painter.setPen(Qt.PenStyle.NoPen)
        painter.end()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        hovered_index = self.tabAt(event.position().toPoint())
        if hovered_index != self._hovered_index:
            self._hovered_index = hovered_index
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.update()
        super().leaveEvent(event)


@dataclass(frozen=True)
class WindowAssets:
    background: QPixmap
    panel_blur: QPixmap
    noise: QPixmap


_CONVERSION_MODE_LABELS = {
    ConversionMode.SKELETAL_ASSEMBLY: "Skeletal Assembly",
    ConversionMode.SKELETAL_PARTS: "Skeletal Assembly Parts",
    ConversionMode.STATIC_ASSEMBLY: "Static Assembly",
    ConversionMode.STATIC_PARTS: "Static Assembly Parts",
    ConversionMode.PVE_GROWTH: "PVE Growth Data (UE 5.8)",
}
PARTS_FOLDER_SUFFIXES = {
    ConversionMode.SKELETAL_PARTS: "SkeletalParts",
    ConversionMode.STATIC_PARTS: "StaticParts",
}


def _scattered_rig_mode_label(mode: ScatteredRigMode) -> str:
    return {
        ScatteredRigMode.WHOLE_MESH_SKINNED: "Whole Mesh (Skinned)",
        ScatteredRigMode.PER_CLUSTER_RIGID: "Per Cluster (Rigid)",
        ScatteredRigMode.PER_CLUSTER_SKINNED: "Per Cluster (Skinned)",
        ScatteredRigMode.PER_INSTANCE_RIGID: "Per Instance (Rigid · Warning)",
    }[mode]


def _conversion_mode_tooltip(mode_key: str) -> str:
    return {
        "skeletal_assembly": "Export a skeletal Nanite Assembly with the tree skeleton and instanced parts.",
        "skeletal_parts": "Export each unique part as a separate USDA file with its own skeleton.",
        "static_assembly": "Export a rigid Nanite Assembly with instanced parts and no skeleton.",
        "static_parts": "Export each unique part as a separate static mesh in USDA format.",
        "pve_growth": "Exports branch hierarchy and radii as JSON for Unreal Engine 5.8's Growth Data Loader.",
    }.get(mode_key, "Choose what to export.")


class ConversionActionButton(QPushButton):
    def set_mode_caption(self, caption: str) -> None:
        self._mode_caption = caption
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        caption = getattr(self, "_mode_caption", "")
        if not caption:
            super().paintEvent(event)
            return

        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.text = ""
        painter = QStylePainter(self)
        painter.drawControl(QStyle.ControlElement.CE_PushButton, option)
        painter.setPen(option.palette.color(QPalette.ColorRole.ButtonText))
        painter.setFont(self.font())
        alignment = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter
        painter.drawText(self.rect().translated(0, -6), alignment, self.text())

        caption_font = QFont(self.font())
        caption_font.setWeight(QFont.Weight.Normal)
        caption_font.setPixelSize(max(8, round(self.fontMetrics().height() * 0.59)))
        painter.setFont(caption_font)
        painter.setOpacity(0.65)
        caption = painter.fontMetrics().elidedText(caption, Qt.TextElideMode.ElideRight, self.width() - 10)
        painter.drawText(self.rect().translated(0, 9), alignment, caption)


def _format_bytes(value: int) -> str:
    amount = float(max(0, value))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024.0 or unit == "TB":
            return f"{amount:.1f} {unit}" if unit != "B" else f"{int(amount)} B"
        amount /= 1024.0
    return f"{int(value)} B"


def _fracture_preview_trace_payload(settings: FracturePreviewSettings) -> dict[str, object]:
    fracture = settings.fracture
    collision = settings.collision
    return {
        "target_branch_count": fracture.target_piece_count,
        "force_stump_piece": fracture.force_stump_piece,
        "separate_stems": fracture.separate_stems,
        "branch_height_bias": fracture.branch_height_bias,
        "generate_caps": fracture.generate_caps,
        "detailed_cuts_enabled": fracture.detailed_cuts_enabled,
        "detailed_cut_intensity": fracture.detailed_cut_intensity,
        "detailed_cut_scale": fracture.detailed_cut_scale,
        "detailed_cut_density": fracture.detailed_cut_density,
        "detailed_cut_max_bend_angle": fracture.detailed_cut_max_bend_angle,
        "pinned_cut_joint_tokens": fracture.pinned_cut_joint_tokens,
        "collision_enabled": collision.enabled,
        "collision_mode": collision.mode.value,
        "collision_include_parts": collision.include_instance_parts,
        "final_polycount": settings.final_polycount,
        "base_mesh_priority": settings.base_mesh_priority,
        "branch_prune_aggression": settings.branch_prune_aggression,
        "max_base_faces_per_piece": settings.max_base_faces_per_piece,
        "max_prototype_faces": settings.max_prototype_faces,
    }


def _fracture_preview_visual_only_settings_changed(
    previous: FracturePreviewSettings,
    current: FracturePreviewSettings,
) -> bool:
    previous_collision = previous.collision
    current_collision = current.collision
    normalized_previous_collision = replace(
        previous_collision,
        sphere_radius_scale=current_collision.sphere_radius_scale,
        capsule_scale=current_collision.capsule_scale,
        capsule_scale_by_length=current_collision.capsule_scale_by_length,
        ghost_opacity=current_collision.ghost_opacity,
    )
    return replace(previous, collision=normalized_previous_collision) == current


def _widget_trace_name(widget: QWidget) -> str:
    text = ""
    if hasattr(widget, "text"):
        try:
            text = str(widget.text()).replace("\n", " ").strip()
        except RuntimeError:
            text = ""
    if text:
        return text
    object_name = widget.objectName()
    if object_name:
        return object_name
    return type(widget).__name__


class PathLineEdit(QLineEdit):
    pathChanged = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._full_text = ""
        self.textEdited.connect(self._handle_text_edited)

    def text(self) -> str:  # type: ignore[override]
        return self._full_text

    def setText(self, text: str) -> None:  # type: ignore[override]
        self._full_text = text or ""
        self._sync_visible_text(emit_signal=True)

    def focusInEvent(self, event) -> None:  # type: ignore[override]
        self._sync_visible_text(emit_signal=False)
        super().focusInEvent(event)
        if self._full_text:
            QTimer.singleShot(0, self.selectAll)

    def focusOutEvent(self, event) -> None:  # type: ignore[override]
        self._full_text = super().text()
        super().focusOutEvent(event)
        self._sync_visible_text(emit_signal=False)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if not self.hasFocus():
            self._sync_visible_text(emit_signal=False)

    def _handle_text_edited(self, text: str) -> None:
        self._full_text = text
        self.pathChanged.emit(self._full_text)

    def _sync_visible_text(self, *, emit_signal: bool) -> None:
        display_text = self._full_text if self.hasFocus() else self._compact_path(self._full_text)
        with QSignalBlocker(self):
            super().setText(display_text)
        if emit_signal:
            self.pathChanged.emit(self._full_text)

    @staticmethod
    def _compact_path(text: str) -> str:
        # The unfocused preview intentionally shows only the tail of the path so
        # operators can scan the last folder + file name at a glance while the
        # focused state still exposes the full path for copy/edit workflows.
        normalized = text.strip().replace("/", "\\")
        if not normalized:
            return ""
        parts = [part for part in normalized.split("\\") if part]
        if len(parts) <= 1:
            return parts[0] if parts else normalized
        return f"...\\{parts[-2]}\\{parts[-1]}"


class WindowControlButton(QPushButton):
    """Draw caption marks without font baseline or glyph-bearing offsets."""

    def __init__(self, symbol: str, parent: QWidget) -> None:
        super().__init__(parent)
        self._symbol = symbol
        self.setAccessibleName(symbol.capitalize())

    def paintEvent(self, event) -> None:  # type: ignore[override]
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        extent = self.iconSize().width()
        rect = QRectF((self.width() - extent) / 2, (self.height() - extent) / 2, extent, extent)
        pen = QPen(self.palette().color(QPalette.ColorRole.ButtonText))
        pen.setWidthF(max(1.0, extent / 8))
        painter.setPen(pen)
        if self._symbol == "minimize":
            painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        elif self._symbol == "maximize":
            painter.drawRect(rect)
        else:
            painter.drawLine(rect.topLeft(), rect.bottomRight())
            painter.drawLine(rect.topRight(), rect.bottomLeft())


class TitleBar(QFrame):
    def __init__(self, window: "MainWindow", theme: ResolvedTheme) -> None:
        super().__init__(window)
        self._window = window
        self._drag_origin: QPoint | None = None
        self.setObjectName("TitleBar")

        self._layout = QHBoxLayout(self)

        self.help_button = QPushButton("Documentation", self)
        self.help_button.setObjectName("HelpTitleButton")
        self.help_button.setToolTip("Open SpeedAssembly documentation in your browser.")
        self.help_button.clicked.connect(window.open_help_dialog)
        self._layout.addWidget(self.help_button, 0, Qt.AlignmentFlag.AlignLeft)

        self.log_button = QPushButton("LOG", self)
        self.log_button.setObjectName("TitlePillButton")
        self.log_button.clicked.connect(window.open_log_dialog)
        self._layout.addWidget(self.log_button, 0, Qt.AlignmentFlag.AlignLeft)

        self.support_button = QPushButton("Support", self)
        self.support_button.setObjectName("TitlePillButton")
        self.support_button.clicked.connect(window.open_support_dialog)
        self._layout.addWidget(self.support_button, 0, Qt.AlignmentFlag.AlignLeft)

        self.adjust_button = QPushButton("Adjust UI", self)
        self.adjust_button.setObjectName("AdjustUiButton")
        self.adjust_button.clicked.connect(window.open_adjust_ui_dialog)
        self._layout.addWidget(self.adjust_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.adjust_button.hide()

        self.preset_host = QWidget(self)
        self.preset_host.setObjectName("TitlePresetHost")
        self.preset_layout = QHBoxLayout(self.preset_host)
        self.preset_layout.setContentsMargins(0, 0, 0, 0)
        self.preset_layout.setSpacing(0)
        self._layout.addWidget(self.preset_host, 0, Qt.AlignmentFlag.AlignLeft)

        self.settings_button = QPushButton("⚙", self)
        self.settings_button.setObjectName("GlobalSettingsButton")
        self.settings_button.setToolTip("Global settings")
        self.settings_button.clicked.connect(window.open_global_settings_dialog)
        self._layout.addWidget(self.settings_button)
        self._layout.addStretch(1)

        self.version_label = QLabel(application_title(), self)
        self.version_label.setObjectName("ApplicationVersionLabel")
        self.version_label.setToolTip(build_details())
        self._layout.addWidget(self.version_label)

        self.minimize_button = WindowControlButton("minimize", self)
        self.minimize_button.setObjectName("WindowButton")
        self.minimize_button.clicked.connect(window.showMinimized)
        self._layout.addWidget(self.minimize_button)

        self.maximize_button = WindowControlButton("maximize", self)
        self.maximize_button.setObjectName("WindowButton")
        self.maximize_button.clicked.connect(window.toggle_maximized)
        self._layout.addWidget(self.maximize_button)

        self.close_button = WindowControlButton("close", self)
        self.close_button.setObjectName("CloseWindowButton")
        self.close_button.clicked.connect(window.close)
        self._layout.addWidget(self.close_button)

        self.apply_theme(theme)

    def apply_theme(self, theme: ResolvedTheme) -> None:
        spacing = theme.spacing["control_gap"]
        self.version_label.ensurePolished()
        self.version_label.setFixedWidth(self.version_label.sizeHint().width())
        edge_padding = max(spacing, 18)
        self._layout.setContentsMargins(edge_padding, 2, edge_padding, 2)
        self._layout.setSpacing(max(8, spacing - 2))
        titlebar_height = int(theme.control_heights["titlebar"])
        icon_font_size = int(theme.chrome.get("icon_font_size", round(theme.font_sizes['body'] * 12 / 13)))
        button_size = max(int(theme.chrome.get("window_button_size", 38)), icon_font_size * 3)
        pill_height = max(
            int(theme.chrome.get("title_pill_height", 24)),
            self._minimum_text_button_height(
                self.help_button,
                self.log_button,
                self.support_button,
            ),
        )
        adjust_height = max(
            int(theme.chrome.get("adjust_ui_button_height", pill_height)),
            self._minimum_text_button_height(self.adjust_button),
        )
        self.setFixedHeight(max(24, titlebar_height + 4, pill_height + 8, adjust_height + 8, button_size + 8))
        self.help_button.setFixedWidth(
            max(
                int(theme.chrome.get("title_pill_width", 78)) + 28,
                self._minimum_text_button_width(self.help_button),
            )
        )
        self.help_button.setFixedHeight(pill_height)
        self.log_button.setFixedWidth(int(theme.chrome.get("title_pill_width", 78)))
        self.log_button.setFixedHeight(pill_height)
        self.support_button.setFixedWidth(int(theme.chrome.get("title_pill_width", 78)) + 20)
        self.support_button.setFixedHeight(pill_height)
        self.adjust_button.setFixedWidth(int(theme.chrome.get("adjust_ui_button_width", 104)))
        self.adjust_button.setFixedHeight(adjust_height)
        self.preset_host.setFixedHeight(max(button_size, pill_height, adjust_height))
        self.settings_button.setFixedSize(button_size, button_size)
        caption_button_size = round(button_size / 2)
        for button in (self.minimize_button, self.maximize_button, self.close_button):
            button.setFixedSize(caption_button_size, caption_button_size)
            symbol_size = round(icon_font_size * 1.25 / 2)
            button.setIconSize(QSize(symbol_size, symbol_size))

    @staticmethod
    def _minimum_text_button_height(*buttons: QPushButton) -> int:
        for button in buttons:
            button.ensurePolished()
        return max((button.fontMetrics().height() + 6 for button in buttons), default=0)

    @staticmethod
    def _minimum_text_button_width(button: QPushButton) -> int:
        button.ensurePolished()
        return button.fontMetrics().horizontalAdvance(button.text()) + 32

    def mouseDoubleClickEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self._window.toggle_maximized()
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton and not self._window.isMaximized():
            window_point = self.mapTo(self._window, event.position().toPoint())
            edges = self._window._hit_test_edges(window_point)
            if edges != Qt.Edge(0) and self._window.windowHandle() is not None:
                self._window.windowHandle().startSystemResize(edges)
                event.accept()
                return
            self._drag_origin = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        window_point = self.mapTo(self._window, event.position().toPoint())
        if self._drag_origin is None:
            self._window._update_cursor_for_position(window_point)
        if self._drag_origin is not None and event.buttons() & Qt.MouseButton.LeftButton and not self._window.isMaximized():
            self._window.move(event.globalPosition().toPoint() - self._drag_origin)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self._drag_origin = None
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        if not self._window.isMaximized():
            self._window.unsetCursor()
        super().leaveEvent(event)
class GlassPanel(QFrame):
    def __init__(
        self,
        theme: ResolvedTheme,
        panel_pixmap: QPixmap,
        noise_pixmap: QPixmap,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        shadow = QGraphicsDropShadowEffect(self)
        self.setGraphicsEffect(shadow)
        self._theme = theme
        self._panel_pixmap = panel_pixmap
        self._noise_pixmap = noise_pixmap
        self._noise_tile = QPixmap()
        self.set_theme(theme, panel_pixmap, noise_pixmap)

    def set_theme(self, theme: ResolvedTheme, panel_pixmap: QPixmap, noise_pixmap: QPixmap) -> None:
        self._theme = theme
        self._panel_pixmap = panel_pixmap
        self._noise_pixmap = noise_pixmap
        effect = self.graphicsEffect()
        if isinstance(effect, QGraphicsDropShadowEffect):
            effect.setBlurRadius(int(theme.effects.get("panel_shadow_blur", 22)))
            effect.setColor(QColor(0, 0, 0, int(theme.effects.get("panel_shadow_alpha", 68))))
            effect.setOffset(0, int(theme.effects.get("panel_shadow_offset_y", 6)))
        self._noise_tile = self._build_noise_tile()
        self.update()

    def _build_noise_tile(self) -> QPixmap:
        if self._noise_pixmap.isNull():
            return QPixmap()
        noise_scale = max(0.25, float(self._theme.glass.get("noise_scale", 1.0)))
        target_width = max(8, int(round(self._noise_pixmap.width() * noise_scale)))
        target_height = max(8, int(round(self._noise_pixmap.height() * noise_scale)))
        return self._noise_pixmap.scaled(
            target_width,
            target_height,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        rect = QRectF(self.rect())
        border_rect = rect.adjusted(0.5, 0.5, -0.5, -0.5)
        radius = self._theme.radii["panel"]

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        painter.setClipPath(path)
        owner_window = self.window()
        if isinstance(owner_window, MainWindow):
            panel_rect = QRect(self.mapTo(owner_window, QPoint(0, 0)), self.size())
            panel_background = owner_window._panel_background_slice(panel_rect)
        else:
            panel_background = None
        if panel_background is not None and not panel_background.isNull():
            painter.drawPixmap(self.rect(), panel_background)
        else:
            _draw_cover_pixmap(painter, self.rect(), self._panel_pixmap)

        tint = QColor(str(self._theme.glass["tint_color"]))
        tint.setAlphaF(tint.alphaF() * float(self._theme.glass.get("tint_opacity", 0.22)))
        painter.fillPath(path, tint)

        gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        top_height = max(0.01, min(1.0, float(self._theme.glass.get("light_gradient_height", 0.18))))
        dark_height = max(0.01, min(1.0, float(self._theme.glass.get("dark_gradient_height", 0.13))))
        dark_start = max(top_height, 1.0 - dark_height)
        gradient.setColorAt(0.0, QColor(255, 255, 255, int(round(255 * float(self._theme.glass.get("light_gradient_opacity", 0.11))))))
        gradient.setColorAt(top_height, QColor(255, 255, 255, int(round(255 * float(self._theme.glass.get("light_gradient_mid_opacity", 0.04))))))
        gradient.setColorAt(dark_start, QColor(255, 255, 255, 0))
        gradient.setColorAt(1.0, QColor(0, 0, 0, int(round(255 * float(self._theme.glass.get("dark_gradient_opacity", 0.07))))))
        painter.fillPath(path, gradient)

        if not self._noise_tile.isNull() and float(self._theme.glass.get("noise_opacity", 0.0)) > 0.0:
            painter.save()
            painter.setClipPath(path)
            painter.setOpacity(float(self._theme.glass.get("noise_opacity", 0.0)))
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Overlay)
            painter.drawTiledPixmap(self.rect(), self._noise_tile)
            painter.restore()

        painter.setClipping(False)
        border_path = QPainterPath()
        border_path.addRoundedRect(border_rect, radius, radius)
        border_color = QColor(str(self._theme.glass["border_color"]))
        border_color.setAlphaF(border_color.alphaF() * float(self._theme.glass.get("border_opacity", 0.45)))
        pen = QPen(border_color)
        pen.setWidthF(float(self._theme.border_widths.get("panel", 1)))
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(border_path)


class GlobalSettingsDialog(QDialog):
    def __init__(self, window: "MainWindow") -> None:
        super().__init__(window, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._window = window
        self.setObjectName("GlobalSettingsDialog")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        title = QLabel("Cache", self)
        title.setProperty("typographyRole", "section")
        layout.addWidget(title)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)
        self.path_label = QLabel("", self)
        self.path_label.setWordWrap(True)
        self.total_size_label = QLabel("", self)
        self.total_entry_label = QLabel("", self)
        self.size_label = QLabel("", self)
        self.entry_label = QLabel("", self)
        form.addRow("Root", self.path_label)
        form.addRow("Total size", self.total_size_label)
        form.addRow("Total entries", self.total_entry_label)
        form.addRow("FBX size", self.size_label)
        form.addRow("FBX entries", self.entry_label)
        layout.addLayout(form)

        controls = QFormLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(8)
        self.max_size_spin = QSpinBox(self)
        self.max_size_spin.setObjectName("FbxCacheMaxSizeSpin")
        self.max_size_spin.setRange(1, 1024)
        self.max_size_spin.setSuffix(" GB")
        self.max_age_spin = QSpinBox(self)
        self.max_age_spin.setObjectName("FbxCacheMaxAgeSpin")
        self.max_age_spin.setRange(1, 3650)
        self.max_age_spin.setSuffix(" days")
        self.debug_trace_checkbox = QCheckBox("Debug Trace", self)
        self.debug_trace_checkbox.setObjectName("DebugTraceCheckbox")
        controls.addRow("Max size", self.max_size_spin)
        controls.addRow("Max age", self.max_age_spin)
        controls.addRow("Diagnostics", self.debug_trace_checkbox)
        layout.addLayout(controls)

        self.warning_label = QLabel("", self)
        self.warning_label.setObjectName("MutedLabel")
        self.warning_label.setWordWrap(True)
        layout.addWidget(self.warning_label)

        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 0, 0, 0)
        button_row.setSpacing(8)
        self.apply_button = QPushButton("Apply", self)
        self.refresh_button = QPushButton("Refresh", self)
        self.clear_button = QPushButton("Clear FBX cache", self)
        self.clear_all_button = QPushButton("Clear all cache", self)
        self.apply_button.clicked.connect(self._apply_clicked)
        self.refresh_button.clicked.connect(self._refresh_clicked)
        self.clear_button.clicked.connect(self._clear_clicked)
        self.clear_all_button.clicked.connect(self._clear_all_clicked)
        button_row.addWidget(self.apply_button)
        button_row.addWidget(self.refresh_button)
        button_row.addWidget(self.clear_button)
        button_row.addWidget(self.clear_all_button)
        layout.addLayout(button_row)

        self.sync_from_settings()

    def sync_from_settings(self) -> None:
        snapshot = self._window._operator_snapshot
        self.max_size_spin.setValue(snapshot.fbx_cache_max_size_gb)
        self.max_age_spin.setValue(snapshot.fbx_cache_max_age_days)
        self.debug_trace_checkbox.setChecked(bool(snapshot.debug_trace_enabled))
        self.path_label.setText(str(self._window._runtime_paths.cache_root))

    def set_controls_enabled(self, enabled: bool) -> None:
        for widget in (
            self.max_size_spin,
            self.max_age_spin,
            self.debug_trace_checkbox,
            self.apply_button,
            self.refresh_button,
            self.clear_button,
            self.clear_all_button,
        ):
            widget.setEnabled(enabled)

    def refresh_cache_summary(self) -> None:
        summary = self._window._summarize_application_cache()
        self._set_cache_summary(summary)

    def _apply_clicked(self) -> None:
        self._window._apply_fbx_cache_settings(
            max_size_gb=self.max_size_spin.value(),
            max_age_days=self.max_age_spin.value(),
            debug_trace_enabled=self.debug_trace_checkbox.isChecked(),
        )
        self.refresh_cache_summary()

    def _refresh_clicked(self) -> None:
        self._set_cache_summary(self._window._sweep_application_cache())

    def _clear_clicked(self) -> None:
        before = self._window._summarize_fbx_cache()
        answer = QMessageBox.question(
            self,
            "Clear FBX cache",
            (
                "Delete FBX payload cache?\n\n"
                f"Entries: {before.entry_count}\n"
                f"Size: {_format_bytes(before.total_bytes)}"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._window._clear_fbx_cache()
        self.refresh_cache_summary()

    def _clear_all_clicked(self) -> None:
        before = self._window._summarize_application_cache()
        answer = QMessageBox.question(
            self,
            "Clear all cache",
            (
                "Delete all managed cache entries?\n\n"
                f"Entries: {before.entry_count}\n"
                f"Size: {_format_bytes(before.total_bytes)}"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._set_cache_summary(self._window._clear_application_cache())

    def _set_cache_summary(self, summary: CacheMaintenanceSummary) -> None:
        self.total_size_label.setText(_format_bytes(summary.total_bytes))
        self.total_entry_label.setText(str(summary.entry_count))
        self.size_label.setText(_format_bytes(summary.fbx.total_bytes))
        self.entry_label.setText(str(summary.fbx.entry_count))
        if summary.failed_paths:
            self.warning_label.setText(
                "Warning: some cache files could not be updated. Details were written to the log."
            )
        else:
            self.warning_label.setText("")


class _ParameterWheelFilter(QObject):
    def eventFilter(self, watched, event) -> bool:  # type: ignore[override]
        if (
            event.type() != QEvent.Type.Wheel
            or not isinstance(watched, (QAbstractSlider, QAbstractSpinBox, QComboBox))
            or isinstance(watched, QScrollBar)
        ):
            return super().eventFilter(watched, event)

        parent = watched.parentWidget()
        while parent is not None and not isinstance(parent, QAbstractScrollArea):
            parent = parent.parentWidget()
        if parent is not None:
            delta = event.angleDelta().y() or event.pixelDelta().y()
            bar = parent.verticalScrollBar()
            bar.setValue(bar.value() - int(delta))
        event.accept()
        return True


class MainWindow(QWidget):
    ASYNC_SOURCE_DISCOVERY_THRESHOLD_BYTES = 5 * 1024 * 1024
    ASYNC_WIND_REFRESH_THRESHOLD_BYTES = 5 * 1024 * 1024
    ASYNC_CONVERSION_THRESHOLD_BYTES = 5 * 1024 * 1024
    EDGE_RESIZE_MARGIN = 14
    _DWMWA_WINDOW_CORNER_PREFERENCE = 33
    _DWMWCP_DONOTROUND = 1

    def __init__(
        self,
        theme: ResolvedTheme,
        state: UiShellState,
        *,
        dependencies: QtUiDependencies,
        state_path=None,
        operator_settings_path=None,
        base_theme: ThemeSpec | None = None,
        theme_overrides: ThemeOverrides | None = None,
        theme_overrides_path=None,
        build_signature: str | None = None,
    ) -> None:
        install_widget_style()
        super().__init__()
        self._design_theme = theme
        self._ui_scale = self._compute_current_screen_scale()
        self._theme = scale_theme_for_runtime(theme, self._ui_scale)
        self._base_theme = base_theme if base_theme is not None else load_bundled_theme(theme.name)
        self._theme_overrides = theme_overrides if theme_overrides is not None else ThemeOverrides(theme.name, {})
        self._theme_overrides_path = (
            Path(theme_overrides_path) if theme_overrides_path is not None else default_ui_theme_overrides_path()
        )
        self._theme_export_path = default_ui_theme_export_path()
        self._state = state
        self._build_signature = build_signature or state.help_prompt_build_signature
        self._deps = dependencies
        self._state_path = state_path
        self._operator_settings_path = Path(operator_settings_path) if operator_settings_path is not None else SETTINGS_PATH
        self._assets = self._load_window_assets(self._design_theme)
        self._native_corner_preference_applied = False
        self._screen_change_connected = False
        self._restore_geometry = QRect(state.x, state.y, state.width, state.height)
        self._active_resize_edges = Qt.Edge(0)
        self._auto_output_path: str | None = None
        self._persistence_suspended = False
        self._preset_selector_suspended = False
        self._pending_generate_after_refresh = False
        self._pending_wind_preview_after_refresh = False
        self._current_dynamic_wind = None
        self._source_wind_ready_key = None
        self._conversion_running = False
        self._wind_refresh_running = False
        self._wind_json_running = False
        self._log_text = ""
        self._log_dialog: TextDialog | None = None
        self._support_dialog: SupportDialog | None = None
        self._adjust_ui_dialog: AdjustUiDialog | None = None
        self._global_settings_dialog: GlobalSettingsDialog | None = None
        self._fracture_preview_dialog: FracturePreviewDialog | None = None
        self._part_preview_dialog: PartPrototypePreviewDialog | None = None
        self._proxy_preview_dialog: ProxyPreviewDialog | None = None
        self._wind_preview_dialog: WindPreviewDialog | None = None
        self._proxy_mesh_settings = ProxyMeshSettings()
        self._fracture_preview_settings = FracturePreviewSettings()
        self._proxy_mesh_preview_result: ProxyMeshResult | None = None
        self._proxy_mesh_preview_input_path = ""
        self._proxy_mesh_preview_signature = None
        self._proxy_source_preview_scene: ViewportScene | None = None
        self._proxy_source_preview_input_path = ""
        self._proxy_source_preview_signature = None
        self._shown_bone_gap_warning: tuple[str, tuple[str, ...]] | None = None
        self._scattered_parts_analysis = None
        self._fracture_preview_cache: OrderedDict[tuple[object, object], object] = OrderedDict()

        self._operator_state, self._operator_snapshot = load_operator_state(
            self._deps,
            settings_path=self._operator_settings_path,
        )
        if not self._operator_snapshot.debug_trace_enabled:
            self._operator_snapshot = replace(self._operator_snapshot, debug_trace_enabled=True)
            with contextlib.suppress(Exception):
                self._deps.save_gui_settings(self._operator_settings_path, self._operator_snapshot)
        self._proxy_mesh_settings = self._operator_snapshot.proxy_mesh_settings
        self._fracture_preview_settings = self._operator_snapshot.fracture_preview_settings
        self._conversion_mode = self._operator_state.conversion_mode.value
        self._runtime_paths = resolve_runtime_paths(
            settings_dir=self._operator_settings_path.parent,
            settings_path=self._operator_settings_path,
        )
        self._trace_logger = QtTraceLogger(
            trace_path_for_settings_dir(self._runtime_paths.settings_dir),
            debug_enabled=self._operator_snapshot.debug_trace_enabled,
        )
        self._trace(
            "app.start",
            message="Qt shell startup",
            data={
                "debug_trace_enabled": self._operator_snapshot.debug_trace_enabled,
                "debug_trace_forced": True,
                "settings_path": str(self._operator_settings_path),
            },
            debug_data={
                "runtime_settings_dir": str(self._runtime_paths.settings_dir),
                "runtime_cache_root": str(self._runtime_paths.cache_root),
            },
        )
        self._cache_startup_summary = self._sweep_application_cache()
        self._runtime_cleanup_summary = self._cache_startup_summary.runtime
        self._fbx_cache_startup_summary = self._cache_startup_summary.fbx

        self._settings_save_timer = QTimer(self)
        self._settings_save_timer.setSingleShot(True)
        self._settings_save_timer.setInterval(150)
        self._settings_save_timer.timeout.connect(self._save_operator_state)
        self._source_refresh_timer = QTimer(self)
        self._source_refresh_timer.setSingleShot(True)
        self._source_refresh_timer.setInterval(200)
        self._source_refresh_timer.timeout.connect(self.refresh_wind_groups)

        self._background_jobs = QtBackgroundJobsController(
            self,
            deps=self._deps,
            runtime_paths=self._runtime_paths,
        )

        self.setWindowTitle(application_title())
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StaticContents, True)
        self.setMouseTracking(True)
        self.setMinimumSize(QSize(1160, 780))
        self.setStyleSheet(build_stylesheet(self._theme))

        self._build_layout()
        app = QApplication.instance()
        self._parameter_wheel_filter = _ParameterWheelFilter(self)
        if app is not None:
            app.installEventFilter(self._parameter_wheel_filter)
            app.installEventFilter(self)
        self._install_resize_event_filters()
        self._apply_saved_state()
        self._apply_help_prompt_state()
        self._apply_operator_state_to_widgets()
        self._apply_saved_active_tab()
        self._set_log(f"{application_title()}\n{build_details()}")
        self._apply_runtime_cleanup_summary()
        self._apply_fbx_cache_startup_summary()
        self._apply_cache_maintenance_startup_summary()
        self._reload_input_dependent_tabs()
        self._refresh_state_cards()
        self._update_action_state()
        self._maybe_auto_refresh_wind_groups()
        self._update_window_shape()
        self._position_help_callout()

    def _build_layout(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self._outer_layout = outer

        self.title_bar = TitleBar(self, self._theme)
        outer.addWidget(self.title_bar, 0)

        body = QWidget(self)
        self._body_widget = body
        body_layout = QVBoxLayout(body)
        self._body_layout = body_layout
        body_layout.addStretch(1)

        self.panel = GlassPanel(self._theme, self._assets.panel_blur, self._assets.noise, self)
        panel_layout = QVBoxLayout(self.panel)
        self._panel_layout = panel_layout
        panel_layout.addLayout(self._build_top_rows())
        panel_layout.addLayout(self._build_content_rows())
        body_layout.addWidget(self.panel, 0, Qt.AlignmentFlag.AlignCenter)
        body_layout.addStretch(1)
        self._apply_theme_to_layout()
        self._update_panel_metrics()

        outer.addWidget(body, 1)
        self._build_help_callout()

    def _build_help_callout(self) -> None:
        # Keep this inside the shell: Tool windows use screen coordinates and can
        # escape a restored non-maximized window.
        self.help_callout = QFrame(self)
        self.help_callout.setObjectName("TutorialCallout")
        self.help_callout.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.help_callout.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.help_callout.setFixedWidth(360)
        layout = QVBoxLayout(self.help_callout)
        layout.setContentsMargins(16, 14, 14, 14)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        self.help_callout_title = QLabel("Start here for the tutorial", self.help_callout)
        self.help_callout_title.setObjectName("TutorialCalloutTitle")
        self.help_callout_title.setWordWrap(True)
        self.help_callout_dismiss_button = QPushButton("x", self.help_callout)
        self.help_callout_dismiss_button.setObjectName("TutorialCalloutCloseButton")
        self.help_callout_dismiss_button.setText("\u00d7")
        self.help_callout_dismiss_button.clicked.connect(self.dismiss_help_prompt)
        header.addWidget(self.help_callout_title, 1)
        header.addWidget(self.help_callout_dismiss_button, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        self.help_callout_body = QLabel("Open Documentation for the core conversion workflow.", self.help_callout)
        self.help_callout_body.setObjectName("TutorialCalloutBody")
        self.help_callout_body.setWordWrap(True)
        layout.addWidget(self.help_callout_body)
        self.help_callout.adjustSize()

    def _install_resize_event_filters(self) -> None:
        self.installEventFilter(self)
        self.title_bar.installEventFilter(self)
        self._body_widget.installEventFilter(self)
        self.setMouseTracking(True)
        self.title_bar.setMouseTracking(True)
        self._body_widget.setMouseTracking(True)
        for child in self.title_bar.findChildren(QWidget):
            child.installEventFilter(self)
            child.setMouseTracking(True)

    def eventFilter(self, watched, event) -> bool:  # type: ignore[override]
        if (
            event.type() == QEvent.Type.MouseButtonRelease
            and isinstance(watched, (QPushButton, QToolButton))
            and watched.window() is self
        ):
            self._trace(
                "ui.action",
                action="button.click",
                widget=_widget_trace_name(watched),
                data={"enabled": watched.isEnabled()},
            )
        if isinstance(watched, QWidget) and watched.window() is not self:
            return super().eventFilter(watched, event)
        if self.isMaximized():
            return super().eventFilter(watched, event)

        if isinstance(watched, QWidget) and event.type() in {
            QEvent.Type.MouseMove,
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonDblClick,
        }:
            event_position = event.position().toPoint()
            window_position = event_position if watched is self else watched.mapTo(self, event_position)
            edges = self._hit_test_edges(window_position)
            if event.type() == QEvent.Type.MouseMove:
                self._update_cursor_for_position(window_position)
            elif (
                event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton
                and edges != Qt.Edge(0)
                and self.windowHandle() is not None
            ):
                self.windowHandle().startSystemResize(edges)
                return True

        if event.type() == QEvent.Type.Leave and watched in {self, self.title_bar, self._body_widget}:
            self.unsetCursor()

        return super().eventFilter(watched, event)

    def _build_top_rows(self):
        spacing = self._theme.spacing["control_gap"]
        layout = QGridLayout()
        self._top_rows_layout = layout
        layout.setHorizontalSpacing(spacing)

        self.source_button = QPushButton("Input XML", self)
        self.source_button.setObjectName("FileButton")
        self.source_button.clicked.connect(self.browse_input)
        self.source_button.setToolTip("Open a SpeedTree Raw XML file to load its wind groups, geometry and materials.")
        self.output_button = QPushButton("Output USDA", self)
        self.output_button.setObjectName("FileButton")
        self.output_button.clicked.connect(self.browse_output)
        self.output_button.setToolTip("Choose the main USDA output path. Empty auto-fills from input; filled controls asset naming.")

        self.source_input = PathLineEdit(self)
        self.source_input.setPlaceholderText("Source XML path")
        self.source_input.pathChanged.connect(self._handle_source_text_changed)
        self.source_input.setToolTip("SpeedTree Raw XML source path. Changing it reloads wind, geometry, and material rows.")

        self.output_input = PathLineEdit(self)
        self.output_input.setPlaceholderText("Output USDA path")
        self.output_input.pathChanged.connect(self._handle_output_text_changed)
        self.output_input.setToolTip("USDA output path. The filename stem becomes the authored base asset name.")
        self.parts_folder_button = QCheckBox("Create Parts Folder", self)
        self.parts_folder_button.setObjectName("PartsFolderButton")
        self.parts_folder_button.setChecked(True)
        self.parts_folder_button.toggled.connect(self._update_action_state)
        self.parts_folder_button.setToolTip(
            "On: write parts into an OutputStem_SkeletalParts or OutputStem_StaticParts subfolder. "
            "Off: write parts directly beside Output USDA."
        )
        output_row = QHBoxLayout()
        output_row.setContentsMargins(0, 0, 0, 0)
        output_row.setSpacing(max(4, spacing // 2))
        output_row.addWidget(self.output_input, 1)
        output_row.addWidget(self.parts_folder_button, 0)

        self.preset_combo = QComboBox(self.title_bar.preset_host)
        self.preset_combo.setObjectName("TitlePresetCombo")
        self.preset_combo.currentIndexChanged.connect(self._handle_preset_selected)
        self.preset_combo.setToolTip("Saved operator preset. Choosing one restores export settings; defaults keep current factory values.")
        self.preset_menu_button = QToolButton(self.title_bar.preset_host)
        self.preset_menu_button.setObjectName("TitlePresetMenuButton")
        self.preset_menu_button.setText("...")
        self.preset_menu_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.preset_menu_button.setMenu(self._build_preset_menu())
        self.title_bar.preset_layout.addWidget(self.preset_combo, 1)
        self.title_bar.preset_layout.addWidget(self.preset_menu_button, 0)
        self._refresh_preset_selector()

        # Convert/Cancel intentionally lives on one shared button so the action
        # column stays compact. The gear segment selects the conversion mode; it
        # is not a second execute button.
        self.convert_button = ConversionActionButton("Convert to USDA", self)
        self.convert_button.setObjectName("SplitActionMainButton")
        self.convert_button.clicked.connect(self._handle_convert_button_clicked)
        self.convert_mode_button = QToolButton(self)
        self.convert_mode_button.setObjectName("SplitActionMenuButton")
        self.convert_mode_button.setText("⚙")
        self.convert_mode_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.convert_mode_button.setMenu(self._build_conversion_mode_menu())
        self.convert_mode_button.setToolTip("Conversion mode. Skeletal is primary; static removes skeleton output; parts writes prototypes only.")
        self.convert_action_divider = QFrame(self)
        self.convert_action_divider.setObjectName("SplitActionDivider")
        self.convert_action_frame = QFrame(self)
        self.convert_action_frame.setObjectName("SplitActionFrame")
        convert_action_layout = QHBoxLayout(self.convert_action_frame)
        convert_action_layout.setContentsMargins(0, 0, 0, 0)
        convert_action_layout.setSpacing(0)
        convert_action_layout.addWidget(self.convert_button, 1)
        convert_action_layout.addWidget(self.convert_action_divider, 0)
        convert_action_layout.addWidget(self.convert_mode_button, 0)
        self.generate_button = QPushButton("Generate\nWind JSON", self)
        self.generate_button.setObjectName("GenerateWindButton")
        self.generate_button.clicked.connect(self.run_generate_wind_json)
        self.generate_button.setToolTip(
            "Creates a JSON file with bone group assignments and per-group wind settings for import into Unreal's Dynamic Wind. "
            "Saves it next to the Output USDA file."
        )

        self.generate_action_frame = QFrame(self)
        self.generate_action_frame.setObjectName("SplitActionFrame")
        generate_action_layout = QHBoxLayout(self.generate_action_frame)
        generate_action_layout.setContentsMargins(0, 0, 0, 0)
        generate_action_layout.setSpacing(0)
        generate_action_layout.addWidget(self.generate_button, 1)
        generate_action_layout.setStretch(0, 1)

        right_column = QVBoxLayout()
        self._action_column_layout = right_column
        right_column.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        right_column.setSpacing(max(6, spacing - 4))
        right_column.addWidget(self.convert_action_frame)
        right_column.addWidget(self.generate_action_frame)
        right_column.addStretch(1)

        layout.addWidget(self.source_button, 0, 0)
        layout.addWidget(self.source_input, 0, 1)
        layout.addLayout(right_column, 0, 2, 2, 1)
        layout.addWidget(self.output_button, 1, 0)
        layout.addLayout(output_row, 1, 1)
        layout.setColumnStretch(1, 1)
        layout.setRowMinimumHeight(0, 34)
        layout.setRowMinimumHeight(1, 34)
        return layout

    def _build_preset_menu(self) -> QMenu:
        menu = QMenu(self)
        self.save_preset_action = QAction("Save As...", menu)
        self.save_preset_action.triggered.connect(self._save_current_as_preset)
        self.overwrite_preset_action = QAction("Overwrite", menu)
        self.overwrite_preset_action.triggered.connect(self._overwrite_current_preset)
        self.delete_preset_action = QAction("Delete", menu)
        self.delete_preset_action.triggered.connect(self._delete_current_preset)
        self.import_preset_action = QAction("Import...", menu)
        self.import_preset_action.triggered.connect(self._import_preset)
        self.export_preset_action = QAction("Export...", menu)
        self.export_preset_action.triggered.connect(self._export_current_preset)
        self.reset_preset_action = QAction("Reset To Defaults", menu)
        self.reset_preset_action.triggered.connect(self._reset_to_factory_defaults)
        for action in (
            self.save_preset_action,
            self.overwrite_preset_action,
            self.delete_preset_action,
            self.import_preset_action,
            self.export_preset_action,
            self.reset_preset_action,
        ):
            menu.addAction(action)
        return menu

    def _build_content_rows(self):
        spacing = self._theme.spacing["section_gap"]
        content = QHBoxLayout()
        self._content_layout = content
        content.setSpacing(spacing)

        left_column = QVBoxLayout()
        self._left_column_layout = left_column
        left_column.setSpacing(0)
        self.program_status_card = ProgramStatusCard(self)
        self.program_status_card.wind_profile_switch.profileChanged.connect(self._set_wind_profile)
        self.status_label = self.program_status_card.status_label
        left_column.addWidget(self.program_status_card, 1)

        right_column = QVBoxLayout()
        self._right_column_layout = right_column
        right_column.setSpacing(spacing)

        self.wind_panel = WindTabPanel(
            on_change=self._handle_tab_state_changed,
            on_refresh_requested=self.refresh_wind_groups,
            on_preview_requested=self.open_wind_preview_dialog,
        )
        self.geometry_panel = GeometryTabPanel(
            browse_fbx=self._browse_part_fbx,
            on_change=self._handle_geometry_state_changed,
            on_preview_proxy_requested=self.open_proxy_preview_dialog,
            on_preview_fracture_requested=self.open_fracture_preview_dialog,
            on_preview_part_requested=self.open_part_preview_dialog,
            on_export_fracture_requested=self.run_export_fracture_usda,
            on_proxy_settings_changed=self._handle_proxy_settings_changed,
        )
        self.materials_panel = MaterialsTabPanel(
            deps=self._deps,
            on_change=self._handle_tab_state_changed,
        )

        self.tabs = QTabWidget(self)
        tab_bar = RoundedTabBar(self.tabs)
        tab_bar.apply_theme(self._theme)
        self.tabs.setTabBar(tab_bar)
        self.tabs.addTab(self.wind_panel, "Wind")
        self.tabs.addTab(self.geometry_panel, "Geometry")
        self.tabs.addTab(self.materials_panel, "Materials")
        right_column.addWidget(self.tabs, 1)

        content.addLayout(left_column, 0)
        content.addLayout(right_column, 1)
        return content

    def _build_conversion_mode_menu(self) -> QMenu:
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        action_group = QActionGroup(menu)
        action_group.setExclusive(True)
        self._conversion_mode_actions: dict[str, QAction] = {}
        for mode, label in _CONVERSION_MODE_LABELS.items():
            mode_key = mode.value
            action = QAction(label, menu)
            action.setCheckable(True)
            action.setData(mode_key)
            action.setToolTip(_conversion_mode_tooltip(mode_key))
            action.setChecked(mode_key == self._conversion_mode)
            action.triggered.connect(lambda _checked=False, selected=mode_key: self._set_conversion_mode(selected))
            self._conversion_mode_actions[mode_key] = action
            action_group.addAction(action)
            menu.addAction(action)
        return menu

    def _set_conversion_mode(self, mode_key: str) -> None:
        was_pve = self._conversion_mode == ConversionMode.PVE_GROWTH
        self._conversion_mode = mode_key
        self._operator_state = replace(self._operator_state, conversion_mode=ConversionMode(mode_key))
        is_pve = mode_key == ConversionMode.PVE_GROWTH
        if is_pve != was_pve:
            suffix = ".json" if is_pve else ".usda"
            output = self.output_input.text().strip()
            if output:
                self.output_input.setText(str(Path(output).with_suffix(suffix)))
            if self._auto_output_path:
                self._auto_output_path = str(Path(self._auto_output_path).with_suffix(suffix))
        self._sync_output_format()
        for key, action in self._conversion_mode_actions.items():
            action.setChecked(key == mode_key)
        selected_label = _CONVERSION_MODE_LABELS.get(mode_key, mode_key)
        self._append_log(f"Conversion mode selected: {selected_label}")
        self._sync_parts_folder_button()
        self._schedule_operator_state_save()
        self._refresh_state_cards()

    def _refresh_preset_selector(self) -> None:
        self._preset_selector_suspended = True
        self.preset_combo.clear()
        active_name = self._operator_snapshot.active_preset_name or FACTORY_DEFAULT_PRESET_NAME
        active_index = 0
        for index, preset in enumerate(sorted_gui_presets(self._operator_snapshot)):
            self.preset_combo.addItem(preset.name, preset.name)
            if preset.name == active_name:
                active_index = index
        self.preset_combo.setCurrentIndex(active_index)
        self._preset_selector_suspended = False

    def _current_preset_name(self) -> str:
        value = self.preset_combo.currentData()
        return str(value or FACTORY_DEFAULT_PRESET_NAME)

    def _preset_by_name(self, name: str):
        if name == FACTORY_DEFAULT_PRESET_NAME:
            return factory_default_preset()
        return self._operator_snapshot.presets.get(name)

    def _active_preset(self):
        return self._preset_by_name(self._operator_snapshot.active_preset_name or FACTORY_DEFAULT_PRESET_NAME)

    def _handle_preset_selected(self, _index: int) -> None:
        if self._preset_selector_suspended:
            return
        preset = self._preset_by_name(self._current_preset_name())
        if preset is None:
            return
        self._apply_preset(preset)

    def _apply_preset(self, preset) -> None:
        self._settings_save_timer.stop()
        self._operator_state = apply_preset_to_operator_state(self._operator_state, preset)
        self._conversion_mode = self._operator_state.conversion_mode.value
        if hasattr(self, "_conversion_mode_actions"):
            for key, action in self._conversion_mode_actions.items():
                action.setChecked(key == self._conversion_mode)

        self._operator_snapshot = replace(
            self._operator_snapshot,
            active_preset_name=preset.name,
            wind_group_settings=dict(preset.wind_group_settings),
            base_material_settings=preset.base_material_settings,
            part_mesh_settings=preset.part_mesh_settings,
        )
        self._apply_operator_state_to_widgets()
        self._reload_input_dependent_tabs()
        self._set_status(f"Preset selected: {preset.name}")
        self._append_log(f"Preset selected: {preset.name}")
        self._schedule_operator_state_save()
        self._refresh_state_cards()
        self._update_action_state()

    def _save_current_as_preset(self) -> None:
        name, accepted = QInputDialog.getText(self, "Save Preset", "Preset name")
        if not accepted:
            return
        self._save_preset_with_name(name)

    def _overwrite_current_preset(self) -> None:
        name = self._current_preset_name()
        if name == FACTORY_DEFAULT_PRESET_NAME:
            self._report_error("Factory preset", "Factory defaults cannot be overwritten.")
            return
        self._save_preset_with_name(name)

    def _save_preset_with_name(self, name: str) -> None:
        preset_name = name.strip()
        if not preset_name:
            self._report_error("Invalid preset", "Preset name cannot be empty.")
            return
        if preset_name == FACTORY_DEFAULT_PRESET_NAME:
            self._report_error("Invalid preset", "Factory defaults is reserved.")
            return
        self._operator_state = replace(
            self._operator_state,
            gust_attenuation=self.wind_panel.gust_attenuation(),
            is_ground_cover=self.wind_panel.is_ground_cover_enabled(),
        )
        self._save_operator_state()
        preset = preset_from_operator_state(
            preset_name,
            self._operator_state,
            base_material_records=self.materials_panel.serialize_base_material_records(),
            part_source_records=self.materials_panel.serialize_part_source_records(),
            wind_group_records=self.wind_panel.serialize_settings(),
        )
        presets = dict(self._operator_snapshot.presets)
        presets[preset_name] = preset
        self._operator_snapshot = replace(
            self._operator_snapshot,
            active_preset_name=preset_name,
            presets=presets,
        )
        self._deps.save_gui_settings(self._operator_settings_path, self._operator_snapshot)
        self._refresh_preset_selector()
        self._set_status(f"Preset saved: {preset_name}")
        self._append_log(f"Preset saved: {preset_name}")
        self._update_action_state()

    def _delete_current_preset(self) -> None:
        name = self._current_preset_name()
        if name == FACTORY_DEFAULT_PRESET_NAME:
            self._report_error("Factory preset", "Factory defaults cannot be deleted.")
            return
        presets = dict(self._operator_snapshot.presets)
        presets.pop(name, None)
        self._operator_snapshot = replace(
            self._operator_snapshot,
            active_preset_name=FACTORY_DEFAULT_PRESET_NAME,
            presets=presets,
        )
        self._deps.save_gui_settings(self._operator_settings_path, self._operator_snapshot)
        self._refresh_preset_selector()
        self._apply_preset(factory_default_preset())
        self._set_status(f"Preset deleted: {name}")

    def _reset_to_factory_defaults(self) -> None:
        self._apply_preset(factory_default_preset())
        self._refresh_preset_selector()

    def _import_preset(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Import Preset",
            str(self._operator_settings_path.parent),
            "Preset JSON (*.json);;All files (*.*)",
        )
        if not selected:
            return
        try:
            preset = load_gui_preset(selected)
        except ValueError as exc:
            self._report_error("Invalid preset", str(exc))
            return
        presets = dict(self._operator_snapshot.presets)
        presets[preset.name] = preset
        self._operator_snapshot = replace(
            self._operator_snapshot,
            active_preset_name=preset.name,
            presets=presets,
        )
        self._deps.save_gui_settings(self._operator_settings_path, self._operator_snapshot)
        self._refresh_preset_selector()
        self._apply_preset(preset)
        self._set_status(f"Preset imported: {preset.name}")

    def _export_current_preset(self) -> None:
        name = self._current_preset_name()
        if name == FACTORY_DEFAULT_PRESET_NAME:
            self._report_error("Factory preset", "Factory defaults is built in and is not exported.")
            return
        preset = self._preset_by_name(name)
        if preset is None:
            return
        selected, _ = QFileDialog.getSaveFileName(
            self,
            "Export Preset",
            str(self._operator_settings_path.parent / f"{preset.name}.json"),
            "Preset JSON (*.json);;All files (*.*)",
        )
        if not selected:
            return
        path = Path(selected)
        if not path.suffix:
            path = path.with_suffix(".json")
        try:
            save_gui_preset(path, preset)
        except OSError as exc:
            self._report_error("Export failed", str(exc))
            return
        self._set_status(f"Preset exported: {path}")

    def _load_window_assets(self, theme: ResolvedTheme) -> WindowAssets:
        noise_asset = str(theme.glass.get("noise_asset", ""))
        noise_pixmap = QPixmap()
        if noise_asset:
            noise_pixmap = QPixmap(str(resolve_theme_asset(theme, noise_asset)))
        return WindowAssets(
            background=QPixmap(str(resolve_theme_asset(theme, theme.background_image))),
            panel_blur=QPixmap(str(resolve_theme_asset(theme, theme.background_blur_image))),
            noise=noise_pixmap,
        )

    def _compute_current_screen_scale(self) -> float:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return 1.0
        available = screen.availableGeometry()
        return compute_screen_scale(available.width(), available.height())

    def _apply_runtime_theme(self, theme: ResolvedTheme) -> None:
        self._design_theme = theme
        self._ui_scale = self._compute_current_screen_scale()
        runtime_theme = scale_theme_for_runtime(theme, self._ui_scale)
        self._assets = self._load_window_assets(theme)
        self._apply_runtime_theme_to_widgets(runtime_theme)
        self.help_callout.adjustSize()
        self._position_help_callout()
        for dialog in (self._log_dialog, self._adjust_ui_dialog, self._global_settings_dialog):
            if dialog is not None:
                dialog.setStyleSheet(build_stylesheet(runtime_theme))

    def _refresh_runtime_scale_for_current_screen(self) -> None:
        screen_scale = self._compute_current_screen_scale()
        if abs(screen_scale - self._ui_scale) < 0.001:
            return
        self._ui_scale = screen_scale
        runtime_theme = scale_theme_for_runtime(self._design_theme, self._ui_scale)
        self._apply_runtime_theme_to_widgets(runtime_theme)

    def _apply_runtime_theme_to_widgets(self, runtime_theme: ResolvedTheme) -> None:
        self._theme = runtime_theme
        self.setStyleSheet(build_stylesheet(runtime_theme))
        self.tabs.tabBar().apply_theme(runtime_theme)
        self.title_bar.apply_theme(runtime_theme)
        self.panel.set_theme(runtime_theme, self._assets.panel_blur, self._assets.noise)
        self._apply_theme_to_layout()
        self._update_panel_metrics()
        self._update_window_shape()
        self.panel.update()
        self.update()

    def _connect_screen_scale_updates(self) -> None:
        if self._screen_change_connected or self.windowHandle() is None:
            return
        self.windowHandle().screenChanged.connect(self._handle_screen_changed)
        self._screen_change_connected = True

    def _handle_screen_changed(self, _screen) -> None:
        self._refresh_runtime_scale_for_current_screen()

    def _apply_theme_to_layout(self) -> None:
        outer_margin = int(self._theme.spacing["outer_margin"])
        vertical_offset = int(self._theme.layout.get("panel_vertical_offset", 0))
        top_margin = max(8, outer_margin + max(0, vertical_offset))
        bottom_margin = max(8, outer_margin + max(0, -vertical_offset))
        self._body_layout.setContentsMargins(outer_margin, top_margin, outer_margin, bottom_margin)

        panel_padding = int(self._theme.spacing["panel_padding"])
        self._panel_layout.setContentsMargins(panel_padding, panel_padding, panel_padding, panel_padding)
        self._panel_layout.setSpacing(int(self._theme.spacing["section_gap"]))

        self._top_rows_layout.setHorizontalSpacing(int(self._theme.spacing["control_gap"]))
        self._top_rows_layout.setVerticalSpacing(int(self._theme.layout.get("file_row_gap", 8)))
        self._content_layout.setSpacing(int(self._theme.spacing["section_gap"]))
        self._left_column_layout.setSpacing(int(self._theme.spacing["section_gap"]))
        self._right_column_layout.setSpacing(int(self._theme.spacing["section_gap"]))
        self._action_column_layout.setSpacing(max(6, int(self._theme.spacing["control_gap"]) - 4))

        file_button_width = int(self._theme.chrome.get("file_button_width", 74))
        file_button_height = int(self._theme.chrome.get("file_button_height", self._theme.control_heights["input"]))
        self.source_button.setFixedSize(file_button_width, file_button_height)
        self.output_button.setFixedSize(file_button_width, file_button_height)
        title_preset_width = self._title_preset_width()
        title_preset_height = max(
            int(self._theme.chrome.get("title_preset_height", self._theme.chrome.get("window_button_size", 38))),
            int(self._theme.chrome.get("icon_font_size", round(self._theme.font_sizes['body'] * 12 / 13))) * 3,
        )
        self.preset_combo.setFixedSize(title_preset_width, title_preset_height)
        self.preset_menu_button.setFixedSize(max(32, title_preset_height), title_preset_height)
        self.title_bar._layout.invalidate()
        self.setMinimumWidth(max(1160, self.title_bar._layout.minimumSize().width()))

        action_width = int(self._theme.layout.get("action_column_width", 148))
        self.parts_folder_button.setFixedSize(max(132, int(round(action_width * 0.72))), file_button_height)
        self.convert_action_frame.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.convert_action_frame.setFixedWidth(action_width)
        button_height = int(self._theme.control_heights["button"])
        gear_width = max(34, min(52, button_height + 2))
        self.convert_action_frame.setFixedHeight(button_height)
        self.convert_button.setFixedSize(max(72, action_width - gear_width - 1), button_height)
        self.convert_mode_button.setFixedSize(gear_width, button_height)
        self.generate_action_frame.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.generate_action_frame.setFixedWidth(action_width)
        self.generate_action_frame.setFixedHeight(button_height)
        self.generate_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.generate_button.setFixedSize(action_width, button_height)

        refresh_height = int(self._theme.chrome.get("wind_refresh_button_height", 28))
        self.wind_panel.total_bones_label.setFixedHeight(refresh_height)
        self.wind_panel.refresh_button.setFixedHeight(refresh_height)

        left_column_width = int(self._theme.layout.get("left_column_width", 280))
        self.program_status_card.setFixedWidth(left_column_width)
        self.tabs.setMinimumHeight(int(self._theme.layout.get("tabs_min_height", 440)))
        self.panel.setMinimumHeight(int(self._theme.layout.get("panel_min_height", 680)))
        for layout in (
            self._outer_layout,
            self._body_layout,
            self._panel_layout,
            self._top_rows_layout,
            self._content_layout,
            self._action_column_layout,
        ):
            layout.invalidate()
            layout.activate()

    def _title_preset_width(self) -> int:
        configured_width = int(self._theme.chrome.get("title_preset_width", 136))
        current_text = self.preset_combo.currentText() or FACTORY_DEFAULT_PRESET_NAME
        text_width = self.preset_combo.fontMetrics().horizontalAdvance(current_text)
        return max(96, min(configured_width, text_width + 52))

    def _apply_saved_state(self) -> None:
        self._restore_geometry = self._default_restore_geometry_for_current_screen()
        self.setGeometry(self._restore_geometry)
        if self._state.is_maximized:
            self.showMaximized()

    def _default_restore_geometry_for_current_screen(self) -> QRect:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return QRect(self._restore_geometry)
        available = screen.availableGeometry()
        width = min(
            available.width(),
            max(self.minimumWidth(), int(round(available.width() * 0.66))),
        )
        height = min(
            available.height(),
            max(self.minimumHeight(), int(round(available.height() * 0.78))),
        )
        x = available.x() + max(0, (available.width() - width) // 2)
        y = available.y() + max(0, (available.height() - height) // 2)
        return QRect(x, y, width, height)

    def _refresh_layout_after_show(self) -> None:
        # The first frameless layout pass on Windows can be conservative while
        # the window is still settling. A second activation after show keeps the
        # split action column and stacked buttons at their intended sizes.
        self._apply_theme_to_layout()
        self._update_panel_metrics()
        self._sync_help_overlay_geometry()
        self.panel.updateGeometry()
        self.panel.update()
        self.updateGeometry()
        self.update()
        self._update_action_state()
        self._apply_help_prompt_state()

    def _apply_operator_state_to_widgets(self) -> None:
        self._persistence_suspended = True
        self._conversion_mode = self._operator_state.conversion_mode.value
        self.source_input.setText(self._operator_state.input_path)
        self.output_input.setText(self._operator_state.output_path)
        self._auto_output_path = (
            str(Path(self._operator_state.input_path).with_suffix(self._conversion_output_suffix()))
            if self._operator_state.input_path else None
        )
        if self._operator_state.input_path and not self._operator_state.output_path:
            self._set_default_output_from_source("", None, force=True)
        self.wind_panel.set_profile(self._operator_state.wind_profile)
        self.program_status_card.wind_profile_switch.set_profile(self._operator_state.wind_profile)
        self.wind_panel.set_global_options(
            is_ground_cover=self._operator_state.is_ground_cover,
            gust_attenuation=self._operator_state.gust_attenuation,
            skinning_quality=self._operator_state.skinning_quality,
            scattered_rig_mode=self._operator_state.scattered_rig_mode,
            orient_scattered_bones_from_instances=(
                self._operator_state.orient_scattered_bones_from_instances
            ),
        )
        self.geometry_panel.apply_proxy_settings(self._proxy_mesh_settings)
        self.geometry_panel.apply_fracture_preview_settings(self._fracture_preview_settings)
        self._sync_output_format()
        if hasattr(self, "_conversion_mode_actions"):
            for key, action in self._conversion_mode_actions.items():
                action.setChecked(key == self._conversion_mode)
        self._sync_parts_folder_button()
        self._persistence_suspended = False

    def _apply_saved_active_tab(self) -> None:
        active_tab_name = self._state.active_tab_name
        for index in range(self.tabs.count()):
            if self.tabs.tabText(index) == active_tab_name:
                self.tabs.setCurrentIndex(index)
                return

    def _apply_runtime_cleanup_summary(self) -> None:
        if not self._runtime_cleanup_summary.has_activity:
            return
        summary_message = f"Runtime cleanup: {self._runtime_cleanup_summary.to_message()}"
        if self._runtime_cleanup_summary.failed_paths:
            failed_paths = "\n".join(f"  - {failed_path}" for failed_path in self._runtime_cleanup_summary.failed_paths)
            summary_message = f"{summary_message}\n{failed_paths}"
        self._append_log(summary_message)

    def _apply_fbx_cache_startup_summary(self) -> None:
        summary = self._fbx_cache_startup_summary
        self._append_log(
            "FBX cache startup sweep: "
            f"{summary.entry_count} entrie(s), {_format_bytes(summary.total_bytes)}, "
            f"removed {summary.removed_entries} entrie(s) / {_format_bytes(summary.removed_bytes)}."
        )
        self._append_fbx_cache_failures_to_log(summary)

    def _apply_cache_maintenance_startup_summary(self) -> None:
        summary = self._cache_startup_summary
        source_removed = sum(bucket.removed_entries for bucket in summary.source_facts)
        source_removed_bytes = sum(bucket.removed_bytes for bucket in summary.source_facts)
        temp_removed = summary.temp_files.removed_entries if summary.temp_files else 0
        temp_removed_bytes = summary.temp_files.removed_bytes if summary.temp_files else 0
        source_failed = any(bucket.failed_paths for bucket in summary.source_facts)
        temp_failed = bool(summary.temp_files and summary.temp_files.failed_paths)
        if not source_removed and not temp_removed and not source_failed and not temp_failed:
            return
        self._append_log(
            "Cache maintenance startup sweep: "
            f"source facts removed {source_removed} entrie(s) / {_format_bytes(source_removed_bytes)}, "
            f"temp files removed {temp_removed} entrie(s) / {_format_bytes(temp_removed_bytes)}."
        )
        self._append_application_cache_failures_to_log(summary)

    def _fbx_payload_cache_root(self) -> Path:
        return self._runtime_paths.cache_root / "fbx-payloads"

    def _fbx_cache_max_bytes(self) -> int:
        return int(self._operator_snapshot.fbx_cache_max_size_gb) * 1024 * 1024 * 1024

    def _fbx_cache_max_age_seconds(self) -> int:
        return int(self._operator_snapshot.fbx_cache_max_age_days) * 24 * 60 * 60

    def _summarize_fbx_cache(self) -> FbxPayloadCacheSummary:
        return summarize_fbx_payload_cache(cache_root=self._fbx_payload_cache_root())

    def _sweep_fbx_cache(self) -> FbxPayloadCacheSummary:
        summary = sweep_fbx_payload_cache(
            cache_root=self._fbx_payload_cache_root(),
            max_bytes=self._fbx_cache_max_bytes(),
            max_age_seconds=self._fbx_cache_max_age_seconds(),
        )
        self._append_fbx_cache_failures_to_log(summary)
        return summary

    def _summarize_application_cache(self) -> CacheMaintenanceSummary:
        return summarize_application_cache(self._runtime_paths)

    def _sweep_application_cache(self) -> CacheMaintenanceSummary:
        summary = sweep_application_cache(
            self._runtime_paths,
            fbx_max_bytes=self._fbx_cache_max_bytes(),
            fbx_max_age_seconds=self._fbx_cache_max_age_seconds(),
        )
        self._append_application_cache_failures_to_log(summary)
        return summary

    def _clear_fbx_cache(self) -> FbxPayloadCacheSummary:
        summary = clear_fbx_payload_cache(cache_root=self._fbx_payload_cache_root())
        self._append_log(
            "FBX cache clear: "
            f"removed {summary.removed_entries} entrie(s) / {_format_bytes(summary.removed_bytes)}."
        )
        self._append_fbx_cache_failures_to_log(summary)
        return summary

    def _clear_application_cache(self) -> CacheMaintenanceSummary:
        summary = clear_application_cache(self._runtime_paths)
        self._append_log(
            "Cache clear: "
            f"removed {summary.removed_entries} entrie(s) / {_format_bytes(summary.removed_bytes)}."
        )
        self._append_application_cache_failures_to_log(summary)
        return summary

    def _apply_fbx_cache_settings(
        self,
        *,
        max_size_gb: int,
        max_age_days: int,
        debug_trace_enabled: bool | None = None,
    ) -> FbxPayloadCacheSummary:
        self._operator_snapshot = replace(
            self._operator_snapshot,
            fbx_cache_max_size_gb=max(1, int(max_size_gb)),
            fbx_cache_max_age_days=max(1, int(max_age_days)),
            debug_trace_enabled=True,
        )
        self._trace_logger = replace(self._trace_logger, debug_enabled=self._operator_snapshot.debug_trace_enabled)
        self._deps.save_gui_settings(self._operator_settings_path, self._operator_snapshot)
        self._trace(
            "settings.update",
            message="Global settings saved",
            data={"debug_trace_enabled": self._operator_snapshot.debug_trace_enabled},
        )
        summary = self._sweep_fbx_cache()
        self._set_status("FBX cache settings saved.")
        self._append_log(
            "FBX cache settings saved: "
            f"{self._operator_snapshot.fbx_cache_max_size_gb} GB, "
            f"{self._operator_snapshot.fbx_cache_max_age_days} days."
        )
        return summary

    def _append_fbx_cache_failures_to_log(self, summary: FbxPayloadCacheSummary) -> None:
        if not summary.failed_paths:
            return
        failed_paths = "\n".join(f"  - {failed_path}" for failed_path in summary.failed_paths)
        self._append_log(f"FBX cache warning: failed path(s)\n{failed_paths}")

    def _append_application_cache_failures_to_log(self, summary: CacheMaintenanceSummary) -> None:
        runtime_summary = getattr(self, "_runtime_cleanup_summary", None)
        runtime_failed_paths = tuple(getattr(runtime_summary, "failed_paths", ()))
        failed_paths = [path for path in summary.failed_paths if path not in runtime_failed_paths]
        if not failed_paths:
            return
        formatted = "\n".join(f"  - {failed_path}" for failed_path in failed_paths)
        self._append_log(f"Cache maintenance warning: failed path(s)\n{formatted}")

    def _refresh_state_cards(self) -> None:
        mode = _CONVERSION_MODE_LABELS.get(self._conversion_mode, self._conversion_mode)
        policy = self._operator_state.material_policy.value.replace("_", " ").title()
        if self._operator_state.material_policy.value == "single_material":
            material_path = self._operator_state.single_material_path or "not set"
            material_name = material_path.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
            materials = f"{policy}\n{material_name}"
            materials_tooltip = material_path
        else:
            bark = "set" if self._operator_state.bark_material_path else "not set"
            leaves = "set" if self._operator_state.leaves_material_path else "not set"
            materials = f"{policy}\nBark: {bark} · Leaves: {leaves}"
            materials_tooltip = (
                f"Bark: {self._operator_state.bark_material_path or '<none>'}\n"
                f"Leaves: {self._operator_state.leaves_material_path or '<none>'}"
            )
        scattered = self._scattered_parts_analysis
        if scattered is not None and scattered.eligible:
            rig_mode = self.wind_panel.scattered_rig_mode()
            skinning = _scattered_rig_mode_label(rig_mode)
            skinning_title = "Scattered Rig"
        else:
            skinning = f"{int(self._operator_state.skinning_quality)} weight{'s' if self._operator_state.skinning_quality != 1 else ''}"
            skinning_title = "Skinning Quality"
        self.program_status_card.set_summary(
            mode=mode,
            skinning=skinning,
            skinning_title=skinning_title,
            materials=materials,
            materials_tooltip=materials_tooltip,
        )

    def _update_action_state(self) -> None:
        has_input = bool(self.source_input.text().strip())
        has_output = bool(self.output_input.text().strip())
        convert_label = "Export Growth Data" if self._conversion_mode == ConversionMode.PVE_GROWTH else "Convert to USDA"
        self.convert_button.setText("Cancel" if self._conversion_running else convert_label)
        mode_label = _CONVERSION_MODE_LABELS.get(self._conversion_mode, "")
        self.convert_button.set_mode_caption("" if self._conversion_running else mode_label)
        if self._conversion_running:
            hint = "Cancel the current conversion."
        elif not has_input:
            hint = "Choose a SpeedTree Raw XML file to enable export."
        elif not has_output:
            hint = f"Choose an output {self._conversion_output_suffix()[1:].upper()} path to enable export."
        else:
            hint = f"{_conversion_mode_tooltip(self._conversion_mode)}\n{self._conversion_output_path()}"
        self.convert_button.setToolTip(hint)
        self.convert_button.setAccessibleDescription(hint)
        self.convert_button.setEnabled(self._conversion_running or (has_input and has_output))
        self.convert_mode_button.setEnabled(not self._conversion_running)
        self.parts_folder_button.setEnabled(not self._conversion_running)
        self.title_bar.settings_button.setEnabled(not self._conversion_running)
        if self._global_settings_dialog is not None:
            self._global_settings_dialog.set_controls_enabled(not self._conversion_running)
        self.preset_combo.setEnabled(not self._conversion_running)
        self.preset_menu_button.setEnabled(not self._conversion_running)
        if hasattr(self, "overwrite_preset_action"):
            selected_is_factory = self._current_preset_name() == FACTORY_DEFAULT_PRESET_NAME
            self.save_preset_action.setEnabled(not self._conversion_running)
            self.overwrite_preset_action.setEnabled(not self._conversion_running and not selected_is_factory)
            self.delete_preset_action.setEnabled(not self._conversion_running and not selected_is_factory)
            self.import_preset_action.setEnabled(not self._conversion_running)
            self.export_preset_action.setEnabled(not self._conversion_running and not selected_is_factory)
            self.reset_preset_action.setEnabled(not self._conversion_running)
        wind_preview_running = self._background_jobs.wind_preview_running
        self.wind_panel.refresh_button.setEnabled(has_input and not self._conversion_running and not self._wind_refresh_running)
        self.wind_panel.preview_button.setEnabled(has_input and not self._conversion_running and not wind_preview_running)
        self.wind_panel.terminal_bones_checkbox.setEnabled(
            self._conversion_mode == ConversionMode.SKELETAL_ASSEMBLY and not self._conversion_running
        )
        self.generate_button.setEnabled(
            has_input and not self._conversion_running and not self._wind_refresh_running and not self._wind_json_running
        )
        proxy_running = self._background_jobs.proxy_mesh_running or self._background_jobs.proxy_preview_running
        if self._proxy_preview_dialog is not None:
            self._proxy_preview_dialog.set_export_enabled(
                has_input and not self._conversion_running and not proxy_running
            )
        scattered_parts = bool(self._scattered_parts_analysis is not None and self._scattered_parts_analysis.eligible)
        self.geometry_panel.preview_proxy_button.setEnabled(
            has_input and not scattered_parts and not self._conversion_running
        )
        fracture_preview_running = self._background_jobs.fracture_preview_running
        self.geometry_panel.preview_fracture_button.setEnabled(
            has_input and not scattered_parts and not self._conversion_running and not fracture_preview_running
        )

    def _handle_convert_button_clicked(self) -> None:
        # One operator-facing control handles both states. Clicking during an
        # active conversion is semantically the same as pressing Cancel.
        if self._conversion_running:
            self.cancel_conversion()
            return
        self.run_conversion()

    def _set_status(self, text: str) -> None:
        self.program_status_card.set_passive_message(text)

    def _begin_status_activity(self, title: str, message: str) -> None:
        self.program_status_card.begin_activity(title, message)

    def _begin_conversion_status(self, message: str) -> None:
        self.program_status_card.begin_conversion(message)

    def _set_conversion_telemetry(self, telemetry) -> None:
        self.program_status_card.set_conversion_telemetry(telemetry)

    def _finish_status_activity(self, outcome: str, message: str) -> None:
        self.program_status_card.finish(outcome, message)

    def _conversion_status_log_context(self, request: ConversionRequest) -> str:
        wind_state = "loaded" if self._current_dynamic_wind is not None else "not loaded"
        lines = [
            f"Conversion mode: {request.conversion_mode.value}",
            f"CPU profile: {request.cpu_profile.value}",
            f"Cleanup policy: {request.cleanup_policy.value}",
            f"Material policy: {request.material_policy.value}",
            f"Ground cover: {self._operator_state.is_ground_cover}",
            f"Gust attenuation: {self._operator_state.gust_attenuation:.2f}",
            f"Skinning quality: {int(request.skinning_quality)} weight(s)",
            f"Scattered rig mode: {request.scattered_rig_mode.value}",
            f"Scattered bone orientation from instances: {request.orient_scattered_bones_from_instances}",
            f"Prototype rows: {len(request.prototype_source_configs)}",
            f"Wind groups: {wind_state}",
        ]
        if request.single_material_path:
            lines.append(f"Single material: {request.single_material_path}")
        if request.bark_material_path or request.leaves_material_path:
            lines.extend(
                (
                    f"Bark material: {request.bark_material_path or '<none>'}",
                    f"Leaves material: {request.leaves_material_path or '<none>'}",
                )
            )
        for override in request.base_material_overrides:
            lines.append(f"Base material {override.source_name}: {override.ue_asset_path or '<none>'}")
        for config in request.prototype_source_configs:
            source = config.asset_path if config.mode.value == "unreal_asset" else config.fbx_path
            name = config.source_name or config.source_key
            lines.append(f"Prototype {name}: {config.mode.value} -> {source or '<XML>'}")
        return "\n".join(lines)

    def _set_log(self, text: str) -> None:
        self._log_text = text.strip()
        if self._log_dialog is not None:
            self._log_dialog.set_text(self._log_text)

    def _append_log(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        if self._log_text:
            self._log_text = f"{self._log_text}\n\n{text}"
        else:
            self._log_text = text
        if self._log_dialog is not None:
            self._log_dialog.set_text(self._log_text)

    def _append_runtime_log(self, title: str, message: str = "") -> None:
        runtime_log_path = self._runtime_paths.settings_dir / "gui_runtime.log"
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        text = f"\n[{timestamp}] {title}\n"
        if message.strip():
            text = f"{text}{message.strip()}\n"
        try:
            self._runtime_paths.settings_dir.mkdir(parents=True, exist_ok=True)
            with runtime_log_path.open("a", encoding="utf-8") as handle:
                handle.write(text)
        except OSError:
            pass

    def _trace(self, kind: str, **kwargs) -> None:
        try:
            self._trace_logger.log(kind, **kwargs)
        except OSError:
            pass

    def _attach_preview_viewport_trace(self, viewport, *, job: str) -> None:
        if hasattr(viewport, "set_trace_callback"):
            viewport.set_trace_callback(lambda kind, data, current_job=job: self._trace(kind, job=current_job, data=data))

    def open_log_dialog(self) -> None:
        if self._log_dialog is None:
            self._log_dialog = TextDialog(
                title="Conversion Log",
                text=self._log_text or "No log entries yet.",
                parent=self,
            )
        else:
            self._log_dialog.set_text(self._log_text or "No log entries yet.")
        self._log_dialog.setStyleSheet(build_stylesheet(self._theme))
        self._log_dialog.show()
        self._log_dialog.raise_()
        self._log_dialog.activateWindow()

    def open_help_dialog(self) -> None:
        open_documentation(self)

    def open_support_dialog(self) -> None:
        if self._support_dialog is None:
            self._support_dialog = SupportDialog(
                on_export_diagnostics=self.export_diagnostics_bundle,
                parent=self,
            )
        self._support_dialog.setStyleSheet(build_stylesheet(self._theme))
        self._support_dialog.show()
        self._support_dialog.raise_()
        self._support_dialog.activateWindow()

    def open_global_settings_dialog(self) -> None:
        if self._conversion_running:
            return
        if self._global_settings_dialog is None:
            self._global_settings_dialog = GlobalSettingsDialog(self)
            self._global_settings_dialog.finished.connect(self._handle_global_settings_closed)
        self._global_settings_dialog.setStyleSheet(build_stylesheet(self._theme))
        self._global_settings_dialog.sync_from_settings()
        self._global_settings_dialog.set_controls_enabled(not self._conversion_running)
        self._global_settings_dialog.refresh_cache_summary()
        anchor = self.title_bar.settings_button.mapToGlobal(QPoint(0, self.title_bar.settings_button.height() + 6))
        self._global_settings_dialog.move(anchor)
        self._global_settings_dialog.show()
        self._global_settings_dialog.raise_()
        self._global_settings_dialog.activateWindow()

    def _handle_global_settings_closed(self, _result: int) -> None:
        self._global_settings_dialog = None

    def export_diagnostics_bundle(self) -> None:
        selected, _ = QFileDialog.getSaveFileName(
            self,
            "Export diagnostics bundle",
            str(self._default_diagnostics_bundle_path()),
            "Zip files (*.zip);;All files (*.*)",
        )
        if not selected:
            return
        bundle_path = Path(selected)
        if bundle_path.suffix.lower() != ".zip":
            bundle_path = bundle_path.with_suffix(".zip")
        try:
            self._save_operator_state()
            exported_path = export_diagnostics_bundle(
                build_diagnostics_bundle_request(
                    bundle_path=bundle_path,
                    settings_path=self._operator_settings_path,
                    runtime_paths=self._runtime_paths,
                    runtime_cleanup_summary=self._runtime_cleanup_summary,
                    active_preset_name=self._current_preset_name(),
                    selected_input_path=self.source_input.text().strip(),
                    selected_output_path=self.output_input.text().strip(),
                    in_app_log_text=self._log_text,
                )
            )
        except OSError as exc:
            self._report_error("Diagnostics export failed", str(exc), status="Diagnostics export failed.")
            return
        self._set_status(f"Diagnostics bundle exported: {exported_path}")
        self._append_log(f"Diagnostics bundle exported\n{exported_path}")

    def _default_diagnostics_bundle_path(self) -> Path:
        return self._runtime_paths.settings_dir / "SpeedAssembly_diagnostics.zip"

    def dismiss_help_prompt(self) -> None:
        self._state = replace(self._state, help_prompt_dismissed=True)
        self._apply_help_prompt_state()
        self._save_ui_shell_state()

    def _apply_help_prompt_state(self) -> None:
        visible = not self._state.help_prompt_dismissed
        if visible:
            self.help_callout.adjustSize()
            self._position_help_callout()
            self.help_callout.show()
            self.help_callout.raise_()
        else:
            self.help_callout.hide()

    def _position_help_callout(self) -> None:
        if not hasattr(self, "help_callout") or not hasattr(self, "title_bar"):
            return
        anchor = self.title_bar.help_button.mapTo(self, QPoint(0, self.title_bar.help_button.height()))
        margin = 8
        x = max(margin, min(anchor.x(), self.width() - self.help_callout.width() - margin))
        y = anchor.y() + margin
        self.help_callout.move(x, y)

    def _sync_help_overlay_geometry(self) -> None:
        if hasattr(self, "help_callout") and not self._state.help_prompt_dismissed:
            self._position_help_callout()
            self.help_callout.raise_()

    def open_adjust_ui_dialog(self) -> None:
        if self._adjust_ui_dialog is None:
            self._adjust_ui_dialog = AdjustUiDialog(
                base_theme=self._base_theme,
                applied_overrides=self._theme_overrides,
                current_theme=self._design_theme,
                on_preview=self._preview_theme_overrides,
                on_apply=self._apply_theme_overrides_runtime,
                on_save=self._save_theme_overrides,
                on_export=self._export_current_theme,
                parent=self,
            )
            self._adjust_ui_dialog.finished.connect(self._handle_adjust_ui_closed)
        self._adjust_ui_dialog.setStyleSheet(build_stylesheet(self._theme))
        self._adjust_ui_dialog.show()
        self._adjust_ui_dialog.raise_()
        self._adjust_ui_dialog.activateWindow()

    def _handle_adjust_ui_closed(self, _result: int) -> None:
        self._adjust_ui_dialog = None

    def _show_info(self, title: str, message: str) -> None:
        self._append_log(f"{title}\n{message}")

    def _preview_theme_overrides(self, overrides: ThemeOverrides, resolved_theme: ResolvedTheme) -> None:
        self._apply_runtime_theme(resolved_theme)

    def _apply_theme_overrides_runtime(self, overrides: ThemeOverrides, resolved_theme: ResolvedTheme) -> None:
        self._theme_overrides = ThemeOverrides(overrides.theme_name, deepcopy(overrides.payload))
        self._apply_runtime_theme(resolved_theme)

    def _save_theme_overrides(self, overrides: ThemeOverrides, resolved_theme: ResolvedTheme) -> None:
        self._apply_theme_overrides_runtime(overrides, resolved_theme)
        save_ui_theme_overrides(self._theme_overrides, self._theme_overrides_path)
        self._append_log(f"Adjust UI\nSaved theme overrides to {self._theme_overrides_path}")

    def _export_current_theme(self, resolved_theme: ResolvedTheme) -> Path:
        export_path = self._theme_export_path
        write_theme_payload(export_path, theme_to_payload(resolved_theme))
        self._append_log(f"Adjust UI\nExported merged theme to {export_path}")
        return export_path

    def _report_error(
        self,
        title: str,
        message: str,
        *,
        details: str | None = None,
        status: str | None = None,
    ) -> None:
        self._finish_status_activity("error", status or title)
        self._append_log(details or message)
        if title == "Wind Preview failed":
            from .wind_preview import wind_preview_error_text
            summary, context = wind_preview_error_text(message)
            parent = self._wind_preview_dialog if self._wind_preview_dialog is not None and self._wind_preview_dialog.isVisible() else self
            box = QMessageBox(parent)
            box.setWindowTitle(title)
            box.setIcon(QMessageBox.Icon.Critical)
            box.setTextFormat(Qt.TextFormat.RichText)
            box.setText(f'<span style="font-size:18px; font-weight:600;">{escape(summary)}</span>')
            if context:
                box.setInformativeText(escape(context))
            box.setStandardButtons(QMessageBox.StandardButton.Ok)
            box.exec()
            return
        QMessageBox.critical(self, title, message)

    def _handle_source_text_changed(self, text: str) -> None:
        previous_input = self._operator_state.input_path
        previous_auto_output = self._auto_output_path
        normalized_text = text.strip()
        self._operator_state = replace(self._operator_state, input_path=normalized_text)
        input_changed = normalized_text != previous_input
        if input_changed:
            self._scattered_parts_analysis = None
            self.wind_panel.set_scattered_parts_mode(active=False)
            self._shown_bone_gap_warning = None
            self.program_status_card.set_bone_gap_warning(())
            self.program_status_card.set_vertical_skeleton_warning(())
            self.program_status_card.set_winding_warning(None)
            if normalized_text:
                self.program_status_card.begin_activity("Inspecting XML", "Inspecting selected XML...")
            else:
                self.program_status_card.set_ready("Select an XML file to begin.")
            self.program_status_card.set_summary(source="Inspecting XML..." if normalized_text else "No XML selected")
            self._current_dynamic_wind = None
            self._proxy_mesh_preview_result = None
            self._proxy_mesh_preview_input_path = ""
            self._proxy_source_preview_scene = None
            self._proxy_source_preview_input_path = ""
            self._reset_fracture_manual_session_cuts()
            self._pending_generate_after_refresh = False
            self._pending_wind_preview_after_refresh = False
            self._set_default_output_from_source(previous_input, previous_auto_output)
        if not self._persistence_suspended:
            self._reload_input_dependent_tabs()
            self._schedule_operator_state_save()
            if input_changed:
                self._maybe_auto_refresh_wind_groups()
        self._refresh_state_cards()
        self._update_action_state()

    def _handle_output_text_changed(self, text: str) -> None:
        self._operator_state = replace(self._operator_state, output_path=text.strip())
        if not self._persistence_suspended:
            self._schedule_operator_state_save()
        self._update_action_state()

    def _reset_fracture_manual_session_cuts(self) -> None:
        fracture = self._fracture_preview_settings.fracture
        if not fracture.pinned_cut_joint_tokens:
            return
        self._fracture_preview_settings = replace(
            self._fracture_preview_settings,
            fracture=replace(fracture, pinned_cut_joint_tokens=()),
        )
        self.geometry_panel.apply_fracture_preview_settings(self._fracture_preview_settings)
        if self._fracture_preview_dialog is not None:
            self._fracture_preview_dialog.set_settings(self._fracture_preview_settings)

    def _set_default_output_from_source(
        self,
        previous_input: str,
        previous_auto_output: str | None,
        *,
        force: bool = False,
    ) -> None:
        source_path = self.source_input.text().strip()
        if not source_path:
            self._auto_output_path = None
            return
        suffix = self._conversion_output_suffix()
        new_auto_output = str(Path(source_path).with_suffix(suffix))
        current_output = self.output_input.text().strip()
        previous_default = previous_auto_output or (str(Path(previous_input).with_suffix(suffix)) if previous_input else "")
        current_path = Path(current_output) if current_output else None
        current_is_relative = bool(current_path is not None and not current_path.is_absolute())
        if force or not current_output or current_output == previous_default or current_is_relative:
            next_output = new_auto_output
        else:
            next_output = str(current_path.with_name(f"{Path(source_path).stem}{current_path.suffix or suffix}"))
        if next_output != current_output:
            self._persistence_suspended = True
            self.output_input.setText(next_output)
            self._persistence_suspended = False
            self._operator_state = replace(self._operator_state, output_path=next_output)
        self._auto_output_path = new_auto_output

    def _maybe_auto_refresh_wind_groups(self) -> None:
        input_path = self.source_input.text().strip()
        if not input_path or not Path(input_path).exists():
            self._source_refresh_timer.stop()
            return
        if self._source_wind_ready_key == (input_path, self.wind_panel.is_ground_cover_enabled()):
            return
        if self._background_jobs.source_discovery_running:
            return
        if self._conversion_running or self._wind_refresh_running or self._wind_json_running:
            return
        self._source_refresh_timer.start()

    def _schedule_operator_state_save(self) -> None:
        self._settings_save_timer.start()

    def _save_operator_state(self) -> None:
        try:
            state = self._operator_state
            self._operator_snapshot = save_nested_input_settings(
                self._deps,
                state,
                previous_snapshot=self._operator_snapshot,
                base_material_records=self.materials_panel.serialize_base_material_records(),
                part_source_records=self.materials_panel.serialize_part_source_records(),
                wind_group_records=self.wind_panel.serialize_settings(),
                proxy_mesh_settings=self._proxy_mesh_settings,
                fracture_preview_settings=self._fracture_preview_settings,
                settings_path=self._operator_settings_path,
            )
        except OSError:
            return

    def _set_wind_profile(self, profile: str) -> None:
        self.program_status_card.wind_profile_switch.set_profile(profile)
        self.wind_panel.set_profile(profile)
        self._operator_state = replace(self._operator_state, wind_profile=profile)
        self.program_status_card.wind_structure_warning.setVisible(
            profile == FORCE_BASED and bool(self.program_status_card.wind_structure_warning.text())
        )
        if self._wind_preview_dialog is not None and self._wind_preview_dialog.isVisible():
            self._wind_preview_dialog.set_profile(profile)
        self._handle_tab_state_changed()

    def _handle_tab_state_changed(self) -> None:
        self._operator_snapshot = replace(
            self._operator_snapshot,
            wind_group_settings=self.wind_panel.serialize_settings(),
        )
        self._operator_state = replace(
            self._operator_state,
            gust_attenuation=self.wind_panel.gust_attenuation(),
            is_ground_cover=self.wind_panel.is_ground_cover_enabled(),
            skinning_quality=self.wind_panel.skinning_quality(),
            scattered_rig_mode=self.wind_panel.scattered_rig_mode(),
            orient_scattered_bones_from_instances=(
                self.wind_panel.orient_scattered_bones_from_instances()
            ),
        )
        self._operator_snapshot = replace(
            self._operator_snapshot,
            wind_preview_session=update_wind_session(
                self._operator_snapshot.wind_preview_session,
                self.source_input.text().strip(),
                self._wind_export_data(),
            ),
        )
        if (
            self._wind_preview_dialog is not None
            and self._wind_preview_dialog.isVisible()
            and self._current_dynamic_wind is not None
        ):
            self._wind_preview_dialog.apply_group_settings(self._wind_export_data())
        self._schedule_operator_state_save()
        self._refresh_state_cards()

    def _handle_geometry_state_changed(self) -> None:
        self.materials_panel.apply_geometry_state(
            self.geometry_panel.current_snapshot(),
            cpu_profile=self._operator_state.cpu_profile,
        )
        self._handle_tab_state_changed()

    def _handle_proxy_settings_changed(self) -> None:
        self._proxy_mesh_settings = self.geometry_panel.proxy_settings()
        cached_proxy = self._proxy_mesh_preview_result
        if cached_proxy is not None and cached_proxy.settings != self._proxy_mesh_settings:
            self._proxy_mesh_preview_result = None
            self._proxy_mesh_preview_input_path = ""
        self._schedule_operator_state_save()

    def _reload_input_dependent_tabs(self) -> None:
        input_path = self.source_input.text().strip()
        if not input_path:
            self._background_jobs.cancel_source_discovery()
            self._clear_input_dependent_tabs()
            self.program_status_card.set_summary(source="No XML selected")
            return
        if not Path(input_path).exists():
            self._background_jobs.cancel_source_discovery()
            self._clear_input_dependent_tabs()
            self.program_status_card.set_summary(source="Selected XML is unavailable")
            self._finish_status_activity("error", "Selected XML path is unavailable.")
            return

        base_records = load_base_material_records(self._operator_snapshot)
        part_records = load_part_source_records(self._operator_snapshot)
        wind_records = load_wind_group_records(self._operator_snapshot)
        active_preset = self._active_preset()
        if active_preset is not None:
            if not base_records:
                base_records = active_preset.base_material_settings
            if not part_records:
                part_records = active_preset.part_mesh_settings
            if not wind_records:
                wind_records = dict(active_preset.wind_group_settings)

        if self._should_discover_source_async(input_path):
            self._clear_input_dependent_tabs()
            self._background_jobs.start_source_discovery(
                SourceDiscoveryRequest(
                    input_path=input_path,
                    base_persisted_records=base_records,
                    part_persisted_records=part_records,
                    is_ground_cover=self.wind_panel.is_ground_cover_enabled(),
                )
            )
            return

        self._background_jobs.cancel_source_discovery()
        try:
            result = self._deps.discover_source_rows(
                SourceDiscoveryRequest(
                    input_path=input_path,
                    base_persisted_records=base_records,
                    part_persisted_records=part_records,
                    is_ground_cover=self.wind_panel.is_ground_cover_enabled(),
                )
            )
        except Exception as exc:
            self._clear_input_dependent_tabs()
            self.program_status_card.set_summary(source="XML inspection failed")
            self._finish_status_activity("error", "Input discovery failed.")
            self._append_log(
                "Input discovery failed\n"
                f"input_path={input_path}\n"
                f"{type(exc).__name__}: {exc}\n"
                f"{traceback.format_exc().rstrip()}"
            )
            return

        self._apply_source_discovery(
            input_path=result.input_path,
            base_records=base_records,
            part_records=part_records,
            wind_records=wind_records,
            base_discovery=result.base,
            prototype_discovery=result.prototypes,
            missing_bone_generator_groups=result.missing_bone_generator_groups,
            scattered_parts=result.scattered_parts,
            strictly_vertical_joints=result.strictly_vertical_joints,
            skeleton_joint_count=result.skeleton_joint_count,
            winding_warning=result.winding_warning,
        )
        self._finish_status_activity("success", "Source rows loaded.")
        self._reuse_source_wind(result)

    def _should_discover_source_async(self, input_path: str) -> bool:
        try:
            return Path(input_path).stat().st_size >= self.ASYNC_SOURCE_DISCOVERY_THRESHOLD_BYTES
        except OSError:
            return False

    def _handle_source_discovery_result(self, result: SourceDiscoveryResult) -> None:
        if result.input_path != self.source_input.text().strip():
            return
        base_records = load_base_material_records(self._operator_snapshot)
        part_records = load_part_source_records(self._operator_snapshot)
        wind_records = load_wind_group_records(self._operator_snapshot)
        active_preset = self._active_preset()
        if active_preset is not None:
            if not base_records:
                base_records = active_preset.base_material_settings
            if not part_records:
                part_records = active_preset.part_mesh_settings
            if not wind_records:
                wind_records = dict(active_preset.wind_group_settings)
        self._apply_source_discovery(
            input_path=result.input_path,
            base_records=base_records,
            part_records=part_records,
            wind_records=wind_records,
            base_discovery=result.base,
            prototype_discovery=result.prototypes,
            missing_bone_generator_groups=result.missing_bone_generator_groups,
            scattered_parts=result.scattered_parts,
            strictly_vertical_joints=result.strictly_vertical_joints,
            skeleton_joint_count=result.skeleton_joint_count,
            winding_warning=result.winding_warning,
        )
        self._finish_status_activity("success", "Source rows loaded.")
        self._reuse_source_wind(result)
        self._maybe_auto_refresh_wind_groups()

    def _reuse_source_wind(self, result: SourceDiscoveryResult) -> None:
        self._source_wind_ready_key = None
        wind = result.wind_data
        if (
            self._operator_state.wind_profile == LEGACY
            and wind is not None
            and wind.is_ground_cover == self.wind_panel.is_ground_cover_enabled()
        ):
            self._source_refresh_timer.stop()
            self._source_wind_ready_key = (result.input_path, wind.is_ground_cover)
            self._handle_wind_data_loaded(wind, used_retry=False)

    def _handle_source_discovery_error(self, message: str) -> None:
        self._clear_input_dependent_tabs()
        self.program_status_card.set_summary(source="XML inspection failed")
        self._finish_status_activity("error", "Input discovery failed.")
        self._append_log(f"Input discovery failed\n{message}")

    def _apply_source_discovery(
        self,
        *,
        input_path: str,
        base_records,
        part_records,
        wind_records,
        base_discovery,
        prototype_discovery,
        missing_bone_generator_groups=(),
        scattered_parts=None,
        strictly_vertical_joints=(),
        skeleton_joint_count=0,
        winding_warning=None,
    ) -> None:
        base_count = len(base_discovery.rows)
        prototype_count = len(prototype_discovery.rows)
        instance_count = sum(int(row.instance_count) for row in prototype_discovery.rows)
        self._scattered_parts_analysis = scattered_parts
        if scattered_parts is not None and scattered_parts.eligible:
            structure = (
                f"Clustered · {scattered_parts.cluster_count:,} clusters"
                if scattered_parts.clustered
                else "Unclustered"
            )
            source_summary = (
                f"Scattered Parts · {structure}\n"
                f"Prototypes: {prototype_count}\n"
                f"Instances: {instance_count:,}\n"
                f"Bones: {skeleton_joint_count:,}"
            )
            self.wind_panel.set_scattered_parts_mode(
                active=True,
                clustered=scattered_parts.clustered,
                cluster_count=scattered_parts.cluster_count,
                instance_count=scattered_parts.instance_count,
            )
        else:
            source_summary = (
                f"Base slots: {base_count}\n"
                f"Prototypes: {prototype_count}\n"
                f"Instances: {instance_count:,}\n"
                f"Bones: {skeleton_joint_count:,}"
            )
            self.wind_panel.set_scattered_parts_mode(active=False)
        self.program_status_card.set_summary(source=source_summary)
        self.geometry_panel.load(prototype_discovery)
        self.materials_panel.load(
            input_path=input_path,
            base_persisted_records=base_records,
            part_persisted_records=part_records,
            geometry_snapshot=self.geometry_panel.current_snapshot(),
            cpu_profile=self._operator_state.cpu_profile,
            base_discovery=base_discovery,
            part_discovery=prototype_discovery,
        )
        self.wind_panel.set_persisted_settings(wind_records)
        self.wind_panel.clear()
        self.program_status_card.set_bone_gap_warning(missing_bone_generator_groups)
        self.program_status_card.set_vertical_skeleton_warning(strictly_vertical_joints)
        self.program_status_card.set_winding_warning(winding_warning)
        self._warn_about_missing_bone_generator_groups(input_path, missing_bone_generator_groups)
        self._handle_tab_state_changed()
        self._update_action_state()

    def _warn_about_missing_bone_generator_groups(
        self,
        input_path: str,
        groups: tuple[str, ...],
    ) -> None:
        warning_key = (input_path, groups)
        if not groups or warning_key == self._shown_bone_gap_warning:
            return
        self._shown_bone_gap_warning = warning_key
        group_list = "\n".join(f"• {group}" for group in groups)
        QMessageBox.warning(
            self,
            "Missing skeleton bones",
            "Attention: no bones are assigned to the following generator group(s):\n\n"
            f"{group_list}\n\n"
            "Bones from later groups may attach directly to an earlier group, causing long "
            "connections and potentially incorrect animation.\n\n"
            "Export is still allowed. Verify the skeleton before continuing.",
            QMessageBox.StandardButton.Ok,
        )

    def _clear_input_dependent_tabs(self) -> None:
        self._source_wind_ready_key = None
        self._scattered_parts_analysis = None
        self.program_status_card.set_vertical_skeleton_warning(())
        self.program_status_card.set_winding_warning(None)
        self.wind_panel.set_scattered_parts_mode(active=False)
        self.wind_panel.clear()
        self.geometry_panel.clear()
        self.materials_panel.clear()

    def browse_input(self) -> None:
        previous_input = self._operator_state.input_path
        previous_auto_output = self._auto_output_path
        initial = self.source_input.text().strip()
        if initial:
            initial_path = Path(initial)
            if initial_path.suffix.lower() == ".xml" or initial_path.is_file():
                initial = str(initial_path.parent)
        if not initial and self._operator_snapshot.last_input_path:
            initial = str(Path(self._operator_snapshot.last_input_path).parent)
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Select SpeedTree XML",
            initial,
            "XML files (*.xml);;All files (*.*)",
        )
        if not selected:
            return
        self.source_input.setText(selected)
        self._set_default_output_from_source(previous_input, previous_auto_output)
        self._set_status("Source XML selected.")

    def browse_output(self) -> None:
        is_pve = self._conversion_mode == ConversionMode.PVE_GROWTH
        format_name = "JSON" if is_pve else "USDA"
        suffix = self._conversion_output_suffix()
        current_output = self.output_input.text().strip()
        if current_output and current_output != self._auto_output_path:
            initial = current_output
        else:
            initial = self._operator_snapshot.last_output_path or current_output or f"tree{suffix}"
            if is_pve:
                initial = str(Path(initial).with_suffix(suffix))
        selected, _ = QFileDialog.getSaveFileName(
            self,
            f"Select {format_name} output",
            initial,
            "Growth Data JSON (*.json)" if is_pve else "USDA files (*.usda *.usd);;All files (*.*)",
        )
        if not selected:
            return
        self.output_input.setText(selected)
        self._set_status(f"Output {format_name} selected.")
        self._save_operator_state()

    def _browse_part_fbx(self, target_edit: QLineEdit) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Select part FBX",
            target_edit.text().strip() or "",
            "FBX files (*.fbx);;JSON test payloads (*.json);;All files (*.*)",
        )
        if selected:
            target_edit.setText(selected)

    def run_conversion(self) -> None:
        part_rows = tuple(self.geometry_panel.current_snapshot().values())
        if (
            self._operator_state.conversion_mode in PARTS_FOLDER_SUFFIXES
            and part_rows
            and all(row.source_mode == PrototypeSourceMode.UNREAL_ASSET for row in part_rows)
        ):
            self._set_status("Nothing to export: all parts use Unreal Reference.")
            return
        try:
            plan = self._prepare_current_conversion_plan()
        except ValueError as exc:
            self._report_conversion_plan_error(exc)
            return
        self._background_jobs.start_conversion(request=plan.request, run_async=plan.run_async)

    def _wind_export_data(self) -> DynamicWindData | None:
        if self._current_dynamic_wind is None:
            return None
        return replace(
            self._current_dynamic_wind,
            simulation_groups=self.wind_panel.collect_group_settings(),
            profile=self._operator_state.wind_profile,
            is_ground_cover=self.wind_panel.is_ground_cover_enabled(),
            gust_attenuation=self.wind_panel.gust_attenuation(),
        )

    def _prepare_current_conversion_plan(self):
        return self._deps.prepare_conversion_plan(
            input_path=self.source_input.text().strip(),
            output_path=self._conversion_output_path(),
            cpu_profile=self._operator_state.cpu_profile,
            cleanup_policy=self._current_cleanup_policy(),
            material_policy=self._operator_state.material_policy,
            bark_material_path=self._operator_state.bark_material_path or None,
            leaves_material_path=self._operator_state.leaves_material_path or None,
            single_material_path=self._operator_state.single_material_path or None,
            base_material_overrides=self.materials_panel.collect_base_material_overrides(),
            udim_material_settings=self.materials_panel.collect_udim_material_settings(),
            prototype_source_configs=self.materials_panel.collect_prototype_source_configs(),
            conversion_mode=self._operator_state.conversion_mode,
            skinning_quality=self.wind_panel.skinning_quality(),
            scattered_rig_mode=self.wind_panel.scattered_rig_mode(),
            orient_scattered_bones_from_instances=(
                self.wind_panel.orient_scattered_bones_from_instances()
            ),
            wind_profile=self._operator_state.wind_profile,
            wind_data=self._wind_export_data(),
            experimental_terminal_bones=(
                self._operator_state.conversion_mode == ConversionMode.SKELETAL_ASSEMBLY
                and self._operator_state.wind_profile == FORCE_BASED
                and self.wind_panel.terminal_bones_checkbox.isChecked()
            ),
            async_threshold_bytes=self.ASYNC_CONVERSION_THRESHOLD_BYTES,
            fbx_cache_max_bytes=self._fbx_cache_max_bytes(),
            fbx_cache_max_age_seconds=self._fbx_cache_max_age_seconds(),
        )

    def _conversion_output_path(self) -> str:
        output_path = self.output_input.text().strip()
        folder_suffix = PARTS_FOLDER_SUFFIXES.get(self._operator_state.conversion_mode)
        if not output_path or folder_suffix is None:
            return output_path
        output = Path(output_path)
        if not self.parts_folder_button.isChecked():
            return str(output.parent)
        return str(output.parent / f"{output.stem}_{folder_suffix}")

    def _sync_parts_folder_button(self) -> None:
        self.parts_folder_button.setVisible(self._operator_state.conversion_mode in PARTS_FOLDER_SUFFIXES)

    def _conversion_output_suffix(self) -> str:
        return ".json" if self._conversion_mode == ConversionMode.PVE_GROWTH else ".usda"

    def _sync_output_format(self) -> None:
        is_pve = self._conversion_mode == ConversionMode.PVE_GROWTH
        label = "Output JSON" if is_pve else "Output USDA"
        self.output_button.setText(label)
        self.output_button.setToolTip(f"Choose the {label.removeprefix('Output ')} output path.")
        self.output_input.setPlaceholderText(f"{label} path")
        self.output_input.setToolTip(
            "Growth Data JSON output path."
            if is_pve else "USDA output path. The filename stem becomes the authored base asset name."
        )
        self._update_action_state()

    def _report_conversion_plan_error(self, exc: ValueError) -> None:
        message = str(exc)
        if message == "Select a source XML file.":
            self._report_error("Missing input", message)
        elif message == "Select an output USDA path.":
            self._report_error("Missing output", message)
        elif isinstance(exc, OutputPathError) or message == "Select an output JSON path.":
            self._report_error("Invalid output", message)
            self.output_input.setFocus()
        elif message.startswith("Cannot convert until Unreal material paths are assigned"):
            self._report_error("Missing material assignments", message)
        else:
            self._report_error("Invalid material path", message)

    def refresh_wind_groups(self) -> None:
        self._source_refresh_timer.stop()
        input_path = self.source_input.text().strip()
        if not input_path:
            self._report_error("Missing input", "Select a source XML file before loading wind groups.")
            return
        self.wind_panel.set_persisted_settings(
            load_wind_group_records(self._operator_snapshot)
        )
        plan = self._deps.prepare_wind_inspection_plan(
            profile=self._operator_state.wind_profile,
            input_path=input_path,
            is_ground_cover=self.wind_panel.is_ground_cover_enabled(),
            scattered_rig_mode=self.wind_panel.scattered_rig_mode(),
            orient_scattered_bones_from_instances=(
                self.wind_panel.orient_scattered_bones_from_instances()
            ),
            async_threshold_bytes=self.ASYNC_WIND_REFRESH_THRESHOLD_BYTES,
        )
        self._background_jobs.start_wind_refresh(plan.request, run_async=plan.run_async)

    def run_generate_wind_json(self) -> None:
        self._source_refresh_timer.stop()
        if self._current_dynamic_wind is None:
            self._pending_generate_after_refresh = True
            self.refresh_wind_groups()
            return
        input_path = self.source_input.text().strip()
        if not input_path:
            self._report_error("Missing input", "Select a source XML file before generating wind JSON.")
            return
        output_path = self._deps.derive_wind_json_output_path(
            input_path,
            self.output_input.text().strip(),
        )
        request = self._deps.WindGenerationRequest(
            input_path=input_path,
            output_path=str(output_path),
            data=self._wind_export_data(),
            profile=self._operator_state.wind_profile,
            root_name=Path(self.output_input.text()).stem if self.output_input.text().strip() else None,
            group_settings=self.wind_panel.collect_group_settings(),
            gust_attenuation=self.wind_panel.gust_attenuation(),
            is_ground_cover=self.wind_panel.is_ground_cover_enabled(),
            scattered_rig_mode=self.wind_panel.scattered_rig_mode(),
            orient_scattered_bones_from_instances=(
                self.wind_panel.orient_scattered_bones_from_instances()
            ),
        )
        self._background_jobs.start_wind_json_generation(request)

    def open_wind_preview_dialog(self) -> None:
        input_path = self.source_input.text().strip()
        if not input_path:
            self._report_error("Missing input", "Select a source XML file before previewing wind groups.")
            return
        if self._source_refresh_timer.isActive() or self._wind_refresh_running:
            self._pending_wind_preview_after_refresh = True
            self._set_status("Inspecting wind groups; Wind Preview will open when ready...")
            return
        self._source_refresh_timer.stop()
        if self._wind_preview_dialog is not None and self._wind_preview_dialog.isVisible():
            focus_preview_dialog(self._wind_preview_dialog)
            return
        try:
            request = self._deps.prepare_wind_preview_request(
                input_path=input_path,
                scattered_rig_mode=self.wind_panel.scattered_rig_mode(),
                orient_scattered_bones_from_instances=(
                    self.wind_panel.orient_scattered_bones_from_instances()
                ),
            )
        except ValueError as exc:
            self._report_error("Missing input", str(exc))
            return
        dialog = WindPreviewDialog(
            parent=None,
            external_preview_requested=self._background_jobs.start_wind_preview,
            profile=self._operator_state.wind_profile,
            initial_wind_data=self._wind_export_data(),
            root_name=Path(self.output_input.text()).stem if self.output_input.text().strip() else None,
            wind_session_snapshot=self._operator_snapshot.wind_preview_session,
            wind_session_changed=self._save_wind_preview_session,
        )
        configure_preview_dialog(dialog, owner=self, stylesheet=self.styleSheet())
        self._attach_preview_viewport_trace(dialog.viewport, job="wind_preview")
        self._wind_preview_dialog = dialog
        focus_preview_dialog(dialog)
        self._trace(
            "scene.request",
            job="wind_preview",
            message="Wind Preview scene requested",
            data={"input_path": request.input_path},
        )
        self._background_jobs.start_wind_preview(request)

    def open_proxy_preview_dialog(self) -> None:
        self._source_refresh_timer.stop()
        if self._proxy_preview_dialog is not None and self._proxy_preview_dialog.isVisible():
            focus_preview_dialog(self._proxy_preview_dialog)
            return
        if self._background_jobs.fracture_preview_running:
            self._background_jobs.cancel_fracture_preview()
            if self._fracture_preview_dialog is not None and self._fracture_preview_dialog.current_preview is None:
                self._fracture_preview_dialog.set_error("Preview generation cancelled.")
        self._proxy_mesh_settings = self.geometry_panel.proxy_settings()
        try:
            request = self._build_proxy_source_request()
        except ValueError as exc:
            self._report_error("Missing input", str(exc))
            return

        input_path = request.input_path
        source_signature = proxy_source_signature(input_path)
        dialog = ProxyPreviewDialog(
            settings=self._proxy_mesh_settings,
            initial_proxy=self._proxy_preview_result_for_input(input_path),
            source_scene=self._proxy_source_scene_for_input(input_path),
            output_path=str(derive_proxy_usda_output_path(request.input_path, request.output_path)),
            on_generate_proxy=self.run_generate_proxy_mesh,
            on_settings_changed=lambda settings, current_input=input_path, current_request=request: self._handle_proxy_preview_settings_changed(
                current_input,
                current_request,
                settings,
            ),
            on_preview_ready=lambda proxy, current_input=input_path: self._cache_proxy_preview_result(
                current_input,
                proxy,
                source_signature=source_signature,
            ),
            on_preview_closed=lambda settings, proxy, current_input=input_path: self._handle_proxy_preview_closed(
                current_input,
                settings,
                proxy,
                source_signature=source_signature,
            ),
            parent=None,
        )
        configure_preview_dialog(dialog, owner=self, stylesheet=self.styleSheet())
        self._attach_preview_viewport_trace(dialog.viewport, job="proxy_preview")
        self._proxy_preview_dialog = dialog
        focus_preview_dialog(dialog)

    def open_part_preview_dialog(self, source_key: str) -> None:
        self._source_refresh_timer.stop()
        input_path = self.source_input.text().strip()
        if not input_path:
            self._report_error("Missing input", "Select a source XML file before previewing an instanced part.")
            return
        self.materials_panel.apply_geometry_state(
            self.geometry_panel.current_snapshot(),
            cpu_profile=self._operator_state.cpu_profile,
        )
        value = self.materials_panel.part_source_value(source_key)
        if value is None:
            self._report_error("Missing part", f"Could not find instanced part {source_key}.")
            return
        if self._part_preview_dialog is not None and self._part_preview_dialog.isVisible():
            self._part_preview_dialog.close()
        dialog = PartPrototypePreviewDialog(
            input_path=input_path,
            value=value,
            cpu_profile=self._operator_state.cpu_profile,
            fbx_cache_max_bytes=self._fbx_cache_max_bytes(),
            fbx_cache_max_age_seconds=self._fbx_cache_max_age_seconds(),
            browse_fbx=self._browse_part_fbx,
            inspect_fbx_slots=self._inspect_part_preview_fbx_slots,
            on_apply=self._apply_part_preview_value,
            on_preview_requested=self._start_part_preview,
            parent=None,
        )
        configure_preview_dialog(dialog, owner=self, stylesheet=self.styleSheet())
        self._attach_preview_viewport_trace(dialog.viewport, job="part_preview")
        self._part_preview_dialog = dialog
        focus_preview_dialog(dialog)

    def _apply_part_preview_value(self, value) -> None:
        self.geometry_panel.apply_part_source_value(value)
        self.materials_panel.apply_geometry_state(
            self.geometry_panel.current_snapshot(),
            cpu_profile=self._operator_state.cpu_profile,
        )
        self.materials_panel.apply_part_source_value(value)
        self._handle_tab_state_changed()
        self._set_status("Instanced part settings applied.")

    def _start_part_preview(self, request, settings) -> None:
        self._background_jobs.start_part_preview(request, settings)

    def _inspect_part_preview_fbx_slots(self, fbx_path: str, slot_overrides) -> tuple:
        from ..settings_service import FbxMaterialSlotSettingRecord

        persisted_records = tuple(
            FbxMaterialSlotSettingRecord(
                slot_name=override.slot_name,
                ue_asset_path=override.ue_asset_path or "",
                udim_mode=override.udim_mode,
                udim_id=override.udim_id,
            )
            for override in slot_overrides
        )
        return self._deps.inspect_fbx_material_slot_rows(
            fbx_path,
            cpu_profile=self._operator_state.cpu_profile,
            persisted_records=persisted_records,
        )

    def _handle_part_preview_loading(self, message: str) -> None:
        if self._part_preview_dialog is not None:
            self._part_preview_dialog.set_loading(message)

    def _handle_part_preview_result(self, result) -> None:
        if self._part_preview_dialog is not None:
            self._part_preview_dialog.set_preview(result)
        self._finish_status_activity("success", "Part Preview ready.")

    def _handle_part_preview_error_message(self, message: str) -> None:
        if self._part_preview_dialog is not None:
            self._part_preview_dialog.set_error(message)
        self._finish_status_activity("error", "Part Preview failed.")

    def open_fracture_preview_dialog(self) -> None:
        self._source_refresh_timer.stop()
        if self._fracture_preview_dialog is not None and self._fracture_preview_dialog.isVisible():
            focus_preview_dialog(self._fracture_preview_dialog)
            return
        if self._proxy_preview_dialog is not None:
            self._proxy_preview_dialog.close()
            self._proxy_preview_dialog = None
        if self._background_jobs.fracture_preview_running:
            if self._fracture_preview_dialog is not None:
                focus_preview_dialog(self._fracture_preview_dialog)
            return
        settings = self._fracture_preview_settings
        try:
            request = self._build_fracture_preview_request()
        except ValueError as exc:
            self._report_error("Missing input", str(exc))
            return
        self._append_runtime_log(
            "INFO Fracture Preview requested",
            "\n".join(
                (
                    f"input_path={request.input_path}",
                    f"output_path={request.output_path}",
                    f"target_branch_count={settings.fracture.target_piece_count}",
                    f"force_stump_piece={settings.fracture.force_stump_piece}",
                    f"separate_stems={settings.fracture.separate_stems}",
                    f"branch_height_bias={settings.fracture.branch_height_bias}",
                    f"generate_caps={settings.fracture.generate_caps}",
                    f"detailed_cuts_enabled={settings.fracture.detailed_cuts_enabled}",
                    f"detailed_cut_intensity={settings.fracture.detailed_cut_intensity}",
                    f"detailed_cut_scale={settings.fracture.detailed_cut_scale}",
                    f"detailed_cut_density={settings.fracture.detailed_cut_density}",
                    f"detailed_cut_max_bend_angle={settings.fracture.detailed_cut_max_bend_angle}",
                    f"preview_polycount={settings.final_polycount}",
                    f"remove_small_branches={settings.branch_prune_aggression}",
                    f"preview_base_priority={settings.base_mesh_priority}",
                    f"preview_prototype_faces={settings.max_prototype_faces}",
                )
            ),
        )
        self._trace(
            "job.start",
            job="fracture_preview",
            message="Fracture Preview requested",
            data={
                "input_path": request.input_path,
                "output_path": request.output_path,
                "target_branch_count": settings.fracture.target_piece_count,
                "force_stump_piece": settings.fracture.force_stump_piece,
                "separate_stems": settings.fracture.separate_stems,
                "branch_height_bias": settings.fracture.branch_height_bias,
                "generate_caps": settings.fracture.generate_caps,
                "detailed_cuts_enabled": settings.fracture.detailed_cuts_enabled,
                "detailed_cut_intensity": settings.fracture.detailed_cut_intensity,
                "detailed_cut_scale": settings.fracture.detailed_cut_scale,
                "detailed_cut_density": settings.fracture.detailed_cut_density,
                "detailed_cut_max_bend_angle": settings.fracture.detailed_cut_max_bend_angle,
                "preview_polycount": settings.final_polycount,
                "remove_small_branches": settings.branch_prune_aggression,
            },
            debug_data={
                "preview_base_priority": settings.base_mesh_priority,
                "preview_prototype_faces": settings.max_prototype_faces,
            },
        )
        dialog = FracturePreviewDialog(
            settings=settings,
            on_settings_changed=self._handle_fracture_preview_settings_changed,
            on_export_requested=self.run_export_fracture_usda,
            parent=None,
        )
        configure_preview_dialog(dialog, owner=self, stylesheet=self.styleSheet())
        self._attach_preview_viewport_trace(dialog.viewport, job="fracture_preview")
        self._fracture_preview_dialog = dialog
        focus_preview_dialog(dialog)
        self._trace(
            "scene.request",
            job="fracture_preview",
            message="Fracture Preview scene requested",
            data=_fracture_preview_trace_payload(settings),
        )
        cached_preview = self._fracture_preview_cache_get(request, settings)
        if cached_preview is not None:
            self._trace("cache.hit", job="fracture_preview", message="Fracture Preview cache hit")
            self._handle_fracture_preview_result(cached_preview)
            return
        self._background_jobs.start_fracture_preview(request, settings)

    def _handle_fracture_preview_result(self, preview) -> None:
        if preview.viewport_scene is None:
            preview = replace(preview, viewport_scene=build_fracture_viewport_scene(preview))
        resolved_manual_tokens = tuple(
            cut.joint_token
            for cut in preview.plan.selected_cut_sites
            if cut.reason.startswith("manual_pinned")
        )
        if resolved_manual_tokens != self._fracture_preview_settings.fracture.pinned_cut_joint_tokens:
            self._fracture_preview_settings = replace(
                self._fracture_preview_settings,
                fracture=replace(
                    self._fracture_preview_settings.fracture,
                    pinned_cut_joint_tokens=resolved_manual_tokens,
                ),
            )
            self.geometry_panel.apply_fracture_preview_settings(self._fracture_preview_settings)
            self._schedule_operator_state_save()
            self._trace(
                "settings.snap",
                job="fracture_preview",
                message="Manual cut snapped to a closed Base Mesh cross-section",
                data={"manual_cut_tokens": resolved_manual_tokens},
            )
        try:
            self._fracture_preview_cache_put(self._build_fracture_preview_request(), self._fracture_preview_settings, preview)
        except ValueError:
            pass
        dialog = self._fracture_preview_dialog
        if dialog is None:
            dialog = FracturePreviewDialog(
                settings=self._fracture_preview_settings,
                on_settings_changed=self._handle_fracture_preview_settings_changed,
                on_export_requested=self.run_export_fracture_usda,
                parent=None,
            )
            configure_preview_dialog(dialog, owner=self, stylesheet=self.styleSheet())
            self._attach_preview_viewport_trace(dialog.viewport, job="fracture_preview")
            self._fracture_preview_dialog = dialog
        dialog.set_settings(self._fracture_preview_settings)
        self._append_runtime_log(
            "INFO Fracture Preview result received",
            "\n".join(
                (
                    f"piece_count={preview.plan.actual_piece_count}",
                    f"prototype_count={len(preview.prototypes)}",
                    f"instance_count={len(preview.instances)}",
                )
            ),
        )
        self._trace(
            "job.result",
            job="fracture_preview",
            message="Fracture Preview result received",
            data={
                "piece_count": preview.plan.actual_piece_count,
                "prototype_count": len(preview.prototypes),
                "instance_count": len(preview.instances),
            },
        )
        self._trace(
            "scene.ready",
            job="fracture_preview",
            message="Fracture Preview scene ready",
            data={
                "scene_id": preview.viewport_scene.scene_id,
                "batch_count": len(preview.viewport_scene.mesh_batches),
                "draw_call_count": len(preview.viewport_scene.draw_calls),
                "bone_segment_count": len(preview.viewport_scene.bone_segments),
                "uploaded_triangles": preview.viewport_scene.stats.uploaded_triangles,
                "logical_triangles": preview.viewport_scene.stats.logical_triangles,
            },
        )
        self._append_runtime_log("INFO Fracture Preview preparing viewport mesh")
        self._trace("viewport.prepare", job="fracture_preview", message="Fracture Preview preparing viewport mesh")
        try:
            dialog.set_preview(preview)
        except Exception as exc:
            detail = traceback.format_exc()
            self._append_runtime_log("ERROR Fracture Preview viewport failed", detail)
            self._trace("viewport.error", job="fracture_preview", message=str(exc), data={"traceback": detail})
            error_message = str(exc).strip() or type(exc).__name__
            runtime_log_path = self._runtime_paths.settings_dir / "gui_runtime.log"
            dialog.set_error(f"Preview viewport failed: {error_message}\nDebug log: {runtime_log_path}")
            self._finish_status_activity("error", "Fracture Preview viewport failed.")
            focus_preview_dialog(dialog)
            return
        viewport_mesh = dialog.viewport_mesh
        if viewport_mesh is not None:
            self._append_runtime_log(
                "INFO Fracture Preview viewport mesh ready",
                "\n".join(
                    (
                        f"piece_count={viewport_mesh.piece_count}",
                        f"instance_count={viewport_mesh.instance_count}",
                        f"uploaded_triangles={viewport_mesh.uploaded_triangle_count}",
                        f"logical_triangles={viewport_mesh.triangle_count}",
                    )
                ),
            )
            self._trace(
                "viewport.upload",
                job="fracture_preview",
                message="Fracture Preview viewport mesh ready",
                data={
                    "piece_count": viewport_mesh.piece_count,
                    "instance_count": viewport_mesh.instance_count,
                    "uploaded_triangles": viewport_mesh.uploaded_triangle_count,
                    "logical_triangles": viewport_mesh.triangle_count,
                },
            )
        self._finish_status_activity(
            "success",
            f"Fracture Preview ready: {preview.plan.actual_piece_count} piece(s).",
        )
        focus_preview_dialog(dialog)

    def _handle_fracture_preview_error_message(self, message: str) -> None:
        self._trace("scene.error", job="fracture_preview", message=message)
        if self._fracture_preview_dialog is not None:
            self._fracture_preview_dialog.set_error("Preview generation failed. See log for details.")

    def _handle_fracture_preview_settings_changed(self, settings: FracturePreviewSettings) -> None:
        previous_settings = self._fracture_preview_settings
        self._fracture_preview_settings = settings
        self.geometry_panel.apply_fracture_preview_settings(settings)
        self._schedule_operator_state_save()
        self._trace(
            "settings.change",
            job="fracture_preview",
            message="Fracture Preview settings changed",
            data=_fracture_preview_trace_payload(settings),
        )
        if _fracture_preview_visual_only_settings_changed(previous_settings, settings):
            self._trace(
                "scene.visual_update",
                job="fracture_preview",
                message="Fracture Preview visual collision settings updated",
                data=_fracture_preview_trace_payload(settings),
            )
            return
        try:
            request = self._build_fracture_preview_request()
        except ValueError as exc:
            self._report_error("Missing input", str(exc))
            return
        self._append_runtime_log(
            "INFO Fracture Preview settings changed",
            "\n".join(
                (
                    f"target_branch_count={settings.fracture.target_piece_count}",
                    f"force_stump_piece={settings.fracture.force_stump_piece}",
                    f"separate_stems={settings.fracture.separate_stems}",
                    f"branch_height_bias={settings.fracture.branch_height_bias}",
                    f"generate_caps={settings.fracture.generate_caps}",
                    f"detailed_cuts_enabled={settings.fracture.detailed_cuts_enabled}",
                    f"detailed_cut_intensity={settings.fracture.detailed_cut_intensity}",
                    f"detailed_cut_scale={settings.fracture.detailed_cut_scale}",
                    f"detailed_cut_density={settings.fracture.detailed_cut_density}",
                    f"detailed_cut_max_bend_angle={settings.fracture.detailed_cut_max_bend_angle}",
                    f"preview_polycount={settings.final_polycount}",
                    f"remove_small_branches={settings.branch_prune_aggression}",
                    f"preview_base_priority={settings.base_mesh_priority}",
                )
            ),
        )
        self._trace(
            "scene.request",
            job="fracture_preview",
            message="Fracture Preview scene requested",
            data=_fracture_preview_trace_payload(settings),
        )
        cached_preview = self._fracture_preview_cache_get(request, settings)
        if cached_preview is not None:
            self._background_jobs.cancel_fracture_preview()
            self._trace("cache.hit", job="fracture_preview", message="Fracture Preview cache hit")
            self._handle_fracture_preview_result(cached_preview)
            return
        self._background_jobs.start_fracture_preview(request, settings)

    def _fracture_preview_cache_get(self, request: FracturePreviewSourceRequest, settings: FracturePreviewSettings):
        key = self._fracture_preview_cache_key(request, settings)
        cached = self._fracture_preview_cache.get(key)
        if cached is None:
            return None
        self._fracture_preview_cache.move_to_end(key)
        return cached

    def _fracture_preview_cache_put(self, request: FracturePreviewSourceRequest, settings: FracturePreviewSettings, preview) -> None:
        key = self._fracture_preview_cache_key(request, settings)
        self._fracture_preview_cache[key] = preview
        self._fracture_preview_cache.move_to_end(key)
        while len(self._fracture_preview_cache) > 6:
            self._fracture_preview_cache.popitem(last=False)

    def _fracture_preview_cache_key(
        self,
        request: FracturePreviewSourceRequest,
        settings: FracturePreviewSettings,
    ) -> tuple[object, object]:
        return (
            (
                request.input_path,
                request.output_path,
                request.output_directory,
                request.output_naming_template,
                request.cpu_profile.value,
            ),
            settings,
        )

    def _handle_proxy_preview_settings_changed(
        self,
        input_path: str,
        request: ProxyMeshSourceRequest,
        settings: ProxyMeshSettings,
    ) -> None:
        self._proxy_mesh_settings = settings
        self.geometry_panel.apply_proxy_settings(settings)
        cached_proxy = self._proxy_preview_result_for_input(input_path)
        reusable_proxy = None
        if cached_proxy is not None:
            try:
                reusable_proxy = update_proxy_collision(cached_proxy, settings)
            except ProxyMeshError:
                reusable_proxy = None
        if reusable_proxy is None and cached_proxy is not None and cached_proxy.settings != settings:
            self._proxy_mesh_preview_result = None
            self._proxy_mesh_preview_input_path = ""
        self._schedule_operator_state_save()
        self._trace(
            "scene.request",
            job="proxy_preview",
            message="Proxy Preview scene requested",
            data={
                "input_path": request.input_path,
                "output_path": request.output_path,
                "final_polycount": settings.final_polycount,
                "base_mesh_priority": settings.base_mesh_priority,
                "fuse_base_mesh_vertices": settings.fuse_base_mesh_vertices,
                "branch_prune_aggression": settings.branch_prune_aggression,
                "density_resolution": settings.density_resolution,
                "collision_enabled": settings.collision.enabled,
                "collision_mode": settings.collision.mode.value,
            },
        )
        if reusable_proxy is not None:
            if reusable_proxy.collision_source is not None:
                if self._background_jobs.proxy_preview_running:
                    self._background_jobs.cancel_proxy_mesh_preview()
                self._handle_proxy_preview_result(reusable_proxy)
                return
            previous_collision = cached_proxy.settings.collision
            same_fit = replace(previous_collision, enabled=settings.collision.enabled) == settings.collision
            zero_size = settings.collision.height_multiplier == 0.0 or settings.collision.width_multiplier == 0.0
            can_apply_now = (
                settings.collision == previous_collision
                or (same_fit and (not settings.collision.enabled or zero_size or bool(cached_proxy.collision_meshes)))
            )
            if can_apply_now:
                if self._background_jobs.proxy_preview_running:
                    self._background_jobs.cancel_proxy_mesh_preview()
                self._handle_proxy_preview_result(reusable_proxy)
                return
            self._background_jobs.start_proxy_mesh_preview(request, settings, collision_only=True)
            return
        dialog = self._proxy_preview_dialog
        source_scene = self._proxy_source_scene_for_input(input_path)
        if source_scene is None and dialog is not None:
            dialog.set_source_scene(None)
        self._background_jobs.start_proxy_mesh_preview(
            request,
            settings,
            include_source_scene=source_scene is None,
        )

    def _handle_proxy_collision_preview_result(self, settings: ProxyMeshSettings, collision_meshes) -> None:
        input_path = self.source_input.text().strip()
        cached_proxy = self._proxy_preview_result_for_input(input_path)
        if cached_proxy is None:
            self._handle_proxy_preview_error_message("Proxy collision finished without a reusable Proxy Mesh.")
            return
        try:
            proxy = update_proxy_collision(cached_proxy, settings, tuple(collision_meshes))
        except ProxyMeshError as exc:
            self._handle_proxy_preview_error_message(str(exc))
            return
        self._handle_proxy_preview_result(proxy)

    def _handle_proxy_preview_loading(self, message: str) -> None:
        if self._proxy_preview_dialog is not None:
            self._proxy_preview_dialog.set_loading(message)

    def _handle_proxy_preview_result(
        self,
        proxy: ProxyMeshResult,
        source_scene: ViewportScene | None = None,
    ) -> None:
        input_path = self.source_input.text().strip()
        self._cache_proxy_preview_result(input_path, proxy)
        if source_scene is not None:
            self._proxy_source_preview_scene = source_scene
            self._proxy_source_preview_input_path = input_path
            self._proxy_source_preview_signature = proxy_source_signature(input_path)
        self._finish_status_activity("success", "Proxy Preview ready.")
        self._trace(
            "job.result",
            job="proxy_preview",
            message="Proxy Preview result received",
            data={
                "mesh_name": proxy.mesh.name,
                "point_count": proxy.mesh.point_count,
                "face_count": proxy.mesh.face_count,
                "source_instance_count": proxy.source_instance_count,
            },
        )
        self._trace(
            "scene.ready",
            job="proxy_preview",
            message="Proxy Preview scene ready",
            data={
                "mesh_name": proxy.mesh.name,
                "uploaded_triangles": proxy.mesh.face_count,
                "logical_triangles": proxy.mesh.face_count,
                "source_instance_count": proxy.source_instance_count,
            },
        )
        dialog = self._proxy_preview_dialog
        if dialog is not None:
            if source_scene is not None:
                dialog.set_source_scene(source_scene)
            dialog.set_proxy(proxy)
            self._trace(
                "viewport.upload",
                job="proxy_preview",
                message="Proxy Preview viewport mesh ready",
                data={
                    "uploaded_triangles": proxy.mesh.face_count,
                    "logical_triangles": proxy.mesh.face_count,
                    "vertex_count": dialog.viewport.vertex_count,
                },
            )

    def _handle_proxy_preview_error_message(self, message: str) -> None:
        self._trace("scene.error", job="proxy_preview", message=message)
        self._record_proxy_preview_error(message)
        self._finish_status_activity("error", "Proxy Preview failed.")
        if self._proxy_preview_dialog is not None:
            self._proxy_preview_dialog.set_error(message)

    def _handle_proxy_preview_closed(
        self,
        input_path: str,
        settings: ProxyMeshSettings,
        proxy: ProxyMeshResult | None,
        *,
        source_signature: tuple[Path, int, int] | None = None,
    ) -> None:
        if self._background_jobs.proxy_preview_running:
            self._background_jobs.cancel_proxy_mesh_preview()
            self._finish_status_activity("cancelled", "Proxy Preview cancelled.")
        self._apply_proxy_preview_state(input_path, settings, proxy, source_signature=source_signature)

    def run_generate_proxy_mesh(
        self,
        proxy_output_path: str = "",
        settings: ProxyMeshSettings | None = None,
    ) -> None:
        self._source_refresh_timer.stop()
        self._proxy_mesh_settings = settings or self.geometry_panel.proxy_settings()
        if settings is not None:
            self.geometry_panel.apply_proxy_settings(settings)
            self._schedule_operator_state_save()
        try:
            request = self._build_proxy_source_request(proxy_output_path=proxy_output_path)
        except ValueError as exc:
            self._report_error("Missing input", str(exc))
            return
        proxy = self._current_preview_proxy_for_export(request.input_path, self._proxy_mesh_settings)
        if proxy is not None:
            self._background_jobs.start_generated_proxy_mesh_export(request, proxy)
            return
        self._background_jobs.start_proxy_mesh_export(request, self._proxy_mesh_settings)

    def run_export_fracture_usda(self) -> None:
        self._source_refresh_timer.stop()
        if self._fracture_preview_dialog is not None:
            self._fracture_preview_settings = self._fracture_preview_dialog.settings()
            self.geometry_panel.apply_fracture_preview_settings(self._fracture_preview_settings)
            self._schedule_operator_state_save()
        try:
            plan = self._prepare_current_conversion_plan()
        except ValueError as exc:
            self._report_conversion_plan_error(exc)
            return
        settings = self._fracture_preview_settings.fracture
        export_request = FractureExportRequest.from_conversion_request(plan.request)
        export_request = replace(export_request, collision_settings=self._fracture_preview_settings.collision)
        cap_material_setting = self._current_fracture_cap_material_setting()
        if cap_material_setting.enabled:
            export_request = replace(export_request, cap_material_setting=cap_material_setting)
        self._background_jobs.start_fracture_export(
            export_request,
            settings,
        )

    def _current_fracture_cap_material_setting(self) -> FractureCapMaterialSetting:
        dialog = self._fracture_preview_dialog
        if dialog is None or not dialog.caps_material_override_enabled():
            return FractureCapMaterialSetting()
        value = dialog.caps_material_value()
        return FractureCapMaterialSetting(
            enabled=True,
            ue_asset_path=value.material_path or None,
            udim_mode=value.udim_mode,
            udim_id=value.udim_id,
        )

    def _proxy_preview_result_for_input(self, input_path: str) -> ProxyMeshResult | None:
        signature = proxy_source_signature(input_path)
        if (
            self._proxy_mesh_preview_input_path != input_path
            or signature is None
            or self._proxy_mesh_preview_signature != signature
        ):
            return None
        return self._proxy_mesh_preview_result

    def _proxy_source_scene_for_input(self, input_path: str) -> ViewportScene | None:
        signature = proxy_source_signature(input_path)
        if (
            self._proxy_source_preview_input_path != input_path
            or signature is None
            or self._proxy_source_preview_signature != signature
        ):
            return None
        return self._proxy_source_preview_scene

    def _current_preview_proxy_for_export(
        self,
        input_path: str,
        settings: ProxyMeshSettings,
    ) -> ProxyMeshResult | None:
        proxy = self._proxy_preview_result_for_input(input_path)
        if proxy is None or proxy.settings != settings:
            return None
        return proxy

    def _cache_proxy_preview_result(
        self, input_path: str, proxy: ProxyMeshResult, *, source_signature: tuple[Path, int, int] | None = None,
    ) -> None:
        signature = proxy_source_signature(input_path)
        if signature is None or (source_signature is not None and source_signature != signature):
            return
        self._proxy_mesh_preview_input_path = input_path
        self._proxy_mesh_preview_signature = signature
        self._proxy_mesh_preview_result = proxy

    def _apply_proxy_preview_state(
        self,
        input_path: str,
        settings: ProxyMeshSettings,
        proxy: ProxyMeshResult | None,
        *,
        source_signature: tuple[Path, int, int] | None = None,
    ) -> None:
        self._proxy_mesh_settings = settings
        self.geometry_panel.apply_proxy_settings(settings)
        if proxy is not None and proxy.settings == settings:
            self._cache_proxy_preview_result(input_path, proxy, source_signature=source_signature)
        else:
            self._proxy_mesh_preview_result = None
            self._proxy_mesh_preview_input_path = ""
        self._schedule_operator_state_save()

    def _handle_proxy_mesh_export_result(self, result) -> None:
        self._finish_status_activity("success", f"Wrote Proxy Mesh USDA to {result.output_path}")
        self._append_log(f"Proxy Mesh complete\nWrote Proxy Mesh USDA to {result.output_path}")
        if self._proxy_preview_dialog is not None:
            self._proxy_preview_dialog.set_export_complete(result.output_path)

    def _handle_fracture_export_result(self, result) -> None:
        output_count = len(result.outputs)
        output_lines = "\n".join(output.output_path for output in result.outputs)
        self._finish_status_activity("success", f"Wrote {output_count} Fracture USDA piece(s).")
        self._append_log(
            f"Fracture export complete\n"
            f"Pieces: {result.plan.actual_piece_count}\n"
            f"{output_lines}"
        )

    def _record_proxy_preview_error(self, message: str) -> None:
        self._append_log(f"Proxy Mesh preview error\n{message}")
        self._append_runtime_log("ERROR Proxy Mesh preview failed", message)

    def _build_proxy_source_request(self, *, proxy_output_path: str = "") -> ProxyMeshSourceRequest:
        mode = self._operator_state.conversion_mode
        return prepare_proxy_mesh_source_request(
            input_path=self.source_input.text(),
            output_path=self.output_input.text().strip(),
            proxy_output_path=proxy_output_path,
            output_mode=OutputMode.SELF_CONTAINED,
            cpu_profile=self._operator_state.cpu_profile,
            conversion_mode=ConversionMode.SKELETAL_ASSEMBLY if mode == ConversionMode.PVE_GROWTH else mode,
            fbx_cache_max_bytes=self._fbx_cache_max_bytes(),
            fbx_cache_max_age_seconds=self._fbx_cache_max_age_seconds(),
        )

    def _build_fracture_preview_request(self) -> FracturePreviewSourceRequest:
        return prepare_fracture_preview_source_request(
            input_path=self.source_input.text(),
            output_path=self.output_input.text().strip(),
            cpu_profile=self._operator_state.cpu_profile,
        )

    def cancel_conversion(self) -> None:
        self._background_jobs.cancel_conversion()

    def _current_cleanup_policy(self) -> CleanupPolicy:
        return CleanupPolicy.PRESERVE_FOR_DEBUGGING if self._operator_state.preserve_temp_files else CleanupPolicy.EPHEMERAL

    def _set_conversion_running(self, active: bool) -> None:
        self._conversion_running = active
        self._update_action_state()

    def _set_wind_refresh_running(self, active: bool) -> None:
        self._wind_refresh_running = active
        self._update_action_state()

    def _set_wind_json_running(self, active: bool) -> None:
        self._wind_json_running = active
        self._update_action_state()

    def _clear_pending_generate_after_refresh(self) -> None:
        self._pending_generate_after_refresh = False

    def _clear_pending_wind_preview_after_refresh(self) -> None:
        self._pending_wind_preview_after_refresh = False

    def _handle_wind_data_loaded(self, dynamic_wind, *, used_retry: bool) -> None:
        restored = restore_wind_data(
            self._operator_snapshot.wind_preview_session, self.source_input.text().strip(), dynamic_wind
        )
        if restored is not dynamic_wind:
            self.wind_panel.set_persisted_settings(wind_group_records(restored.simulation_groups))
        dynamic_wind = restored
        self._current_dynamic_wind = dynamic_wind
        self.wind_panel.rebuild(dynamic_wind)
        self.program_status_card.wind_structure_warning.setText("\n".join(dynamic_wind.warnings))
        self.program_status_card.wind_structure_warning.setVisible(
            bool(dynamic_wind.warnings) and self._operator_state.wind_profile == FORCE_BASED
        )
        self._finish_status_activity("success", f"Loaded {len(dynamic_wind.simulation_groups)} wind groups.")
        summary = format_wind_group_summary(dynamic_wind)
        if used_retry:
            summary = f"{summary}\n\nBackground worker failed once and succeeded on retry."
        self._set_log(summary)
        self._refresh_state_cards()
        self._update_action_state()
        self._schedule_operator_state_save()
        if self._pending_generate_after_refresh:
            self._pending_generate_after_refresh = False
            self.run_generate_wind_json()
        if self._pending_wind_preview_after_refresh:
            self._pending_wind_preview_after_refresh = False
            self.open_wind_preview_dialog()

    def _handle_wind_json_result(self, result) -> None:
        self._finish_status_activity("success", f"Wrote Dynamic Wind JSON to {result.output_path}")
        self._set_log(format_wind_json_result(result))
        self._append_log(f"Wind JSON complete\nWrote Dynamic Wind JSON to {result.output_path}")

    def _handle_wind_preview_loading(self, message: str) -> None:
        if self._wind_preview_dialog is not None:
            self._wind_preview_dialog.set_loading(message)

    def _handle_wind_preview_result(self, result) -> None:
        if isinstance(result, ExternalSkeletonChoicesResult):
            dialog = self._wind_preview_dialog
            if dialog is None:
                return
            load_request = dialog.set_external_skeleton_choices(result)
            if load_request is not None:
                self._background_jobs.start_wind_preview(load_request)
            else:
                self._finish_status_activity("success", f"Wind Preview found {len(result.choices)} skeleton(s).")
            return
        dialog = self._wind_preview_dialog
        if dialog is not None and not dialog.isVisible():
            self._finish_status_activity("success", f"Wind Preview ready: {len(result.groups)} group(s).")
            return
        if dialog is None:
            dialog = WindPreviewDialog(
                parent=None,
                external_preview_requested=self._background_jobs.start_wind_preview,
                profile=self._operator_state.wind_profile,
                initial_wind_data=self._wind_export_data(),
                root_name=Path(self.output_input.text()).stem if self.output_input.text().strip() else None,
                wind_session_snapshot=self._operator_snapshot.wind_preview_session,
                wind_session_changed=self._save_wind_preview_session,
            )
            configure_preview_dialog(dialog, owner=self, stylesheet=self.styleSheet())
            self._attach_preview_viewport_trace(dialog.viewport, job="wind_preview")
            self._wind_preview_dialog = dialog
        try:
            dialog.set_preview(result)
        except Exception as exc:
            detail = traceback.format_exc()
            message = f"Wind Preview viewport failed: {exc}"
            self._trace("viewport.error", job="wind_preview", message=message, data={"traceback": detail})
            dialog.set_error(message)
            self._report_error("Wind Preview failed", message, status="Wind Preview failed.")
            return
        self._finish_status_activity("success", f"Wind Preview ready: {len(result.groups)} group(s).")
        self._trace(
            "scene.ready",
            job="wind_preview",
            message="Wind Preview scene ready",
            data={
                "group_count": len(result.groups),
                "batch_count": len(result.viewport_scene.mesh_batches),
                "draw_call_count": len(result.viewport_scene.draw_calls),
                "bone_segment_count": len(result.viewport_scene.bone_segments),
                "logical_triangles": result.viewport_scene.stats.logical_triangles,
                "instance_count": result.viewport_scene.stats.instance_count,
            },
        )
        focus_preview_dialog(dialog)

    def _save_wind_preview_session(self, session: dict[str, object]) -> None:
        current = self._wind_export_data()
        if current is not None:
            data = restore_wind_data(session, self.source_input.text().strip(), current)
            if data != current:
                records = wind_group_records(data.simulation_groups)
                self._current_dynamic_wind = data
                self.wind_panel.set_persisted_settings(records)
                self.wind_panel.rebuild(data)
                self._operator_snapshot = replace(self._operator_snapshot, wind_group_settings=records)
        self._operator_snapshot = replace(self._operator_snapshot, wind_preview_session=dict(session))
        try:
            self._deps.save_gui_settings(self._operator_settings_path, self._operator_snapshot)
        except OSError as exc:
            self._trace(
                "settings.warning",
                job="wind_preview",
                message="Wind Preview session autosave failed",
                data={"settings_path": str(self._operator_settings_path), "error": str(exc)},
            )
            self._finish_status_activity("error", "Wind Preview opened. Session autosave failed.")

    def _handle_wind_preview_error_message(self, message: str) -> None:
        self._trace("scene.error", job="wind_preview", message=message)
        if self._wind_preview_dialog is not None:
            self._wind_preview_dialog.set_error(message)

    def toggle_maximized(self) -> None:
        if self.isMaximized():
            self.showNormal()
            if self._restore_geometry.width() > 0 and self._restore_geometry.height() > 0:
                self.setGeometry(self._restore_geometry)
        else:
            current_geometry = self.geometry()
            if current_geometry.width() > 0 and current_geometry.height() > 0:
                self._restore_geometry = QRect(current_geometry)
            self.showMaximized()
        self._update_window_shape()
        self._apply_native_corner_preference()

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        self._connect_screen_scale_updates()
        self._refresh_runtime_scale_for_current_screen()
        self._apply_native_corner_preference()
        self._sync_help_overlay_geometry()
        self._position_help_callout()
        QTimer.singleShot(0, self._refresh_layout_after_show)

    def changeEvent(self, event) -> None:  # type: ignore[override]
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._update_window_shape()

    def moveEvent(self, event) -> None:  # type: ignore[override]
        super().moveEvent(event)
        if not self.isMaximized():
            self._restore_geometry = QRect(self.geometry())

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if not self.isMaximized():
            self._restore_geometry = QRect(self.geometry())
        self._update_panel_metrics()
        self._sync_help_overlay_geometry()
        self._apply_help_prompt_state()
        self.panel.update()
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        full_rect = QRectF(self.rect())
        border_rect = full_rect.adjusted(0.5, 0.5, -0.5, -0.5)
        expanded = self.isMaximized() or self.isFullScreen()
        if not expanded:
            path = QPainterPath()
            path.addRoundedRect(full_rect, self._theme.radii["window"], self._theme.radii["window"])
            painter.setClipPath(path)
        _draw_cover_pixmap(painter, self.rect(), self._assets.background)
        if not expanded:
            painter.setClipping(False)
            border_color = QColor(str(self._theme.glass["border_color"]))
            border_color.setAlphaF(border_color.alphaF() * float(self._theme.glass.get("border_opacity", 0.45)))
            pen = QPen(border_color)
            pen.setWidthF(float(self._theme.border_widths.get("panel", 1)))
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(border_rect, self._theme.radii["window"], self._theme.radii["window"])

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if not self.isMaximized():
            self._update_cursor_for_position(event.position().toPoint())
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton and not self.isMaximized():
            edges = self._hit_test_edges(event.position().toPoint())
            if edges != Qt.Edge(0) and self.windowHandle() is not None:
                self._active_resize_edges = edges
                self.windowHandle().startSystemResize(edges)
                event.accept()
                return
        super().mousePressEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        if not self.isMaximized():
            self.unsetCursor()
        super().leaveEvent(event)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self._source_refresh_timer.stop()
        self._settings_save_timer.stop()
        if self._fracture_preview_dialog is not None:
            self._fracture_preview_dialog.close()
        if self._proxy_preview_dialog is not None:
            self._proxy_preview_dialog.close()
        if self._part_preview_dialog is not None:
            self._part_preview_dialog.close()
        if self._wind_preview_dialog is not None:
            self._wind_preview_dialog.close()
        self._save_operator_state()
        self._background_jobs.shutdown()
        self._save_ui_shell_state()
        super().closeEvent(event)

    def _save_ui_shell_state(self) -> None:
        geometry = self.normalGeometry() if self.isMaximized() else self.geometry()
        save_ui_shell_state(
            UiShellState(
                x=geometry.x(),
                y=geometry.y(),
                width=geometry.width(),
                height=geometry.height(),
                is_maximized=self.isMaximized(),
                theme_name=self._design_theme.name,
                help_prompt_dismissed=self._state.help_prompt_dismissed,
                help_prompt_build_signature=self._build_signature,
                active_tab_name=self.tabs.tabText(self.tabs.currentIndex()),
            ),
            self._state_path,
        )

    def _hit_test_edges(self, position: QPoint):
        margin = self.EDGE_RESIZE_MARGIN
        rect = self.rect()
        edges = Qt.Edge(0)
        if position.x() <= margin:
            edges |= Qt.Edge.LeftEdge
        elif position.x() >= rect.width() - margin:
            edges |= Qt.Edge.RightEdge
        if position.y() <= margin:
            edges |= Qt.Edge.TopEdge
        elif position.y() >= rect.height() - margin:
            edges |= Qt.Edge.BottomEdge
        return edges

    def _update_cursor_for_position(self, position: QPoint) -> None:
        edges = self._hit_test_edges(position)
        if edges in {Qt.Edge.LeftEdge, Qt.Edge.RightEdge}:
            self.setCursor(QCursor(Qt.CursorShape.SizeHorCursor))
        elif edges in {Qt.Edge.TopEdge, Qt.Edge.BottomEdge}:
            self.setCursor(QCursor(Qt.CursorShape.SizeVerCursor))
        elif edges in {Qt.Edge.LeftEdge | Qt.Edge.TopEdge, Qt.Edge.RightEdge | Qt.Edge.BottomEdge}:
            self.setCursor(QCursor(Qt.CursorShape.SizeFDiagCursor))
        elif edges in {Qt.Edge.RightEdge | Qt.Edge.TopEdge, Qt.Edge.LeftEdge | Qt.Edge.BottomEdge}:
            self.setCursor(QCursor(Qt.CursorShape.SizeBDiagCursor))
        else:
            self.unsetCursor()

    def _update_window_shape(self) -> None:
        expanded = self.isMaximized() or self.isFullScreen()
        # QWidget.maximized is read-only; chrome state needs its own property.
        self.title_bar.setProperty("windowExpanded", expanded)
        self._apply_title_bar_style(expanded)
        self.title_bar.style().unpolish(self.title_bar)
        self.title_bar.style().polish(self.title_bar)
        self.update()

    def _update_panel_metrics(self) -> None:
        horizontal_padding = int(self._theme.spacing["outer_margin"]) * 2
        available_width = max(0, self.width() - horizontal_padding)
        minimum_width = int(self._theme.layout.get("panel_min_width", 860))
        preferred_width = int(self._theme.layout.get("panel_preferred_width", 1000))
        maximum_width = int(self._theme.layout.get("panel_max_width", 1180))
        target_width = min(preferred_width, maximum_width, available_width)
        if available_width >= minimum_width:
            target_width = max(minimum_width, target_width)
        else:
            target_width = available_width
        if target_width > 0:
            self.panel.setFixedWidth(target_width)

    def _apply_title_bar_style(self, expanded: bool) -> None:
        radius = 0 if expanded else self._theme.radii["window"]
        self.title_bar.setStyleSheet(
            "\n".join(
                (
                    "QFrame#TitleBar {",
                    f"  background: {self._theme.chrome['titlebar_fill']};",
                    f"  border-top-left-radius: {radius}px;",
                    f"  border-top-right-radius: {radius}px;",
                    "  border-bottom-left-radius: 0px;",
                    "  border-bottom-right-radius: 0px;",
                    f"  min-height: {self._theme.control_heights['titlebar']}px;",
                    "}",
                )
            )
        )

    def _apply_native_corner_preference(self) -> None:
        if os.name != "nt":
            return
        window_handle = self.windowHandle()
        if window_handle is None:
            return
        try:
            from ctypes import WinDLL, byref, c_int, c_void_p, sizeof

            hwnd = int(window_handle.winId())
            dwmapi = WinDLL("dwmapi", use_last_error=True)
            preference = c_int(self._DWMWCP_DONOTROUND)
            result = dwmapi.DwmSetWindowAttribute(
                c_void_p(hwnd),
                self._DWMWA_WINDOW_CORNER_PREFERENCE,
                byref(preference),
                sizeof(preference),
            )
            if result == 0:
                self._native_corner_preference_applied = True
        except Exception:
            return

    def _panel_background_slice(self, panel_geometry: QRect) -> QPixmap | None:
        if self._assets.panel_blur.isNull():
            return None
        clipped = panel_geometry.intersected(self.rect())
        if clipped.isEmpty() or self.width() <= 0 or self.height() <= 0:
            return None
        blur_window_source = self._scaled_source_rect_for_blur(self._current_background_source_rect())
        scale_x = blur_window_source.width() / max(1, self.width())
        scale_y = blur_window_source.height() / max(1, self.height())
        left = blur_window_source.left() + int(round(clipped.left() * scale_x))
        top = blur_window_source.top() + int(round(clipped.top() * scale_y))
        width = max(1, int(round(clipped.width() * scale_x)))
        height = max(1, int(round(clipped.height() * scale_y)))
        right = min(self._assets.panel_blur.width(), left + width)
        bottom = min(self._assets.panel_blur.height(), top + height)
        source = QRect(left, top, max(1, right - left), max(1, bottom - top))
        return self._assets.panel_blur.copy(source).scaled(
            panel_geometry.size(),
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def _current_background_source_rect(self) -> QRect:
        return QRect(
            *compute_cover_source_rect(
                self._assets.background.width(),
                self._assets.background.height(),
                self.width(),
                self.height(),
            )
        )

    def _scaled_source_rect_for_blur(self, source_rect: QRect) -> QRect:
        if self._assets.panel_blur.isNull():
            return QRect(0, 0, 1, 1)
        if self._assets.background.isNull():
            return QRect(
                0,
                0,
                max(1, self._assets.panel_blur.width()),
                max(1, self._assets.panel_blur.height()),
            )
        scale_x = self._assets.panel_blur.width() / max(1, self._assets.background.width())
        scale_y = self._assets.panel_blur.height() / max(1, self._assets.background.height())
        left = max(0, int(round(source_rect.left() * scale_x)))
        top = max(0, int(round(source_rect.top() * scale_y)))
        width = max(1, int(round(source_rect.width() * scale_x)))
        height = max(1, int(round(source_rect.height() * scale_y)))
        right = min(self._assets.panel_blur.width(), left + width)
        bottom = min(self._assets.panel_blur.height(), top + height)
        return QRect(left, top, max(1, right - left), max(1, bottom - top))


def _draw_cover_pixmap(painter: QPainter, target_rect: QRect, pixmap: QPixmap) -> None:
    if pixmap.isNull():
        painter.fillRect(target_rect, QColor("#2C3421"))
        return
    source_rect = compute_cover_source_rect(
        pixmap.width(),
        pixmap.height(),
        target_rect.width(),
        target_rect.height(),
    )
    painter.drawPixmap(target_rect, pixmap, QRect(*source_rect))

