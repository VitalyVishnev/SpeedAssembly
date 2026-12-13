# Architecture

The codebase is organized around one deterministic conversion system with different execution strategies around the edges.

`output_resolution.resolve_conversion_outputs` checks all destinations before
the first conversion. The GUI and CLI also run it during planning. The naming
path supplies the asset stem. The destination is a file or a parts folder.
Wind and Proxy check their destinations against the source before writing.
`atomic_file.write_text_atomic` publishes complete text files for settings,
presets, the Qt shell, Wind, Proxy and PVE. Streaming USDA keeps its own
partial-file lifecycle in `usda_writer.py`.

Wind profiles share group assignment but retain independent settings.
`wind_profiles.py` owns the Force Based field contract; `wind_authoring.py`
resolves incoming-joint structural sections and prepares one Wind Data model
for JSON and main-Skeleton USD. The conversion orchestrator attaches that model
only for Force Based Skeletal Assembly. `ForceWindEditor` is shared by the main
and Advanced panels. Advanced sessions persist the final group assignment;
`wind_operator_state.py` owns both profiles' group settings, membership-based
Main/Advanced exchange, settings-record conversion and one session acceptance
rule. Both adapters check source path, size/mtime and joint coverage. The
dialog captures its source revision when accepting a preview, not on every
save. Ordinary operator autosave preserves the Advanced session; main edits
update its final Wind Data. Camera/display/expansion state stays in Qt.
Legacy can reuse discovery's Wind result.

The experimental terminal export uses the same Source Structure snapshot for
Wind Data and tip matching. `skeleton_processing.py` appends unweighted
joints and rebuilds skeletal support primvars. `wind_authoring.py` resolves
their incoming taper and inherited wind groups.

`opening_xml.read_source_structure` owns structural XML loading and source
transform preparation. `source_extraction.SourceStructure` exposes named Bone
sections, Spine samples and authored joint identities. Force Wind inspection
and JSON generation use one such snapshot for identities and sections; PVE
adapts the same facts to native rows. Wind retains incoming-section/taper
selection and per-joint fallback; PVE retains whole-tree source selection and
strict required radii. Neither depends on the other's private parsers.

Research code and evidence live in the external experiment archive documented
in [Experiments](experiments.md). Paths starting with `<archive>/` refer to that
root. The isolated `rust_conversion` PyO3 kernels retain canonical Python
objects and the shared authoring structure; packed FBX geometry uses borrowed
buffer views. Production imports none of that prototype. Read its `RESULTS.md`
before proposing integration or extrapolating a kernel speedup to full latency.

The production XML opening reader is a separate Rust/PyO3 module in
`native/xml_reader/`, loaded lazily by `opening_xml.py`. It validates the whole
source and projects material/prototype/count/bone facts. Canonical bone
normalization and placement checks remain Python; skeletonless inputs retain
full canonical geometry analysis. Discovery returns authored Wind data in the
same fresh-worker result, avoiding a second read/process when Ground Cover still
matches. This does not integrate the experimental conversion kernels.

`opening_xml.py` now owns the complete Source Opening Facts query and the narrow
authored-Wind-joint query. Native projection details and full-document recovery
are private there. Discovery only merges facts with persisted operator settings;
the Wind pipeline retains JSON output and synthetic-rig resolution. Both queries
use the same reader owner without forcing Wind refresh to build discovery rows.

`usda_numbers.py` owns numerical array serialization, with Python and Rust
adapters behind the same value/chunk interface. `native/usda_numbers/` borrows
packed float32/int32 arrays, preserves CPython `%g` formatting and returns at
most 4096 values per call. Authoring still owns every USDA declaration,
relationship and schema field; `usda_writer.py` retains publication. Streamed
writes check cancellation between chunks and release native buffer leases on
failure. No backend choice enters settings, UI or canonical/resolved models.
The production extensions use `scripts/build_rust_extensions.ps1`.
On the retained heavy-FBX case, numerical writing improves 2.76x wall
and 2.85x CPU; full conversion improves 1.53x locally, not several-fold.
See `<archive>/rust_usda/RESULTS.md` for ranges, cache policy and acceptance.

**PVE Growth Data (UE 5.8)** runs in the existing conversion worker. Its
separate `pve_growth.py` adapter reads Spine or Bone facts with the shared XML
reader and source transform. `native/pve_growth/` owns branch construction,
joins, validation and PVE JSON encoding. The adapter selects one source for
the whole tree, reports fallback, and publishes the JSON atomically.

`source_extraction.py` owns shared SpeedTree interpretation for canonical and
Proxy projections: geometry, skinning, skeleton, Object-local Repeated Part
placement and OriginalScale application. `normalizer.py` retains canonical
Object metadata, diagnostic order, material policy and prototype identity.
`proxy_source_projection.py` retains its geometry-only composition and typed
cache. Its queries skip surface attributes before decoding them. Opening facts
reuse the same skeleton and placement rules. This is a concrete Python owner;
no native extraction adapter or intermediate representation is introduced.

Wind Tree hierarchy separates per-rig geometric preparation from forward
classification. Live tuning caches base/flattened wind data, reuses layer rows
and instanced Matcap mesh vertices, and updates tints/bone overlays. See
[Tree hierarchy](wind-tree-hierarchy.md) for settings and measurements.

`qt_ui/bone_overlay.py` vectorizes projection and strict-crossing shadow events.
`qt_ui/bone_renderer.py` owns one opaque unlit OpenGL batch and hardware depth;
MatcapViewport keeps source/projection/shadow/vertex caches and context lifetime.
Picking uses projected depth; optional shading affects display only.
Wind error formatting separates operator explanations from raw logged evidence.

For current contracts and problem tracking, see:

- [Decisions](decisions.md)
- [Known Bugs](known-bugs.md)
- [Encountered Crashes](encountered-crashes.md)
- [Experiments](experiments.md)
- [Glossary](glossary.md)

Main systems:

- `src/xml_to_usda/normalizer.py` - turns observed SpeedTree XML into canonical source facts.
- `src/xml_to_usda/material_resolver.py` - resolves source materials and explicit material policy.
- `src/xml_to_usda/assembly_resolution.py` - combines source facts with operator intent into an authored model.
- `src/xml_to_usda/scattered_parts.py` - detects leaf-only repeated geometry
  from Object hierarchy and resolves its real base geometry plus the complete
  Dynamic-Wind-safe synthetic rig after prototype resolution; deterministic
  near-up frames, optional size-weighted instance orientation, minimal
  root/deform rigs, and the repeated-geometry hot path stay local to this module.
- `src/xml_to_usda/prototype_resolution.py` - resolves prototype payload choice and replacement.
- `src/xml_to_usda/usda_authoring.py` - authors the final USDA structure; a
  skeletal result uses `NaniteAssemblyRootAPI` only while resolved instanced
  parts remain, otherwise the same root contains an ordinary `UsdSkel` asset.
  Base Mesh bindings with the same resolved Unreal material path share one
  section after piece-local UDIM resolution.
- `src/xml_to_usda/usda_writer.py` - writes USDA through the shared authoring contract.
- `src/xml_to_usda/conversion_service.py` and `src/xml_to_usda/conversion_orchestrator.py` - normalize caller intent and run conversions.
- parts-library requests reuse one bundle path in `conversion_orchestrator.py`;
  each resolved prototype is isolated into its own skeletal or static USDA.
- `src/xml_to_usda/qt_ui/` - supported PySide6 shell and preview adapters.
- `src/xml_to_usda/qt_ui/documentation.py` - explicit public help destinations
  and shared circular question buttons; browser opening uses Qt desktop services.
  The main Documentation action opens the site home. Proxy launch/preview and
  every shared UDIM row link to their workflow articles. Main and compact-panel
  styles reuse one question-button stylesheet in `qt_ui/theme.py`.
- `src/xml_to_usda/fbx_adapter.py`, `src/xml_to_usda/_ufbx.c`, and `src/xml_to_usda/fbx_import_supervisor.py` - vendored ufbx integration and isolated helper-process control.
- `src/xml_to_usda/discovery_service.py` and `src/xml_to_usda/source_discovery_worker_subprocess.py` - initial rows use the native opening projection without a full-model JSON cache. Authored skeletons use canonical normalization/orientation without geometry construction. Sources without a usable skeleton retain full canonical Scattered Parts analysis. XML at or above 5 MiB stays in a fresh worker, now carrying compatible authored Wind data with discovery. Leaf-only or invalid-Wind sources retain the existing separate Wind path.
  The native reader also counts base-mesh triangles whose winding strongly
  opposes all three authored corner normals before discarding the packed arrays.
  The Python path checks the same facts in its full XML tree. Status shows the
  count after source discovery and clears it when the source changes.
- `src/xml_to_usda/cache_maintenance.py` - bounded runtime cache maintenance for job leftovers, FBX payloads, source-model caches, Proxy Source Projection caches, legacy Fracture Preview cache files, and stale cache temp files.
- `src/xml_to_usda/proxy_mesh_service.py`, `src/xml_to_usda/fracture_service.py`, and related workers - companion workflows.
- `src/xml_to_usda/qem_simplification.py` - shared topology-preserving `fast-simplification` QEM backend used by Proxy Mesh and Fracture Preview diagnostic geometry.
- `src/xml_to_usda/fracture_geometry.py` - deep Fracture Geometry module shared by preview and export; owns subtree-local Cut Surfaces, deterministic noisy clipping, attribute interpolation, intersection-loop caps, and manual cross-section snapping. Cut planning supplies the shared automatic physical-bone offset, so flat and Detailed Cuts start at the same site. Repeated Part attachment ownership stays outside geometry.
- `src/xml_to_usda/boolean_fracture_prototype.py` - connectivity-first Manifold Boolean backend used by production Detailed Cuts and the standalone prototype viewers. A source context prepares analysis, triangulation, and connectivity once; prepared cut sessions own closed solids and cache their last result. Independent components build separately. Cuts sharing one shell split the current parent region sequentially in Fracture Plan order, preserving distinct cap provenance and final piece ownership. Multi-cut replans reuse unchanged independent sessions/results by exact cut-site identity.
- `src/xml_to_usda/qt_ui/boolean_prototype.py` - standalone `boolean-prototype` stage viewer and `boolean-multi-prototype` whole-tree piece viewer.
- `src/xml_to_usda/fracture_worker_subprocess.py` - crash-isolated Fracture Preview and export worker protocol. Detailed Cuts run in one fresh worker per request so native Boolean state cannot outlive a result.
- `src/xml_to_usda/qt_ui/preview_jobs.py` - shared latest-request lifecycle for process-backed previews. Each preview type owns at most one active job and one coalesced pending request; settings changes never terminate active native work, and stale results/errors are discarded before the latest request starts.
- `src/xml_to_usda/wind_preview_service.py`, `src/xml_to_usda/wind_viewport_scene.py`, `src/xml_to_usda/wind_group_stack.py`, and `src/xml_to_usda/wind_external_skeleton.py` - Wind Preview source service, Qt-free viewport scene adapter, manual override stack, full-mesh FBX diagnostics, and skeleton-only external USD loading.
- `src/xml_to_usda/proxy_source_projection.py` - typed Proxy Source Projection loading/cache for Proxy Mesh jobs that need base geometry and skin binding, +X-oriented skeleton facts, repeated-part transforms, and source prototype geometry.
- `src/xml_to_usda/proxy_collision.py` - deterministic Box/Capsule fitting for Proxy Mesh trunk collision using the Fracturing stem-axis contract.
- `src/xml_to_usda/collision_primitives.py` - shared oriented Box/Capsule mesh builders used by Proxy Mesh and Fracturing.
- `src/xml_to_usda/mesh_pruning.py` - shared deterministic percentage-based face pruning for preview/proxy workflows that need to drop the smallest disconnected base-mesh islands before their own simplification pass.
- `docs/user/`, `mkdocs.yml`, and `.github/workflows/documentation.yml` - public
  user documentation, isolated from the maintained engineering wiki and built
  as a static MkDocs Material site for GitHub Pages. The workflow lives at the
  repository root; application and documentation paths are inside `Project/`.
  Documentation dependencies
  stay outside the application runtime and release package.
  `mkdocs-static-i18n` builds English originals at the existing URLs and Russian
  `.ru.md` translations at `/ru/`. `docs/overrides/` owns the shared ENG/RU links
  and untranslated-page notice; `scripts/check_documentation.py` checks the
  generated routing, internal links/fragments, fallback, images, translation
  anchor parity, search, and publication-isolation contract.
  The checker loads paths and the public URL from `mkdocs.yml` and validates
  matching contextual ENG/RU destinations in the header and head alternates.
  Material owns instant article navigation. `docs/user/assets/javascripts/navigation.js`
  adds cancellable hover/focus HTTP-cache warming and keeps the retained language
  switcher current; language changes reload the translated shell. The
  `scripts/check_documentation_navigation.cjs` browser gate exercises navigation
  before the Pages artifact upload, using locked Playwright dependencies in
  `scripts/package.json` and `scripts/package-lock.json`. It derives the local
  server prefix from the built home canonical URL. Separate `click`/`hover`
  modes measure click-to-article paint under controlled server latency.

Proxy Preview prepares a compact `ProxyCollisionSource` with only primary-stem
joints and their owned base-mesh points during render-mesh generation. The
source remains in `ProxyMeshResult`; collision On/Off reuses retained guides and
fit changes rebuild them locally without a worker, source reload, voxel
extraction, or QEM. The simplified viewport mesh is not a collision source
because it no longer retains per-stem skin ownership and also contains crown
geometry.
The Proxy viewport frames and places its grid from the render mesh and explicit
tree pivot, never from guide collision bounds.
Proxy Preview also carries one preview-only original-tree `ViewportScene` from
the existing Proxy Source Projection load. The scene uploads Base Mesh and each
unique prototype once and keeps repeated parts as GPU instances. `ProxyViewport`
owns the `Shaded` / `Silhouette Diff` visual state and stencil comparison:
original-only pixels are blue, Proxy-only pixels are red, overlap is neutral,
and collision/grid rendering is omitted in Diff mode. This scene is not part of
`ProxyMeshResult` and cannot affect Proxy USDA export.
Render-mesh and comparison-scene caches both require the XML resolved path,
file size, and nanosecond modification time to match. Overwriting the XML
invalidates reuse, clears the old silhouette on regeneration, and requests
both payloads from one source load. Worker completion rejects a source changed
during the job; dialog close/ready callbacks preserve their original revision.
Proxy export is initiated from the bottom of Proxy Preview. Its editable path
defaults to the companion path derived from the main Output USDA; an override
is carried as the exact Proxy USDA destination through the existing worker
request. A matching preview result is written directly without regenerating it.

Triangle Cloud samples transformed Assembly Part triangles by longest-edge bisection.
It accumulates area-weighted geometric normal tensors per voxel and fits an isotropic
SGGX distribution. Each fixed 4×4×4 block emits one triangle at the mean occupied
cell center. Its leg length is twice the cell width times the square root of occupancy.
A fixed seed controls voxel selection, NDF sampling and spin.
Transform indexed vertices into grid space once per instance. The PyO3 module
`native/triangle_cloud` bisects each batch one level at a time. NumPy keeps
the same stable reduction order with or without the extension.
`ProxyMeshResult.cloud_points` holds the unscaled trailing foliage coordinates.
Scale from these points on each edit to avoid drift. Reuse the Base Mesh,
topology and collision guides while the XML revision and extraction settings match.

UE 5.9 references: NaniteBuilder/Private/Cluster.cpp (`BrickToTriangle`) and
NaniteUtilities/Public/SGGX.h (`FitIsotropic`). SkeletalMeshBuilder requests the
regular Nanite fallback. This standalone approximation omits the cluster DAG,
ray sampling, material splits and shifted block origins. It exports a static proxy.

The Proxy density field uses a longest-axis grid capped at resolution `512`.
Foliage ellipsoids are evaluated as equivalent quadratic forms into one dense
NumPy boolean grid instead of a Python set of occupied coordinate tuples. The
grid is bounded by `512^3` cells; surface extraction keeps only boundary cells,
authors their triangles in deterministic first-seen order, and hands already
triangulated buffers to the shared QEM path. Existing resolution 64/256 output
ordering remains byte-identical.

The main Qt shell installs one application-wide parameter wheel filter. Wheel
input over sliders, spin boxes, combos, and dials scrolls the nearest settings
panel when available and never changes the parameter; wheel input over a 3D
viewport remains available for camera zoom.

Important data flow:

1. XML is parsed and normalized into canonical source facts.
2. Operator intent is resolved into an authored assembly model.
3. Validation checks source, resolution, and authoring invariants in order.
4. USDA authoring emits the importer-facing scene shape.

Canonical normalization keeps its public model unchanged while avoiding hot-path
allocation churn: immutable source UV values are reused across face corners,
normal axes are remapped in batches without temporary vectors, scalar packed
fields use a direct parse path, schema inspection uses plain local maps, and
cyclic GC is suspended only while the acyclic cold-load graph is built. Keep
these choices benchmark-backed. On the 9.7 MB Big Spruce sample with source
cache disabled, an order-balanced one-core comparison reduced the complete
`read + inspect + normalize + validate` phase from 1.689 s to 1.114 s wall
median and from 1.648 s to 1.078 s CPU median: 34.0% and 34.6% respectively,
without changing model output.

USDA authoring preserves the same text while avoiding repeated scalar
formatting in its hottest arrays. Reused `MeshData` normal/UV objects share
their formatted strings by identity, low-cardinality integer arrays reuse
their decimal strings, matrices use one fixed 4x4 formatter, and hot float
formatting uses CPython's equivalent `%g` path. On the same 9.7 MB Big Spruce
sample, one-core order-balanced comparisons against the previous authoring
module reduced authoring-only wall median from 0.525 s to 0.338 s (35.7%),
full text generation plus an OS temporary-file write from 0.490 s to 0.329 s
(32.8%), and the `GeometryBuffer` streaming path from 0.480 s to 0.307 s
(36.1%). Baseline and optimized outputs matched byte-for-byte. Keep these
Python reference paths in `usda_numbers.py`; the native adapter is benchmarked
separately and must preserve their exact text.

Dense numerical work stays behind the existing domain seams rather than
changing the canonical model. `skeleton_processing.py` precomputes bone geometry
once, evaluates base-mesh chunks and Repeated Part bindings in NumPy batches,
then returns the unchanged canonical objects; influence validation uses the same
bounded strategy. `payload_partition.py` views large
`GeometryBuffer` arrays zero-copy and classifies face colors in bounded chunks.
`fbx_adapter.py` uses NumPy only above measured size thresholds for control
point transforms and indexed polygon-vertex UV expansion, then returns the
same `array`-backed `GeometryBuffer` contract. On Big Spruce, full Dual
Skinning and skin validation improved by 67.4% and 78.2%. On the 58,463-face
real topology, material partition improved by 82.4%. A controlled sequential
comparison on `SM_BigBranch_01_HIGH.fbx` (11,318,965 points, 14,164,402
triangles, 42,493,206 UVs) reduced geometry/UV reading from 97.724 s to
57.598 s (41.1%); SHA-256 matched for every output buffer. Small FBX files keep
the scalar transform/UV path so NumPy startup cannot erase the gain.

Interactive preview flows may stop earlier when they inspect source facts rather
than authored output. Wind Preview V1 loads canonical XML source facts, derives
Dynamic Wind groups, and adapts those facts to viewport batches for inspection.
Wind Preview keeps the same shared viewport and worker boundary while using a
deterministic wind-group stack: XML Generator Groups or Auto Hierarchy provide a
base, manual override layers sit above it, and the flattened result writes the
existing Dynamic Wind JSON schema. Auto Hierarchy derives groups from skeleton
topology and SpeedTree/file joint ordering, not from XML wind generator labels.
The explicitly selected `Auto Hierarchy (PVE)` alternative chooses continuation
from segment direction plus normalized longest descendant path, then assigns
side branches to the next hierarchy level. It reuses the same group stack,
1-10 group cap, scene recoloring, and JSON export. Physical XML segments use
bind endpoints; point-style external rigs use parent/current joint positions.
`Auto Hierarchy (Tree)` uses the Qt-free `wind_tree_hierarchy.py` analyzer from
bind poses and parent links only. It classifies basal stems, continuation and
terminal chains, then reuses group caps/manual layers/JSON. GUI caches one
loaded-rig analysis and uses its own-pivot display guides on the shared viewport;
classification does not consume XML endpoints or generator metadata.
Each final visible group can reveal its Dynamic Wind controls in the dialog;
settings are keyed by the stable source layer and applied only after the stack
is flattened. XML layers remain read-only for manual bone picking, while manual
layers alone enter the assignment-edit mode.
Optional per-layer `Continue line` flags let endpoint-continuous child chains
stay in the same group when explicitly enabled. A restored valid XML path
automatically refreshes the main Wind groups after startup; the manual Refresh
button remains available. A Preview request made during that refresh is queued
until inspection finishes, so the GUI and isolated preview worker do not load
the same large source concurrently. External Skeleton loading reads USD/UsdSkel
payloads as skeleton-only previews. The FBX projection first mirrors the UE 5.8
default Ufbx RefSkeleton profile (joint inclusion, hierarchy, bind-pose choice,
name sanitizer, centimeters, and left-handed Z-up), then builds a colored
rest-mesh scene and non-blocking diagnostics from local bone frames, skin
weights, bind clusters, and source metadata. The preview's one canonical
RefSkeleton-shaped model is shared by grouping and JSON validation; no
last-minute JSON-only rename is allowed. It is a read-only source-file check,
not a repair or certification of a custom Unreal import. Source loading, USD
Skeleton prim enumeration, and scene build run in a file-backed worker process
so XML/external skeleton faults do not crash the Qt shell. The GUI consumes the
worker-built initial scene directly. Selecting an external file starts loading
immediately; a multi-skeleton USD waits only for the operator to select its
Skeleton prim, then loads without a separate confirmation button. The worker
result keeps the built viewport scene, compact skeleton facts, and diagnostics
rather than a duplicate source MeshData. Normal tree Repeated
Parts remain absent. A synthetic Scattered Parts rigid rig keeps its
still-instanced blades in the scene so leaf-only Wind Preview is not empty;
baked modes render their resolved Base Mesh. It does not serialize
the full CanonicalTreeModel beside the scene. Grouping edits recolor that scene and
replace its bone overlay without rebuilding source geometry. Base-mesh face
ranges are computed once per scene rather than once per joint. The Wind Preview
right panel uses
one global settings scroll; the Layers block is the only nested scroll and can
be resized vertically with a local handle even when the global panel scrollbar
is visible. External Skeleton USD loading uses OpenUSD/`pxr` from `usd-core`
for normal USD support. Text `.usda` and ASCII `.usd` files can still be read
through the deterministic text fallback, but multiple Skeleton prims require
an explicit operator choice instead of any largest-skeleton heuristic.
External Skeleton Display Transform applies only to viewport bone segments and
bounds: the operator selects loaded/preview units and Y-up/Z-up axes, while the
loaded skeleton and generated Dynamic Wind JSON remain unchanged. FBX starts in
the UE-normalized `cm / Z-up` RefSkeleton space. Vertical external-bone warnings
inspect bind-pose +X against the selected loaded-space up axis; they do not tilt
or otherwise edit the skeleton. External JSON export validates exact joint-set
coverage and rejects same-group forks before serializing.
The SpeedTree XML worker path does not import the External Skeleton backend.
An unexpected native Wind Preview worker exit is retried once in a clean
process. Worker subprocesses enable Python faulthandler so a repeated native
failure leaves a diagnostic stack in the captured stderr file.

SpeedTree skeleton order is a semantic topology signal, not incidental file
ordering. At a fork, the lowest-index direct child continues the current
generator line; every other child starts a new line. The common conforming
shape places that continuation immediately after its parent. This Generator
Continuation contract is distinct from the geometric Primary Stem Axis used by
Fracturing and Proxy collision, which selects a longest root-to-leaf path.
Neither rule may silently substitute for the other. See
[SpeedTree bone order identifies generator continuation](decisions.md#decision-speedtree-bone-order-identifies-generator-continuation).
Release packaging includes only the OpenUSD modules, plugin metadata, and
release DLLs required by `Usd.Stage`/`UsdSkel`; debug and unrelated pxr
binaries stay outside the GUI package.
The Windows Package build generates a PyInstaller spec, then removes every
collected `icu*.dll` from its post-Analysis binary list before building the
EXE. PySide6 6.11 uses the Windows system ICU; packaging Poppler's same-named
ICU breaks `QtCore` import. The build also rejects any ICU entry remaining in
the final package TOC before release assembly and smoke.

`src/xml_to_usda/version.py` owns the application version and reads portable
frozen build identity. `qt_ui/release_build.py` generates the embedded
`build_identity.json` and Windows version resource from that version and Git
state. The Package script bundles both; local-only `build_info.json` retains
developer paths outside the release ZIP. TitleBar, native title, About, and
diagnostics reuse the runtime version module. `--build-info PATH` exports the
running build's identity before Qt bootstrap; source previews identify as DEV.

Preview dialogs must share the same viewport system. Mode-specific dialogs
may own controls, source loading, and Qt-free scene adapters, but rendering,
upload lifecycle, camera behavior, bone overlay, picking, and static-scene
precompute belong behind the public `MatcapViewport` interface. If a viewport
stability or rendering fix would help more than one preview, put it in the
shared viewport module rather than in a Wind/Fracture/Proxy-only path.
Visual-only selection changes should update overlay/visibility state through
the shared viewport instead of rebuilding and re-uploading static mesh buffers.
Part Prototype Preview keeps the worker-loaded source mesh in the dialog;
Default, Vertex Colors, and Material Colors are local projections and never
restart XML/FBX loading, simplification, or the preview worker.
Every viewport shows shared camera controls as small gray translucent text in
the top-right corner. A mouse-transparent Qt label owns the overlay so it also
stays visible in Proxy Silhouette Diff. Mode-specific picking and history hints
append to that same list; camera instructions adapt when unmodified bone
picking requires orbit drags to start on the background.
Shared camera navigation includes left-button orbit, middle-button pan in the
camera plane, wheel zoom, double-left-click mesh focus, and `F` frame-all.
On Windows, frame-all follows physical F across keyboard layouts through the
native scan code. See the [hotkey UX rule](decisions.md#decision-hotkeys-are-independent-of-keyboard-layout).
Wheel zoom can approach to 0.1% of the framed scene radius, with a distance-
adaptive near plane for close cut inspection. Scene setters only mark OpenGL
buffers dirty; GPU uploads run in `paintGL` while Qt owns the current context.
Bone overlays clip complete 3D segments against the camera frustum before
screen projection. A segment remains visible and pickable when either endpoint
is outside the viewport; picking maps the clipped screen position back to the
original segment parameter.
Fracture Preview uploads each unique Base/Repeated Part mesh once, stores
placement transforms in a compact GPU instance buffer, and issues one hardware-
instanced draw per unique source mesh. The 256 MiB guard covers unique vertex
buffers rather than logical instance-expanded geometry.

The Wind Preview right panel is the compact-control reference for every
viewport dialog. Proxy Mesh, Fracture, and Prototype Preview reuse its shared
dropdown/popup styling, wide adjustable panel geometry, and vertically
scrollable settings structure. Fracture groups controls into collapsible
Preview Geometry, Automatic Cuts, Cut Surface, Viewport, Collision, and Manual
Cuts sections. It retains its parameter-wheel filter so wheel input scrolls
settings rather than changing an unfocused value.
The Wind, Geometry, and Materials tabs on the main shell reuse the same
compact controls inside their existing rounded cards. Their `RoundedTabBar`
paints the tab fill directly because Qt stylesheet radii do not reliably clip
`QTabBar` backgrounds across monitor DPI settings. UDIM tile IDs are styled as
explicit editable fields rather than passive numeric labels.

The main shell keeps one `ProgramStatusCard` beside those tabs. It consumes the
existing `ConversionTelemetry` directly, groups backend phases into five
operator-facing conversion stages, and represents other background jobs as a
compact current operation. The same card owns the short XML/material/mode
summary; detailed runtime settings and full paths remain in their owning tabs,
Settings, and the conversion-start log. `MainWindow.status_label` remains an
alias to the card's message label for packaged and adapter compatibility.

For visual UI iteration, use direct PySide screenshots before packaging. Start
a `QApplication` from `.venv310`, construct the target dialog/widget with a
small fixture or fake result, call `show()` and `app.processEvents()`, then save
`widget.grab()` to `tmp/*.png` and inspect it. Example shape:

```python
from pathlib import Path
from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication(["ui-preview"])
dialog = build_dialog_with_fixture_data()
dialog.resize(1000, 720)
dialog.show()
app.processEvents()
Path("tmp").mkdir(exist_ok=True)
dialog.settings_panel.grab().save("tmp/ui_preview.png")
dialog.close()
```

This screenshot loop is a design preflight, not final validation. Keep the
packaged smoke/build gate for completed UI changes.

5. Runtime wrappers handle worker isolation, cleanup, packaging, and diagnostics.

The main shell never imports the ufbx C extension solely to build its XML discovery
panels. FBX loading is lazy at the actual FBX action boundary. Restored large
XML inputs are shown immediately, discovered in a fresh file-backed worker,
with authored Wind data carried in the same result when available. The existing
isolated Wind worker handles synthetic rigs and other fallback cases; source
reads do not overlap.

Testing has four separate execution boundaries: Core (synthetic deterministic
contracts), Integration (source/worker/Qt workflows), Packaged (frozen EXE and
runtime cache/worker boundaries), and manual UE 5.7.x validation. The first
three use pytest markers managed by `tests/conftest.py`; UE validation is never
folded into pytest. The current contract map and commands live in
[`testing.md`](testing.md).

Important folders:

- `src/xml_to_usda/` - production code.
- `src/xml_to_usda/skeleton_processing.py` - deterministic +X bone frames, parent/current bindings, and mandatory skeleton/skinning invariant validation.
- `tests/` - regression coverage and contract checks.
- `samples/` - controlled XML fixtures and example outputs.
- `vault/` - reference USDA, importer, schema, and research material.
- `docs/raw/` - preserved historical documentation.
- `docs/wiki/` - maintained project memory.
- `docs/user/` - public operator documentation; this is the only `docs/`
  subtree published by MkDocs.

External dependencies:

- UE 5.7.x import behavior is the final contract check.
- ufbx v0.21.3 is vendored as C source and compiled as `xml_to_usda._ufbx` in `.venv310` and release builds.
- PySide6 is the supported desktop shell.
- PyInstaller builds the packaged executable.

Current technical assumptions:

- the same input plus the same config must produce the same logical USDA output
- raw XML traversal must not write USDA directly
- static and skeletal export modes share normalized source facts but not the same importer contract
- runtime strategy may change, but conversion semantics must not
- interactive preview/setup paths should minimize avoidable pauses and use narrow measured payloads before broad model reconstruction

## Qt controls

- Bind letter shortcuts to physical English-layout keys. Preserve modifiers and focus scope.
  Text entry follows the active keyboard layout.
- Describe the control in its tooltip. Buttons explain the action and result.
  Checkboxes and menus explain states and choices. Parameters explain their effect.
  Reserve lower and higher guidance for sliders and numeric inputs.
- Apply a subtle dark 1 px outline through shared styles to buttons, compound buttons, tabs and preview actions.
  Keep main-window caption controls and the top settings gear borderless.
