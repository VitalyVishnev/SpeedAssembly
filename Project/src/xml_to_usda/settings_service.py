"""Typed GUI settings persistence.

Layer: application/infrastructure boundary.

The current GUI persists one typed settings snapshot with one canonical schema.
Older payload shapes are rejected instead of migrated.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .atomic_file import write_text_atomic
from .fracture_collision import FractureCollisionMode, FractureCollisionSettings
from .fracture_preview_service import FracturePreviewSettings
from .fracture_service import FractureSettings
from .models import (
    ConversionMode,
    CpuProfile,
    FbxMaterialMode,
    MaterialPolicy,
    PrototypeSourceMode,
    ScatteredRigMode,
    SkinningQuality,
    UdimMode,
)
from .proxy_collision import ProxyCollisionMode, ProxyCollisionSettings
from .proxy_mesh_service import (
    MAX_PROXY_DENSITY_RESOLUTION,
    PROXY_METHOD_DENSITY_FIELD,
    PROXY_METHOD_TRIANGLE_CLOUD,
    ProxyMeshSettings,
)
from .wind_profiles import FORCE_BASED, ForceWindSettings, parse_force_settings, wind_profile


GUI_SETTINGS_SCHEMA_VERSION = 1
FACTORY_DEFAULT_PRESET_NAME = "Factory Defaults"


@dataclass(frozen=True)
class BaseMaterialSettingRecord:
    source_id: int
    source_name: str = ""
    ue_asset_path: str = ""
    udim_mode: UdimMode = UdimMode.OFF
    udim_id: int = 1001


@dataclass(frozen=True)
class FbxMaterialSlotSettingRecord:
    slot_name: str
    ue_asset_path: str = ""
    udim_mode: UdimMode = UdimMode.OFF
    udim_id: int = 1001


@dataclass(frozen=True)
class PartSourceSettingRecord:
    source_name: str = ""
    source_key: str = ""
    source_mode: PrototypeSourceMode = PrototypeSourceMode.XML_MESH
    unreal_asset_path: str = ""
    fbx_path: str = ""
    fbx_material_mode: FbxMaterialMode = FbxMaterialMode.VERTEX_COLOR_SPLIT
    single_material_path: str = ""
    single_material_udim_mode: UdimMode = UdimMode.OFF
    single_material_udim_id: int = 1001
    black_material_path: str = ""
    black_material_udim_mode: UdimMode = UdimMode.OFF
    black_material_udim_id: int = 1001
    white_material_path: str = ""
    white_material_udim_mode: UdimMode = UdimMode.OFF
    white_material_udim_id: int = 1001
    fbx_material_slot_overrides: tuple[FbxMaterialSlotSettingRecord, ...] = ()
    simplification_percent: int = 100


@dataclass(frozen=True)
class WindGroupSettingRecord:
    force: ForceWindSettings = field(default_factory=ForceWindSettings)
    is_trunk_group: bool = False
    use_dual_influence: bool = True
    influence: float = 1.0
    min_influence: float = 0.5
    max_influence: float = 1.0
    shift_top: float = 0.5


@dataclass(frozen=True)
class GuiPresetRecord:
    name: str
    cpu_profile: CpuProfile = CpuProfile.BALANCED
    preserve_temp_files: bool = False
    conversion_mode: ConversionMode = ConversionMode.SKELETAL_ASSEMBLY
    material_policy: MaterialPolicy = MaterialPolicy.SOURCE_MATERIALS
    bark_material_path: str = ""
    leaves_material_path: str = ""
    single_material_path: str = ""
    gust_attenuation: float = 0.0
    is_ground_cover: bool = False
    wind_profile: str = FORCE_BASED
    wind_group_settings: dict[str, WindGroupSettingRecord] = field(default_factory=dict)
    base_material_settings: tuple[BaseMaterialSettingRecord, ...] = ()
    part_mesh_settings: tuple[PartSourceSettingRecord, ...] = ()


@dataclass(frozen=True)
class GuiSettingsSnapshot:
    last_input_path: str = ""
    last_output_path: str = ""
    last_output_input_path: str = ""
    cpu_profile: CpuProfile = CpuProfile.BALANCED
    preserve_temp_files: bool = False
    conversion_mode: ConversionMode = ConversionMode.SKELETAL_ASSEMBLY
    material_policy: MaterialPolicy = MaterialPolicy.SOURCE_MATERIALS
    bark_material_path: str = ""
    leaves_material_path: str = ""
    single_material_path: str = ""
    gust_attenuation: float = 0.0
    is_ground_cover: bool = False
    skinning_quality: SkinningQuality = SkinningQuality.ONE_WEIGHT
    scattered_rig_mode: ScatteredRigMode = ScatteredRigMode.PER_CLUSTER_SKINNED
    orient_scattered_bones_from_instances: bool = False
    wind_profile: str = FORCE_BASED
    wind_group_settings: dict[str, WindGroupSettingRecord] = field(default_factory=dict)
    base_material_settings: tuple[BaseMaterialSettingRecord, ...] = ()
    part_mesh_settings: tuple[PartSourceSettingRecord, ...] = ()
    proxy_mesh_settings: ProxyMeshSettings = field(default_factory=ProxyMeshSettings)
    fracture_preview_settings: FracturePreviewSettings = field(default_factory=FracturePreviewSettings)
    fbx_cache_max_size_gb: int = 20
    fbx_cache_max_age_days: int = 14
    debug_trace_enabled: bool = False
    active_preset_name: str = FACTORY_DEFAULT_PRESET_NAME
    presets: dict[str, GuiPresetRecord] = field(default_factory=dict)
    wind_preview_session: dict[str, object] = field(default_factory=dict)


def resolve_input_settings_key(input_path: str) -> str:
    """Return the normalized per-input key used for persisted GUI state."""
    return str(Path(input_path).expanduser().resolve())


def load_gui_settings(settings_path: str | Path) -> GuiSettingsSnapshot:
    """Load GUI settings using the current canonical payload shape."""
    path = Path(settings_path)
    if not path.exists():
        return GuiSettingsSnapshot()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return GuiSettingsSnapshot()
    if not isinstance(payload, dict):
        return GuiSettingsSnapshot()
    _require_schema_version(payload, context="GUI settings")

    presets = _parse_presets(payload.get("presets"))
    active_preset_name = _coerce_preset_name(payload.get("active_preset_name"), FACTORY_DEFAULT_PRESET_NAME)
    if active_preset_name != FACTORY_DEFAULT_PRESET_NAME and active_preset_name not in presets:
        active_preset_name = FACTORY_DEFAULT_PRESET_NAME

    wind_group_settings = _parse_wind_group_settings(payload.get("wind_group_settings"))
    base_material_settings = _parse_base_material_settings(payload.get("base_material_settings"))
    part_mesh_settings = _parse_part_mesh_settings(payload.get("part_mesh_settings"))
    proxy_mesh_settings = _parse_proxy_mesh_settings(payload.get("proxy_mesh_settings"))
    fracture_preview_settings = _parse_fracture_preview_settings(payload.get("fracture_preview_settings"))

    return GuiSettingsSnapshot(
        last_input_path=str(payload.get("last_input_path", "")),
        last_output_path=str(payload.get("last_output_path", "")),
        last_output_input_path=str(payload.get("last_output_input_path", "")),
        cpu_profile=_parse_cpu_profile(payload.get("cpu_profile")),
        preserve_temp_files=bool(payload.get("preserve_temp_files", False)),
        conversion_mode=_parse_conversion_mode(payload.get("conversion_mode")),
        material_policy=_parse_gui_material_policy(payload.get("material_policy", MaterialPolicy.SOURCE_MATERIALS.value)),
        bark_material_path=str(payload.get("bark_material_path", "")),
        leaves_material_path=str(payload.get("leaves_material_path", "")),
        single_material_path=str(payload.get("single_material_path", "")),
        gust_attenuation=_coerce_float(payload.get("gust_attenuation", 0.0), 0.0),
        is_ground_cover=bool(payload.get("is_ground_cover", False)),
        skinning_quality=_parse_skinning_quality(payload),
        scattered_rig_mode=_parse_scattered_rig_mode(payload.get("scattered_rig_mode")),
        orient_scattered_bones_from_instances=bool(
            payload.get("orient_scattered_bones_from_instances", False)
        ),
        wind_profile=wind_profile(payload.get("wind_profile", FORCE_BASED)),
        wind_group_settings=wind_group_settings,
        base_material_settings=base_material_settings,
        part_mesh_settings=part_mesh_settings,
        proxy_mesh_settings=proxy_mesh_settings,
        fracture_preview_settings=fracture_preview_settings,
        fbx_cache_max_size_gb=_coerce_positive_int(payload.get("fbx_cache_max_size_gb"), 20),
        fbx_cache_max_age_days=_coerce_positive_int(payload.get("fbx_cache_max_age_days"), 14),
        debug_trace_enabled=bool(payload.get("debug_trace_enabled", False)),
        active_preset_name=active_preset_name,
        presets=presets,
        wind_preview_session=_parse_wind_preview_session(payload.get("wind_preview_session")),
    )


def save_gui_settings(settings_path: str | Path, snapshot: GuiSettingsSnapshot) -> None:
    """Write the current canonical GUI settings payload."""
    path = Path(settings_path)

    payload: dict[str, object] = {
        "schema_version": GUI_SETTINGS_SCHEMA_VERSION,
        "last_input_path": snapshot.last_input_path,
        "last_output_path": snapshot.last_output_path,
        "last_output_input_path": snapshot.last_output_input_path,
        "conversion_mode": ConversionMode.parse(snapshot.conversion_mode).value,
        "material_policy": snapshot.material_policy.value,
        "bark_material_path": snapshot.bark_material_path,
        "leaves_material_path": snapshot.leaves_material_path,
        "single_material_path": snapshot.single_material_path,
        "gust_attenuation": round(float(snapshot.gust_attenuation), 4),
        "is_ground_cover": bool(snapshot.is_ground_cover),
        "skinning_quality": int(SkinningQuality.parse(snapshot.skinning_quality)),
        "scattered_rig_mode": ScatteredRigMode.parse(snapshot.scattered_rig_mode).value,
        "orient_scattered_bones_from_instances": bool(
            snapshot.orient_scattered_bones_from_instances
        ),
        "wind_profile": snapshot.wind_profile,
        "wind_group_settings": _serialize_wind_group_settings(snapshot.wind_group_settings),
        "base_material_settings": _serialize_base_material_settings(snapshot.base_material_settings),
        "part_mesh_settings": _serialize_part_mesh_settings(snapshot.part_mesh_settings),
        "proxy_mesh_settings": _serialize_proxy_mesh_settings(snapshot.proxy_mesh_settings),
        "fracture_preview_settings": _serialize_fracture_preview_settings(snapshot.fracture_preview_settings),
        "fbx_cache_max_size_gb": _coerce_positive_int(snapshot.fbx_cache_max_size_gb, 20),
        "fbx_cache_max_age_days": _coerce_positive_int(snapshot.fbx_cache_max_age_days, 14),
        "debug_trace_enabled": bool(snapshot.debug_trace_enabled),
    }
    if snapshot.cpu_profile != CpuProfile.BALANCED:
        payload["cpu_profile"] = snapshot.cpu_profile.value
    if snapshot.preserve_temp_files:
        payload["preserve_temp_files"] = True
    payload["active_preset_name"] = _coerce_preset_name(snapshot.active_preset_name, FACTORY_DEFAULT_PRESET_NAME)
    if snapshot.presets:
        payload["presets"] = _serialize_presets(snapshot.presets)
    if snapshot.wind_preview_session:
        payload["wind_preview_session"] = _serialize_wind_preview_session(snapshot.wind_preview_session)
    write_text_atomic(path, json.dumps(payload, indent=2))


def factory_default_preset() -> GuiPresetRecord:
    """Return the built-in preset that is always available in the selector."""
    return GuiPresetRecord(name=FACTORY_DEFAULT_PRESET_NAME)


def sorted_gui_presets(snapshot: GuiSettingsSnapshot) -> tuple[GuiPresetRecord, ...]:
    """Return factory defaults followed by user presets in deterministic order."""
    user_presets = sorted(snapshot.presets.values(), key=lambda preset: preset.name.casefold())
    return (factory_default_preset(), *user_presets)


def save_gui_preset(preset_path: str | Path, preset: GuiPresetRecord) -> None:
    """Write one preset to a portable JSON file."""
    path = Path(preset_path)
    payload = _serialize_preset(preset)
    payload["name"] = preset.name
    write_text_atomic(path, json.dumps(payload, indent=2))


def load_gui_preset(preset_path: str | Path) -> GuiPresetRecord:
    """Load one preset from a portable JSON file."""
    path = Path(preset_path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Preset file is not readable JSON: {path}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Preset file must contain one JSON object.")
    _require_schema_version(payload, context="preset")
    name = _coerce_preset_name(payload.get("name"), path.stem)
    if name == FACTORY_DEFAULT_PRESET_NAME:
        raise ValueError("Imported preset must use a user preset name.")
    return _parse_preset(name, payload)


def _parse_cpu_profile(raw_value) -> CpuProfile:
    try:
        return CpuProfile(str(raw_value))
    except (TypeError, ValueError):
        return CpuProfile.BALANCED


def _parse_conversion_mode(raw_value) -> ConversionMode:
    try:
        return ConversionMode.parse(raw_value)
    except ValueError:
        return ConversionMode.SKELETAL_ASSEMBLY


def _parse_skinning_quality(payload: dict[str, object]) -> SkinningQuality:
    try:
        if "skinning_quality" in payload:
            return SkinningQuality.parse(payload["skinning_quality"])
        if not bool(payload.get("dual_skinning", True)):
            return SkinningQuality.ONE_WEIGHT
        return {
            "inherited_three": SkinningQuality.THREE_WEIGHTS,
            "inherited_four": SkinningQuality.FOUR_WEIGHTS,
        }.get(str(payload.get("attachment_skinning_mode", "")), SkinningQuality.TWO_WEIGHTS)
    except (TypeError, ValueError):
        return SkinningQuality.ONE_WEIGHT


def _parse_scattered_rig_mode(raw_value) -> ScatteredRigMode:
    try:
        return ScatteredRigMode.parse(raw_value)
    except (TypeError, ValueError):
        return ScatteredRigMode.PER_CLUSTER_SKINNED


def _parse_gui_material_policy(raw_value) -> MaterialPolicy:
    try:
        return MaterialPolicy.parse(raw_value)
    except ValueError:
        return MaterialPolicy.SOURCE_MATERIALS


def _parse_fbx_material_mode(raw_value) -> FbxMaterialMode:
    try:
        return FbxMaterialMode(str(raw_value))
    except (TypeError, ValueError):
        return FbxMaterialMode.VERTEX_COLOR_SPLIT


def _parse_prototype_source_mode(raw_value) -> PrototypeSourceMode:
    try:
        return PrototypeSourceMode(str(raw_value))
    except (TypeError, ValueError):
        return PrototypeSourceMode.XML_MESH


def _parse_udim_mode(raw_value) -> UdimMode:
    try:
        return UdimMode.parse(raw_value)
    except (TypeError, ValueError):
        return UdimMode.OFF


def _parse_udim_id(raw_value) -> int:
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        return 1001
    return value if value >= 1001 else 1001


def _parse_simplification_percent(raw_value) -> int:
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        return 100
    return max(0, min(100, value))


def _coerce_bounded_int(raw_value, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, value))


def _coerce_float(raw_value, default: float) -> float:
    try:
        return float(raw_value)
    except (TypeError, ValueError):
        return default


def _coerce_positive_int(raw_value, default: int) -> int:
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        return default
    return value if value > 0 else default


def _parse_wind_group_settings(raw_value) -> dict[str, WindGroupSettingRecord]:
    if not isinstance(raw_value, dict):
        return {}
    settings: dict[str, WindGroupSettingRecord] = {}
    for key, value in raw_value.items():
        if not isinstance(value, dict):
            continue
        settings[str(key)] = WindGroupSettingRecord(
            force=parse_force_settings(value.get("force", {"is_trunk_group": str(key) == "0"})),
            is_trunk_group=_coerce_bool(value.get("is_trunk_group"), False),
            use_dual_influence=_coerce_bool(value.get("use_dual_influence"), True),
            influence=_coerce_float(value.get("influence", 1.0), 1.0),
            min_influence=_coerce_float(value.get("min_influence", 0.5), 0.5),
            max_influence=_coerce_float(value.get("max_influence", 1.0), 1.0),
            shift_top=_coerce_float(value.get("shift_top", 0.5), 0.5),
        )
    return settings


def _parse_wind_preview_session(raw_value) -> dict[str, object]:
    if not isinstance(raw_value, dict):
        return {}
    try:
        safe_payload = json.loads(json.dumps(raw_value))
    except (TypeError, ValueError):
        return {}
    return safe_payload if isinstance(safe_payload, dict) else {}


def _parse_base_material_settings(raw_value) -> tuple[BaseMaterialSettingRecord, ...]:
    if not isinstance(raw_value, list):
        return ()
    records: list[BaseMaterialSettingRecord] = []
    for record in raw_value:
        if not isinstance(record, dict):
            continue
        try:
            source_id = int(record.get("source_id"))
        except (TypeError, ValueError):
            continue
        records.append(
            BaseMaterialSettingRecord(
                source_id=source_id,
                source_name=str(record.get("source_name", "")),
                ue_asset_path=str(record.get("ue_asset_path", "")),
                udim_mode=_parse_udim_mode(record.get("udim_mode")),
                udim_id=_parse_udim_id(record.get("udim_id")),
            )
        )
    return tuple(records)


def _parse_presets(raw_value) -> dict[str, GuiPresetRecord]:
    if not isinstance(raw_value, dict):
        return {}
    presets: dict[str, GuiPresetRecord] = {}
    for raw_name, raw_preset in raw_value.items():
        name = _coerce_preset_name(raw_name, "")
        if not name or name == FACTORY_DEFAULT_PRESET_NAME or not isinstance(raw_preset, dict):
            continue
        presets[name] = _parse_preset(name, raw_preset)
    return presets


def _parse_part_mesh_settings(raw_value) -> tuple[PartSourceSettingRecord, ...]:
    if not isinstance(raw_value, list):
        return ()
    records: list[PartSourceSettingRecord] = []
    for record in raw_value:
        if not isinstance(record, dict):
            continue
        source_name = str(record.get("source_name", ""))
        source_key = str(record.get("source_key", ""))
        if not source_name and not source_key:
            continue
        records.append(
            PartSourceSettingRecord(
                source_name=source_name,
                source_key=source_key,
                source_mode=_parse_prototype_source_mode(record.get("source_mode")),
                unreal_asset_path=str(record.get("unreal_asset_path", "")),
                fbx_path=str(record.get("fbx_path", "")),
                fbx_material_mode=_parse_fbx_material_mode(record.get("fbx_material_mode")),
                single_material_path=str(record.get("single_material_path", "")),
                single_material_udim_mode=_parse_udim_mode(record.get("single_material_udim_mode")),
                single_material_udim_id=_parse_udim_id(record.get("single_material_udim_id")),
                black_material_path=str(record.get("black_material_path", "")),
                black_material_udim_mode=_parse_udim_mode(record.get("black_material_udim_mode")),
                black_material_udim_id=_parse_udim_id(record.get("black_material_udim_id")),
                white_material_path=str(record.get("white_material_path", "")),
                white_material_udim_mode=_parse_udim_mode(record.get("white_material_udim_mode")),
                white_material_udim_id=_parse_udim_id(record.get("white_material_udim_id")),
                fbx_material_slot_overrides=_parse_fbx_material_slot_overrides(
                    record.get("fbx_material_slot_overrides")
                ),
                simplification_percent=_parse_simplification_percent(record.get("simplification_percent")),
            )
        )
    return tuple(records)


def _parse_proxy_mesh_settings(raw_value) -> ProxyMeshSettings:
    if not isinstance(raw_value, dict):
        return ProxyMeshSettings()
    defaults = ProxyMeshSettings()
    method = str(raw_value.get("method", defaults.method))
    if method not in {PROXY_METHOD_DENSITY_FIELD, PROXY_METHOD_TRIANGLE_CLOUD}:
        method = defaults.method
    base_mesh_priority = _coerce_float(raw_value.get("base_mesh_priority"), defaults.base_mesh_priority)
    branch_prune_aggression = _coerce_float(
        raw_value.get("branch_prune_aggression"),
        defaults.branch_prune_aggression,
    )
    density_resolution = _coerce_positive_int(raw_value.get("density_resolution"), defaults.density_resolution)
    collision_payload = raw_value.get("collision")
    collision = defaults.collision
    if isinstance(collision_payload, dict):
        try:
            collision_mode = ProxyCollisionMode(str(collision_payload.get("mode", collision.mode.value)))
        except ValueError:
            collision_mode = collision.mode
        collision = ProxyCollisionSettings(
            enabled=_coerce_bool(collision_payload.get("enabled"), collision.enabled),
            mode=collision_mode,
            height_multiplier=max(
                0.0,
                min(1.0, _coerce_float(collision_payload.get("height_multiplier"), collision.height_multiplier)),
            ),
            width_multiplier=max(
                0.0,
                min(10.0, _coerce_float(collision_payload.get("width_multiplier"), collision.width_multiplier)),
            ),
            one_per_stem=_coerce_bool(collision_payload.get("one_per_stem"), collision.one_per_stem),
        )
    return ProxyMeshSettings(
        method=method,
        final_polycount=_coerce_positive_int(raw_value.get("final_polycount"), defaults.final_polycount),
        bounds_inflation=max(0.01, _coerce_float(raw_value.get("bounds_inflation"), defaults.bounds_inflation)),
        triangle_scale=max(0.1, min(5.0, _coerce_float(raw_value.get("triangle_scale"), defaults.triangle_scale))),
        density_resolution=min(MAX_PROXY_DENSITY_RESOLUTION, density_resolution),
        base_mesh_priority=max(0.0, min(1.0, base_mesh_priority)),
        fuse_base_mesh_vertices=_coerce_bool(
            raw_value.get("fuse_base_mesh_vertices"),
            defaults.fuse_base_mesh_vertices,
        ),
        branch_prune_aggression=max(0.0, min(1.0, branch_prune_aggression)),
        collision=collision,
    )


def _parse_fracture_preview_settings(raw_value) -> FracturePreviewSettings:
    if not isinstance(raw_value, dict):
        return FracturePreviewSettings()
    defaults = FracturePreviewSettings()
    fracture_payload = raw_value.get("fracture")
    collision_payload = raw_value.get("collision")
    fracture = defaults.fracture
    if isinstance(fracture_payload, dict):
        fracture = FractureSettings(
            target_piece_count=_coerce_bounded_int(
                fracture_payload.get("target_piece_count"),
                fracture.target_piece_count,
                0,
                64,
            ),
            generate_caps=_coerce_bool(fracture_payload.get("generate_caps"), fracture.generate_caps),
            preserve_trunk_bias=max(0.0, min(1.0, _coerce_float(fracture_payload.get("preserve_trunk_bias"), fracture.preserve_trunk_bias))),
            force_stump_piece=_coerce_bool(fracture_payload.get("force_stump_piece"), fracture.force_stump_piece),
            separate_stems=_coerce_bool(fracture_payload.get("separate_stems"), fracture.separate_stems),
            branch_height_bias=max(
                -1.0,
                min(
                    1.0,
                    _coerce_float(fracture_payload.get("branch_height_bias"), fracture.branch_height_bias),
                ),
            ),
            auto_branch_cut_offset=max(
                0.05,
                min(
                    0.95,
                    _coerce_float(
                        fracture_payload.get("auto_branch_cut_offset"),
                        fracture.auto_branch_cut_offset,
                    ),
                ),
            ),
            detailed_cuts_enabled=_coerce_bool(
                fracture_payload.get("detailed_cuts_enabled"),
                fracture.detailed_cuts_enabled,
            ),
            detailed_cut_intensity=max(
                0.0,
                min(
                    100.0,
                    _coerce_float(
                        fracture_payload.get("detailed_cut_intensity"),
                        fracture.detailed_cut_intensity,
                    ),
                ),
            ),
            detailed_cut_scale=max(
                0.1,
                min(
                    2.0,
                    _coerce_float(fracture_payload.get("detailed_cut_scale"), fracture.detailed_cut_scale),
                ),
            ),
            detailed_cut_density=_coerce_bounded_int(
                fracture_payload.get("detailed_cut_density"),
                fracture.detailed_cut_density,
                4,
                64,
            ),
            detailed_cut_max_bend_angle=max(
                1.0,
                min(
                    180.0,
                    _coerce_float(
                        fracture_payload.get("detailed_cut_max_bend_angle"),
                        fracture.detailed_cut_max_bend_angle,
                    ),
                ),
            ),
        )
    collision = defaults.collision
    if isinstance(collision_payload, dict):
        try:
            mode = FractureCollisionMode(str(collision_payload.get("mode", collision.mode.value)))
        except ValueError:
            mode = collision.mode
        collision = FractureCollisionSettings(
            enabled=_coerce_bool(collision_payload.get("enabled"), collision.enabled),
            mode=mode,
            include_instance_parts=_coerce_bool(
                collision_payload.get("include_instance_parts"),
                collision.include_instance_parts,
            ),
            convex_max_vertices=max(4, min(32, _coerce_positive_int(collision_payload.get("convex_max_vertices"), collision.convex_max_vertices))),
            sphere_radius_scale=max(0.5, min(1.25, _coerce_float(collision_payload.get("sphere_radius_scale"), collision.sphere_radius_scale))),
            capsule_simplify=_coerce_bounded_int(
                collision_payload.get("capsule_simplify"),
                collision.capsule_simplify,
                0,
                100,
            ),
            capsule_scale=max(0.05, min(6.0, _coerce_float(collision_payload.get("capsule_scale"), collision.capsule_scale))),
            capsule_scale_by_length=max(
                0.0,
                min(
                    6.0,
                    _coerce_float(
                        collision_payload.get("capsule_scale_by_length"),
                        collision.capsule_scale_by_length,
                    ),
                ),
            ),
            ghost_opacity=max(0.05, min(0.8, _coerce_float(collision_payload.get("ghost_opacity"), collision.ghost_opacity))),
        )
    return FracturePreviewSettings(
        fracture=fracture,
        collision=collision,
        final_polycount=_coerce_positive_int(raw_value.get("final_polycount"), defaults.final_polycount),
        base_mesh_priority=max(0.0, min(1.0, _coerce_float(raw_value.get("base_mesh_priority"), defaults.base_mesh_priority))),
        branch_prune_aggression=defaults.branch_prune_aggression,
        max_base_faces_per_piece=defaults.max_base_faces_per_piece,
        max_prototype_faces=_coerce_positive_int(raw_value.get("max_prototype_faces"), defaults.max_prototype_faces),
    )


def _parse_preset(name: str, payload: dict) -> GuiPresetRecord:
    _require_schema_version(payload, context="preset")
    return GuiPresetRecord(
        name=name,
        cpu_profile=_parse_cpu_profile(payload.get("cpu_profile")),
        preserve_temp_files=bool(payload.get("preserve_temp_files", False)),
        conversion_mode=_parse_conversion_mode(payload.get("conversion_mode")),
        material_policy=_parse_gui_material_policy(
            payload.get("material_policy", MaterialPolicy.SOURCE_MATERIALS.value)
        ),
        bark_material_path=str(payload.get("bark_material_path", "")),
        leaves_material_path=str(payload.get("leaves_material_path", "")),
        single_material_path=str(payload.get("single_material_path", "")),
        gust_attenuation=_coerce_float(payload.get("gust_attenuation", 0.0), 0.0),
        is_ground_cover=bool(payload.get("is_ground_cover", False)),
        wind_profile=wind_profile(payload.get("wind_profile", FORCE_BASED)),
        wind_group_settings=_parse_wind_group_settings(payload.get("wind_group_settings")),
        base_material_settings=_parse_base_material_settings(payload.get("base_material_settings")),
        part_mesh_settings=_parse_part_mesh_settings(payload.get("part_mesh_settings")),
    )


def _require_schema_version(payload: dict, *, context: str) -> None:
    try:
        schema_version = int(payload.get("schema_version"))
    except (TypeError, ValueError):
        raise ValueError(f"{context} file uses an unsupported schema version.") from None
    if schema_version != GUI_SETTINGS_SCHEMA_VERSION:
        raise ValueError(
            f"{context} file uses schema version {schema_version}, expected {GUI_SETTINGS_SCHEMA_VERSION}."
        )


def _parse_fbx_material_slot_overrides(raw_value) -> tuple[FbxMaterialSlotSettingRecord, ...]:
    if not isinstance(raw_value, list):
        return ()
    records: list[FbxMaterialSlotSettingRecord] = []
    for record in raw_value:
        if not isinstance(record, dict):
            continue
        slot_name = str(record.get("slot_name", "")).strip()
        if not slot_name:
            continue
        records.append(
            FbxMaterialSlotSettingRecord(
                slot_name=slot_name,
                ue_asset_path=str(record.get("ue_asset_path", "")),
                udim_mode=_parse_udim_mode(record.get("udim_mode")),
                udim_id=_parse_udim_id(record.get("udim_id")),
            )
        )
    return tuple(records)


def _serialize_base_material_settings_by_input_path(
    settings: dict[str, tuple[BaseMaterialSettingRecord, ...]]
) -> dict[str, list[dict[str, object]]]:
    return {
        str(key): [
            {
                "source_id": record.source_id,
                "source_name": record.source_name,
                "ue_asset_path": record.ue_asset_path,
                "udim_mode": record.udim_mode.value,
                "udim_id": record.udim_id,
            }
            for record in records
        ]
        for key, records in settings.items()
    }


def _serialize_part_mesh_settings_by_input_path(
    settings: dict[str, tuple[PartSourceSettingRecord, ...]]
) -> dict[str, list[dict[str, object]]]:
    serialized: dict[str, list[dict[str, object]]] = {}
    for key, records in settings.items():
        rows: list[dict[str, object]] = []
        for record in records:
            payload: dict[str, object] = {
                "source_name": record.source_name,
                "source_key": record.source_key,
            }
            if record.source_mode == PrototypeSourceMode.UNREAL_ASSET:
                payload["source_mode"] = PrototypeSourceMode.UNREAL_ASSET.value
                payload["unreal_asset_path"] = record.unreal_asset_path
            elif record.source_mode == PrototypeSourceMode.FBX_FILE:
                payload["source_mode"] = PrototypeSourceMode.FBX_FILE.value
                payload["fbx_path"] = record.fbx_path
                payload["fbx_material_mode"] = record.fbx_material_mode.value
            else:
                payload["source_mode"] = PrototypeSourceMode.XML_MESH.value
                payload["fbx_material_mode"] = record.fbx_material_mode.value
            if record.single_material_path:
                payload["single_material_path"] = record.single_material_path
            payload["single_material_udim_mode"] = record.single_material_udim_mode.value
            payload["single_material_udim_id"] = record.single_material_udim_id
            if record.black_material_path:
                payload["black_material_path"] = record.black_material_path
            payload["black_material_udim_mode"] = record.black_material_udim_mode.value
            payload["black_material_udim_id"] = record.black_material_udim_id
            if record.white_material_path:
                payload["white_material_path"] = record.white_material_path
            payload["white_material_udim_mode"] = record.white_material_udim_mode.value
            payload["white_material_udim_id"] = record.white_material_udim_id
            if record.fbx_material_slot_overrides:
                payload["fbx_material_slot_overrides"] = [
                    {
                        "slot_name": override.slot_name,
                        "ue_asset_path": override.ue_asset_path,
                        "udim_mode": override.udim_mode.value,
                        "udim_id": override.udim_id,
                    }
                    for override in record.fbx_material_slot_overrides
                ]
            if record.simplification_percent != 100:
                payload["simplification_percent"] = int(record.simplification_percent)
            rows.append(payload)
        serialized[str(key)] = rows
    return serialized


def _serialize_base_material_settings(records: tuple[BaseMaterialSettingRecord, ...]) -> list[dict[str, object]]:
    return _serialize_base_material_settings_by_input_path({"global": records})["global"]


def _serialize_part_mesh_settings(records: tuple[PartSourceSettingRecord, ...]) -> list[dict[str, object]]:
    return _serialize_part_mesh_settings_by_input_path({"global": records}).get("global", [])


def _serialize_wind_group_settings(
    settings: dict[str, WindGroupSettingRecord]
) -> dict[str, dict[str, object]]:
    return {
        str(key): {
            "force": asdict(record.force),
            "is_trunk_group": bool(record.is_trunk_group),
            "use_dual_influence": record.use_dual_influence,
            "influence": round(float(record.influence), 4),
            "min_influence": round(float(record.min_influence), 4),
            "max_influence": round(float(record.max_influence), 4),
            "shift_top": round(float(record.shift_top), 4),
        }
        for key, record in settings.items()
    }


def _serialize_wind_preview_session(session: dict[str, object]) -> dict[str, object]:
    return _parse_wind_preview_session(session)


def _serialize_proxy_mesh_settings(settings: ProxyMeshSettings) -> dict[str, object]:
    return {
        "method": settings.method,
        "final_polycount": int(settings.final_polycount),
        "bounds_inflation": round(float(settings.bounds_inflation), 4),
        "triangle_scale": round(float(settings.triangle_scale), 4),
        "density_resolution": int(settings.density_resolution),
        "base_mesh_priority": round(float(settings.base_mesh_priority), 4),
        "fuse_base_mesh_vertices": bool(settings.fuse_base_mesh_vertices),
        "branch_prune_aggression": round(float(settings.branch_prune_aggression), 4),
        "collision": {
            "enabled": bool(settings.collision.enabled),
            "mode": settings.collision.mode.value,
            "height_multiplier": round(float(settings.collision.height_multiplier), 4),
            "width_multiplier": round(float(settings.collision.width_multiplier), 4),
            "one_per_stem": bool(settings.collision.one_per_stem),
        },
    }


def _serialize_fracture_preview_settings(settings: FracturePreviewSettings) -> dict[str, object]:
    return {
        "fracture": {
            "target_piece_count": int(settings.fracture.target_piece_count),
            "generate_caps": bool(settings.fracture.generate_caps),
            "preserve_trunk_bias": round(float(settings.fracture.preserve_trunk_bias), 4),
            "force_stump_piece": bool(settings.fracture.force_stump_piece),
            "separate_stems": bool(settings.fracture.separate_stems),
            "branch_height_bias": round(float(settings.fracture.branch_height_bias), 4),
            "auto_branch_cut_offset": round(float(settings.fracture.auto_branch_cut_offset), 4),
            "detailed_cuts_enabled": bool(settings.fracture.detailed_cuts_enabled),
            "detailed_cut_intensity": round(float(settings.fracture.detailed_cut_intensity), 4),
            "detailed_cut_scale": round(float(settings.fracture.detailed_cut_scale), 4),
            "detailed_cut_density": int(settings.fracture.detailed_cut_density),
            "detailed_cut_max_bend_angle": round(float(settings.fracture.detailed_cut_max_bend_angle), 4),
        },
        "collision": {
            "enabled": bool(settings.collision.enabled),
            "mode": settings.collision.mode.value,
            "include_instance_parts": bool(settings.collision.include_instance_parts),
            "convex_max_vertices": int(settings.collision.convex_max_vertices),
            "sphere_radius_scale": round(float(settings.collision.sphere_radius_scale), 4),
            "capsule_simplify": int(settings.collision.capsule_simplify),
            "capsule_scale": round(float(settings.collision.capsule_scale), 4),
            "capsule_scale_by_length": round(float(settings.collision.capsule_scale_by_length), 4),
            "ghost_opacity": round(float(settings.collision.ghost_opacity), 4),
        },
        "final_polycount": int(settings.final_polycount),
        "base_mesh_priority": round(float(settings.base_mesh_priority), 4),
        "max_base_faces_per_piece": int(settings.max_base_faces_per_piece),
        "max_prototype_faces": int(settings.max_prototype_faces),
    }


def _serialize_presets(presets: dict[str, GuiPresetRecord]) -> dict[str, dict[str, object]]:
    return {
        preset.name: _serialize_preset(preset)
        for preset in sorted(presets.values(), key=lambda value: value.name.casefold())
        if preset.name != FACTORY_DEFAULT_PRESET_NAME
    }


def _serialize_preset(preset: GuiPresetRecord) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": GUI_SETTINGS_SCHEMA_VERSION,
        "cpu_profile": preset.cpu_profile.value,
        "preserve_temp_files": bool(preset.preserve_temp_files),
        "conversion_mode": ConversionMode.parse(preset.conversion_mode).value,
        "material_policy": preset.material_policy.value,
        "bark_material_path": preset.bark_material_path,
        "leaves_material_path": preset.leaves_material_path,
        "single_material_path": preset.single_material_path,
        "gust_attenuation": round(float(preset.gust_attenuation), 4),
        "is_ground_cover": bool(preset.is_ground_cover),
        "wind_profile": preset.wind_profile,
        "wind_group_settings": _serialize_wind_group_settings(preset.wind_group_settings),
        "base_material_settings": _serialize_base_material_settings_by_input_path(
            {"preset": preset.base_material_settings}
        )["preset"],
        "part_mesh_settings": _serialize_part_mesh_settings_by_input_path({"preset": preset.part_mesh_settings}).get(
            "preset", []
        ),
    }
    return payload


def _coerce_preset_name(raw_value, default: str) -> str:
    name = str(raw_value).strip() if raw_value is not None else ""
    return name or default


def _coerce_bool(raw_value, default: bool) -> bool:
    if isinstance(raw_value, bool):
        return raw_value
    if isinstance(raw_value, str):
        normalized = raw_value.strip().lower()
        if normalized in {"true", "1", "yes", "on"}:
            return True
        if normalized in {"false", "0", "no", "off"}:
            return False
    if raw_value is None:
        return default
    return bool(raw_value)
