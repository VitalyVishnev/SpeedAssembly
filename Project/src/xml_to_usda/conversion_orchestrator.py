"""Conversion orchestration over validated requests and runtime workspaces.

Layer: application/infrastructure boundary.

This module owns the request-level conversion flow, runtime job workspace
lifecycles, telemetry bridging, and final `ConversionResult` assembly. It
should not absorb GUI behavior or low-level USDA authoring logic.
"""

from __future__ import annotations

from dataclasses import replace

from .canonical_loader import load_resolved_assembly_model
from .conversion_validation import validate_conversion_request
from .job_control import ConversionCancelledError, throw_if_cancelled
from .models import (
    BaseMaterialOverride,
    CleanupPolicy,
    ConversionMode,
    ConversionRequest,
    ConversionResult,
    CpuProfile,
    ExportStats,
    MaterialPolicy,
    OutputMode,
    PrototypeSourceConfig,
    ScatteredRigMode,
    UdimMaterialSetting,
    UsdAssemblyDocument,
    ValidationIssue,
)
from .output_resolution import (
    ensure_output_path_allowed,
    resolve_output_path,
    resolve_skeletal_parts_output_directory,
)
from .runtime_paths import JobWorkspace, RuntimePaths, resolve_runtime_paths
from .usda_writer import write_resolved_usda_document, write_usda_document
from .wind_profiles import FORCE_BASED


_PARTS_CONVERSION_MODES = {ConversionMode.SKELETAL_PARTS, ConversionMode.STATIC_PARTS}


def convert_file(
    input_path: str,
    output_path: str | None,
    output_mode: OutputMode = OutputMode.SELF_CONTAINED,
    material_policy: MaterialPolicy = MaterialPolicy.SOURCE_MATERIALS,
    bark_material_path: str | None = None,
    leaves_material_path: str | None = None,
    single_material_path: str | None = None,
    base_material_overrides: tuple[BaseMaterialOverride, ...] = (),
    udim_material_settings: tuple[UdimMaterialSetting, ...] = (),
    cpu_profile: CpuProfile = CpuProfile.BALANCED,
    cleanup_policy: CleanupPolicy = CleanupPolicy.EPHEMERAL,
    use_explicit_material_contract: bool = False,
    prototype_source_configs: tuple[PrototypeSourceConfig, ...] = (),
    conversion_mode: ConversionMode = ConversionMode.SKELETAL_ASSEMBLY,
    scattered_rig_mode: ScatteredRigMode = ScatteredRigMode.PER_CLUSTER_SKINNED,
    orient_scattered_bones_from_instances: bool = False,
    fbx_cache_max_bytes: int = 20 * 1024 * 1024 * 1024,
    fbx_cache_max_age_seconds: int = 14 * 24 * 60 * 60,
    telemetry_callback=None,
    cancel_event=None,
    runtime_paths: RuntimePaths | None = None,
) -> ConversionResult:
    """Convenience wrapper that converts one input path via `ConversionRequest`."""
    request = ConversionRequest(
        input_paths=(input_path,),
        output_path=output_path,
        output_mode=output_mode,
        material_policy=material_policy,
        bark_material_path=bark_material_path,
        leaves_material_path=leaves_material_path,
        single_material_path=single_material_path,
        base_material_overrides=base_material_overrides,
        udim_material_settings=udim_material_settings,
        cpu_profile=cpu_profile,
        cleanup_policy=cleanup_policy,
        use_explicit_material_contract=use_explicit_material_contract,
        prototype_source_configs=prototype_source_configs,
        conversion_mode=conversion_mode,
        scattered_rig_mode=scattered_rig_mode,
        orient_scattered_bones_from_instances=orient_scattered_bones_from_instances,
        fbx_cache_max_bytes=fbx_cache_max_bytes,
        fbx_cache_max_age_seconds=fbx_cache_max_age_seconds,
    )
    return convert_request(
        request,
        telemetry_callback=telemetry_callback,
        cancel_event=cancel_event,
        runtime_paths=runtime_paths,
    )[0]


def convert_request(
    request: ConversionRequest,
    telemetry_callback=None,
    cancel_event=None,
    runtime_paths: RuntimePaths | None = None,
) -> tuple[ConversionResult, ...]:
    """Convert one or more inputs described by a validated request."""
    validate_conversion_request(request)

    results: list[ConversionResult] = []
    resolved_runtime_paths = runtime_paths or resolve_runtime_paths()
    for input_path in request.input_paths:
        throw_if_cancelled(cancel_event)
        results.append(
            _convert_single_input(
                request=request,
                input_path=input_path,
                telemetry_callback=telemetry_callback,
                cancel_event=cancel_event,
                runtime_paths=resolved_runtime_paths,
            )
        )
    return tuple(results)


def _convert_single_input(
    *,
    request: ConversionRequest,
    input_path: str,
    telemetry_callback,
    cancel_event,
    runtime_paths: RuntimePaths,
) -> ConversionResult:
    resolved_output = resolve_output_path(request, input_path)
    export_target = (
        resolve_skeletal_parts_output_directory(resolved_output)
        if resolved_output is not None and request.conversion_mode in _PARTS_CONVERSION_MODES
        else resolved_output
    )
    if export_target is not None:
        ensure_output_path_allowed(export_target)
    if request.conversion_mode == ConversionMode.PVE_GROWTH:
        from .pve_growth import export_pve_growth

        assert export_target is not None
        return export_pve_growth(input_path, export_target, cancel_event)

    job_workspace = JobWorkspace.create(
        runtime_paths,
        input_path=input_path,
        output_path=str(export_target) if export_target is not None else None,
        cleanup_policy=request.cleanup_policy,
    )
    runtime_telemetry = _wrap_runtime_telemetry_callback(telemetry_callback, job_workspace)
    try:
        _, resolved = load_resolved_assembly_model(
            input_path,
            request.output_mode,
            material_policy=request.material_policy,
            bark_material_path=request.bark_material_path,
            leaves_material_path=request.leaves_material_path,
            single_material_path=request.single_material_path,
            base_material_overrides=request.base_material_overrides,
            udim_material_settings=request.udim_material_settings,
            cpu_profile=request.cpu_profile,
            use_explicit_material_contract=request.use_explicit_material_contract,
            prototype_source_configs=request.prototype_source_configs,
            conversion_mode=request.conversion_mode,
            skinning_quality=request.skinning_quality,
            scattered_rig_mode=request.scattered_rig_mode,
            orient_scattered_bones_from_instances=request.orient_scattered_bones_from_instances,
            fbx_cache_max_bytes=request.fbx_cache_max_bytes,
            fbx_cache_max_age_seconds=request.fbx_cache_max_age_seconds,
            output_stem=resolved_output.stem if resolved_output is not None else None,
            telemetry_callback=runtime_telemetry,
            cancel_event=cancel_event,
        )
        if request.wind_profile == FORCE_BASED and request.conversion_mode == ConversionMode.SKELETAL_ASSEMBLY:
            from .opening_xml import read_source_structure
            from .skeleton_processing import validate_skeleton, validate_skinning
            from .wind_authoring import prepare_wind_export, with_terminal_push_bones

            structure = read_source_structure(input_path) if request.experimental_terminal_bones else None
            wind = prepare_wind_export(
                resolved.authoring_model.skeleton,
                profile=request.wind_profile,
                data=request.wind_data,
                input_path=input_path,
                source_structure=structure,
            )
            if structure is not None:
                model = with_terminal_push_bones(resolved.authoring_model, wind, structure)
                rig_errors = tuple(issue for issue in (*validate_skeleton(model.skeleton), *validate_skinning(model))
                                   if issue.severity == "error")
                resolved = replace(resolved, authoring_model=model,
                                   authoring_diagnostics=resolved.authoring_diagnostics + rig_errors)
            else:
                resolved = replace(resolved, authoring_model=replace(resolved.authoring_model, dynamic_wind=wind))
        model = resolved.authoring_model
        diagnostics = resolved.diagnostics
        if model.dynamic_wind and request.wind_profile == FORCE_BASED:
            diagnostics += tuple(
                ValidationIssue("warning", "wind_structural_radii", warning)
                for warning in model.dynamic_wind.warnings
            )
        errors = [issue for issue in diagnostics if issue.severity == "error"]
        if errors:
            diagnostics = _append_cleanup_warning(
                diagnostics,
                job_workspace.finalize(status="failed"),
            )
            return ConversionResult(
                input_path=input_path,
                output_path=str(export_target) if export_target is not None else None,
                diagnostics=diagnostics,
                usda_document=None,
                telemetry=(),
                runtime_job_dir=str(job_workspace.job_dir) if job_workspace.debug_preserve else None,
            )

        if request.conversion_mode in _PARTS_CONVERSION_MODES:
            usda_document = _write_parts_bundle(
                model,
                diagnostics,
                conversion_mode=request.conversion_mode,
                output_directory=export_target,
                telemetry_callback=runtime_telemetry,
                cancel_event=cancel_event,
            )
        else:
            usda_document = write_resolved_usda_document(
                resolved,
                output_path=resolved_output,
                telemetry_callback=runtime_telemetry,
                cancel_event=cancel_event,
            )
    except ConversionCancelledError:
        diagnostics = _append_cleanup_warning((), job_workspace.finalize(status="cancelled"))
        return ConversionResult(
            input_path=input_path,
            output_path=str(export_target) if export_target is not None else None,
            diagnostics=diagnostics,
            usda_document=None,
            telemetry=(),
            runtime_job_dir=str(job_workspace.job_dir) if job_workspace.debug_preserve else None,
        )
    except Exception as exc:
        cleanup_warning = job_workspace.finalize(status="failed", error_message=str(exc))
        if cleanup_warning:
            raise RuntimeError(f"{exc}\nRuntime cleanup warning: {cleanup_warning}") from exc
        raise

    diagnostics = _append_cleanup_warning(diagnostics, job_workspace.finalize(status="succeeded"))
    return ConversionResult(
        input_path=input_path,
        output_path=str(export_target) if export_target is not None else None,
        diagnostics=diagnostics,
        usda_document=usda_document,
        telemetry=(),
        runtime_job_dir=str(job_workspace.job_dir) if job_workspace.debug_preserve else None,
    )


def _write_parts_bundle(
    model,
    diagnostics: tuple[ValidationIssue, ...],
    *,
    conversion_mode: ConversionMode,
    output_directory,
    telemetry_callback,
    cancel_event,
) -> UsdAssemblyDocument:
    if output_directory is None:
        raise ValueError("Parts export requires a resolved output directory.")

    output_directory.mkdir(parents=True, exist_ok=True)

    total_bytes = 0
    total_duration = 0.0
    streamed_any = False
    for prototype in model.prototypes:
        throw_if_cancelled(cancel_event)
        output_path = output_directory / f"{prototype.identity.prim_name}.usda"
        ensure_output_path_allowed(output_path)
        part_model = replace(
            model,
            base_mesh=None,
            skeleton=(),
            assembly_parts=(),
            prototypes=(prototype,),
        )
        document = write_usda_document(
            part_model,
            diagnostics,
            output_path=output_path,
            base_mesh_name=None,
            conversion_mode=conversion_mode,
            telemetry_callback=telemetry_callback,
            cancel_event=cancel_event,
        )
        total_bytes += document.stats.bytes_written
        total_duration += document.stats.duration_seconds
        streamed_any = streamed_any or document.stats.streamed

    return UsdAssemblyDocument(
        text=None,
        diagnostics=diagnostics,
        stats=ExportStats(
            bytes_written=total_bytes,
            duration_seconds=total_duration,
            streamed=streamed_any,
        ),
    )


def _wrap_runtime_telemetry_callback(callback, job_workspace: JobWorkspace):
    def _wrapped(telemetry) -> None:
        job_workspace.update_phase(telemetry.phase)
        if callback is not None:
            callback(telemetry)

    return _wrapped


def _append_cleanup_warning(
    diagnostics: tuple[ValidationIssue, ...],
    cleanup_warning: str | None,
) -> tuple[ValidationIssue, ...]:
    if not cleanup_warning:
        return diagnostics
    return diagnostics + (
        ValidationIssue(
            severity="warning",
            code="runtime_cleanup_warning",
            message=cleanup_warning,
        ),
    )
