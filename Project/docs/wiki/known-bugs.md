# Known Bugs

## Source winding check coverage

Opening inspection in `opening_xml.py` covers base XML triangles with explicit
`VertexIndices` and ordinary packed numeric arrays. It cannot certify Unreal
material shading, triangles without that normal mapping, or prototype meshes.
Extend the check when a reproduced case needs more coverage and the geometry
used by the selected export path is available.

## UE 5.9 validation limits

Force Based authoring is implemented and import/reimport plus runtime bone
derivation are verified in UE 5.9.0 CL60351404. Visual motion quality, a cooked
game and large-forest runtime cost remain Unverified. The headless D3D12 probe
registered an Instanced Skinned Mesh, Force and Push Capsule, but does not
measure visible capsule deflection. Missing or ambiguous structural profiles
use the documented Bone Radius / engine fallback with a Status warning.

See [the source findings](ue59-dynamic-wind.md).

## Terminal SpeedTree segments are outside Push Capsule contact

SwordFern has 16 final Bone Start positions 38.42–49.30 cm short of the Bone
End. Each End meets the corresponding Spine tip within 0.006 mm. The tip
radius is 1.22 mm. SpeedAssembly exports joints at Bone Start positions, so
the final segment has neither a child joint for Push Capsule contact nor an
incoming radius profile for the force solver to consume.

The earlier weighted-joint experiment produced weak, opposite deflection.
UE applies the bend at the child pivot while measuring the contact lever from
the parent. The current opt-in exporter adds unweighted markers for the engine
patch. Stock UE cannot visibly bend the last segment on a tip-only hit with
this rig. See [the patch contract](ue59-push-capsule-terminal-pivot.md).

## Force structural reads during conversion

`conversion_orchestrator.py` still queries Source Structure separately after
loading the canonical/resolved model. That model and its cache do not retain
Bone Radius or the strict structural Spine facts. Kept outside this ownership
refactor to preserve the normalized/cache contract. Force inspection and JSON
generation already share one structural snapshot for joints and sections.
Additional conversion-read cost remains Unverified; profile it before adding
source retention or changing cache storage.

## PVE prototype coverage

The Spine path detects malformed curves and missing parents of supplied
curves. A missing terminal Spine with no Spine descendants can be
indistinguishable from a non-woody Object. Bone count cannot establish Spine
coverage because several bones can describe one curve. A future coverage
check needs an independently verified SpeedTree branch identifier. Bark
surface equivalence and skeletal/Nanite bake are Unverified. The prototype
exports woody curves and radii. Foliage placements and SpeedTree growth
settings are outside its current data contract.

Current defects, fail-loud limits, and validation gaps only. Resolved crash
history lives in [Encountered Crashes](encountered-crashes.md); rejected fixes
and benchmark detail live in [Experiments](experiments.md).

Evidence paths starting with `<archive>/` use the external experiment archive
defined on that page; they are not repository-relative paths.

## PVE accepts incomplete Growth Data and crashes during graph evaluation

UE 5.8.4 imports and saves Growth Data that omits the per-point `budStatus`
array required by Mesh Builder. Zero UpVectors also pass import and can
produce NaN vertices. The corrected test fragment rendered and baked.
A future exporter needs both checks before export and a full-tree evaluation.
See [CR-018](encountered-crashes.md#cr-018---pve-graph-evaluation-asserted-on-missing-bud-status).

## Fixed: Proxy accepted infinite OriginalScale

On 2026-12-13 a modified branch-level fixture reproduced NaN and infinite
Proxy coordinates while canonical points stayed finite. Both now use
`source_extraction.read_positive_float`. Proxy cache version 5 excludes
older results. The shared extraction regression checks cold and cached points.

## Fixed: Output collisions and dotted parts folders

On 2026-12-13 Wind JSON replaced a disposable copy of SimpleTree XML when
both paths matched. Wind now rejects that target. Conversion also checks
input paths and batch duplicates before writing. The Parts resolver previously
shortened `Tree.v2_StaticParts` to `Tree`. See `test_output_resolution.py`
and `test_wind_pipeline.py`.

## Baseline inline-part material API warning

UE 5.7.4 Interchange import on 2026-10-18 warns that the Twig_01/Twig_02 Mesh
prims have material bindings without applied `MaterialBindingAPI`. The same
USDA bytes come from accepted Python author `2621bd2` and the native numerical
adapter. Import/build and all three mesh-to-skeleton bindings succeed; material
appearance was not checked in this headless run. Evidence:
`<archive>/rust_usda/results/ue57/import.log` and the input SHA in its
acceptance record. Location: `usda_authoring.py::_emit_inline_part_payload`
declares only SkelBindingAPI while `_emit_material_binding` writes the relation.
Deferred to keep the numerical migration byte-identical. Next step: review the
mesh API declaration as a separate importer-contract fix and rerun UE material
assignment/appearance checks. Do not change numerical serialization for this.

## Tree Keep parent level can require export correction

The default equivalent-fork policy may keep parent and both daughters in one
non-Trunk group. Stock Dynamic Wind aggregates their chains; independent branch
motion under that assignment is not established. Location: Tree hierarchy and
Advanced Wind Settings summary/export. Preview permits the requested grouping;
summary and export identify the non-Trunk same-group fork. Use Advance together,
more Groups or manual corrections. Do not enable Trunk solely to bypass the
guard. Deferred: a source-backed independent-chain export contract and new UE
runtime validation. Source rig and existing JSON schema remain unchanged.

## Pending publication: bilingual public documentation

All 12 registered public articles have Russian `.ru.md` translations as of
2026-10-07; the hidden FAQ also has a translation and stays excluded. The
operator approved the switcher and requested artist-oriented Russian copy.
These changes await public deployment. Review existing translations when their
English originals change, then publish the reviewed site and verify ENG/RU
routes on GitHub Pages.

## Pending publication: documentation navigation optimization

Instant article navigation and cancellable hover/focus preloading passed local
browser and strict-build checks on 2026-10-07. Deployment was not requested.
Publish the reviewed documentation, then check actual Pages cache behavior and
ENG/RU navigation. Local timing results are recorded in Experiments.

Material 9.7.7 also probes `<article>/sitemap.xml` for contextual head alternate
links, producing two non-blocking 404 requests on article changes. This existed
before the optimization; `integrations/alternate/index.ts` in the installed
bundle source map identifies the caller. Deferred to preserve correct per-page
`hreflang` metadata without patching vendor code. Check an upstream fix before
changing alternate-link semantics. These requests do not fetch article bodies
or prevent cache-backed transitions.

## Unreal risks: provider-less dense PCG and streamed wind controller

Status: UE 5.7 provider-less PCG cause/workaround confirmed by operator with
assert evidence and matching source mechanism; UE 5.8 retains the allocation
risk by source inspection, while its runtime reproduction remains Unverified.

Dense UE 5.7 PCG without Wind_TransformProvider disables skeleton batching and
can exceed the 22-bit skinning buffer offsets, triggering the supplied
SkinningSceneExtension.h assertion. Assigning the provider resolved the
confirmed case. Keep the global controller non-spatially-loaded and its Data
Layer enabled: streaming BP_GlobalFoliageActor_UE5 caused crashes in separate
operator tests. Its precise native cause is still Unverified. See CR-016/CR-017
in encountered-crashes.md for evidence and regression gates.

The source-backed requirement is that Dynamic Wind needs a Transform Provider.
Absent provider does not disable geometric instancing outright: UE 5.8 retains
bUseInstancing, uses reference pose, and disables skeleton batching. Diagnosis
of the exact overflowing offset and 5.8 behavior is deferred until runtime
values/reproduction are available; do not copy the earlier x16 estimate as a
universal no-provider transform-storage formula.

## Limitation: Shared Skeleton Assets do not isolate Dynamic Wind metadata

Status: Source-verified in UE 5.8.2; runtime A/B not reproduced

`DynamicWindProvider.cpp::RegisterProxy` keys bone data by Skeleton GUID and
bone-map storage mode. Meshes with this shared key and different wind-data hashes
upload into the same entry; mesh-local Asset User Data does not isolate their
runtime bone response. Use separate Skeleton Assets when variants require
different wind metadata. Upstream behavior is unchanged; validation is deferred
because this task documents the plugin rather than modifying it. Next gate:
two meshes sharing a Skeleton, different group settings, both registration
orders, compared with dedicated Skeleton Assets.

See [Dynamic Wind runtime overview](experiments.md#dynamic-wind-runtime-overview)
and the public `docs/user/wiki/how-dynamic-wind-works.md` guide.

## Limitation: External diagnostics stop at the source-file boundary

Advanced Wind Settings cannot observe Unreal's chosen Skeleton Asset,
reference-pose replacement, imported weight quantization, Dynamic Wind Asset
User Data, or PCG component representation. Terminal direction, intended pivots,
and sufficient bending topology also cannot be inferred reliably. Validate bone
rotations after import and compare direct with PCG placement.

## Limitation: UE 5.7 foliage orientation requires a dedicated Skeleton

Status: Fail-loud

The in-place Asset Action refuses a Skeletal Mesh whose Skeleton Asset is
shared. Updating that pose would also alter unselected meshes, while UE 5.7
Python cannot safely replace it. Use a dedicated Skeleton per vegetation mesh.
The pure-Python repair requires two commits to preserve exact bone names;
animation, sockets, Physics Assets, and reimport remain operator checks.

Related:
- `scripts/ue57_fix_selected_foliage_bones.py`
- [Experiments](experiments.md#experiment-reorient-an-imported-ue-skeletal-mesh-without-reimport)

## Limitation: Wind Auto Hierarchy assumes immediate preorder continuation

Status: Unverified outside conforming SpeedTree order

Generator Continuation is the lowest-index direct child, but Wind Preview
currently recognizes it only at `parent index + 1`. This matches observed
SpeedTree preorder; a reordered external skeleton may differ from the UE repair.
Retain a real counterexample before generalizing the implementation.

Related:
- `src/xml_to_usda/wind_viewport_scene.py`
- `scripts/ue57_fix_selected_foliage_bones.py`

## Validation gap: Tree hierarchy calibration and Trunk fork runtime

Tree mode agrees with 96.0% of 3336 labelled joints on the operator's ten
independent reference rigs. This is calibration, not held-out generalization.
With Keep parent level defaults, Willow differs on 32/115 joints; previous
continuation differs on 31. 03_28mil differs on 47/545 versus 28 for
Order, and Alder 01 differs on 35/346. The operator may compare modes and retain
manual corrections. Do not add asset-name/ordinal exceptions to hide errors.

Tree's own-pivot guides avoid attachment-link overdraw, but USD terminal spans
are direction markers, not recovered physical endpoints. Generic FBX axes,
basal-root detection, and near-collinear generator boundaries need independent
fixtures and visual validation. Tests protect rename/order/rotation/scale
invariance and the aggregate/per-tree reference budget, not perfect recovery.

The narrowed JSON guard allows same-group Trunk forks, supported by the local
UE 5.8 shader path; non-Trunk forks still fail. Actual multi-stem runtime wind
after this change has not been rerun. Next gate: operator comparison on the
problem trees, then UE 5.7/5.8 imports with matching joint coverage and explicit
Trunk flags. Keep export failures for merged branch levels visible.

Location: `wind_tree_hierarchy.py`, `dynamic_wind.py`,
`qt_ui/wind_preview.py`. Detailed evidence and benchmark:
[Tree hierarchy calibration](wind-tree-hierarchy.md).

## Bug: External USD loses physical bone endpoints and overlays attachment links

Status: Source-reproduced on the operator's Norway Spruce; viewport observation
reported by operator, overdraw mechanism verified from segment geometry.

Tree mode now provides endpoint-independent grouping and explicitly inferred
own-pivot guides. The original/PVE path still has the limitation below; no
physical endpoint preservation contract was added to USD.

`wind_external_skeleton.py::_unreal_usd_ref_skeleton` loads bind/rest transforms
but has no physical endpoints. `wind_viewport_scene.py` consequently draws
parent/child attachment connectors as bones and feeds those directions into
the PVE scorer. A USD exported by SpeedAssembly is not necessarily a curve-point
rig: branches can attach anywhere along a long physical parent bone.

Observed on `SK_Norway_Spruce_Assembly_01_new.usda`: 249 joints, zero endpoints;
PVE groups 0/1/2 contain 8/235/6 joints and choose side branch bone_018 after
bone_005 instead of terminal stem bone_184. The sibling XML has all 249 endpoints;
its joint set and parents match after the documented root alias, and maximum
bind-matrix component difference is 4.9942e-7. Using its endpoint facts gives
7/236/6 joints, with bone_184 in the trunk. All 103 trunk-to-side-branch
connectors are within eight degrees of the physical trunk axis, so their
child-group colors can cover the trunk overlay and explain the reported
single-visible-trunk-bone appearance. The actual assignment contains eight
group-0 joints, not one.

Workaround: open the original XML as the main SpeedTree input and inspect PVE
groups there; that route retains physical segment endpoints. Do not infer or
silently replace the USD rig from names, shortest links, or arbitrary lengths.
Systemic fix is deferred until the representation of physical segment facts on
USD round-trip is defined, including old files without those facts and generic
external rigs. Next gate: minimal attachment fixture, preserved endpoint/source
contract, original-vs-round-trip grouping and segment agreement, then operator
viewport and UE wind comparison. No engine or source-asset mutation performed.

## Validation gap: PVE-style Wind hierarchy needs operator comparison

`Auto Hierarchy (PVE)` is an explicitly selected grouping experiment. Local
synthetic checks cover direction/length competition, more than three levels,
reordered joints, and group caps. SimpleTree and Big Spruce produced complete
assignments and a real SimpleTree JSON. Whether geometric continuation improves
the operator's plants and their Unreal wind response remains Unverified.
Equal scores use file order. Coincident single-child chains borrow a descendant
direction; other missing incoming directions inherit the parent direction.
Completely directionless candidates use length and deterministic tie order.
The existing JSON gate still rejects non-Trunk same-group forks, including those caused
by merging too many levels into the final group. Raise Groups or assign manual
layers before export. Next step: compare both modes on the operator's problem
asset, then validate exported JSON on the corresponding imported UE skeleton.

Location: `src/xml_to_usda/wind_viewport_scene.py`,
`src/xml_to_usda/qt_ui/wind_preview.py`.

## Validation gap: Source FBX diagnostics cannot certify Unreal's imported rig

Status: Open

Advanced Wind Settings now inspects, without mutation, local +X, scale/bases,
bind records, influence validity/normalization, and deforming mesh coverage.
It still cannot observe Unreal's Skeleton Asset reuse, reference-pose import
options, imported weight quantization, or runtime Dynamic Wind ownership. A
successful source diagnostic does not certify the imported Unreal asset.

The reported `TungTungTung.fbx` deforms as a Skeletal Mesh but appeared rigid
after PCG scattering. Its local FBX structure does not reproduce the common
all-root or coincident-pivot failures. The exact PCG component/spawner and asset
data ownership are not captured, so the PCG cause remains `Unverified`.

Related:
- `src/xml_to_usda/_ufbx.c`
- `src/xml_to_usda/fbx_adapter.py`
- [External Dynamic Wind Rigs](external-dynamic-wind-rigs.md)

## Limitation: External FBX parity models only the UE 5.8 default import profile

Status: Mitigated for the confirmed UE 5.7 name failure and source-backed for UE 5.8 defaults

On the tested `TungTungTung.fbx`, source names `Bone.001` through `Bone.007`
became `Bone_001` through `Bone_007` in the imported RefSkeleton. Only `Root`
matched the old JSON, producing a root-only lookup and rigid pivot rotation.
Changing only those names restored regional deformation.

External FBX preview now models the UE 5.8 default Ufbx RefSkeleton name rules,
skeleton inclusion, hierarchy, bind-pose priority, cm/Z-up conversion, and
JSON joint-set validation before the user creates groups. It does not model
changed Interchange import options, a non-Ufbx translator, a reused Skeleton
Asset, retargeting, or future UE importer revisions. Capture the actual imported
RefSkeleton with the UE dump before treating a custom path as equivalent.

Related:
- `src/xml_to_usda/wind_external_skeleton.py`
- `scripts/ue57_dump_selected_dynamic_wind.py`
- [External Dynamic Wind Rigs](external-dynamic-wind-rigs.md)

## Bug: Generic full-model cache is unsafe and slow on very large trees

Status: Open; avoided by typed projection and fresh-worker paths

2026-10-17 conversion measurements on the 9.74 MB Big Spruce confirm this
cost independently: no source cache 1.358 s, cold JSON cache 3.073 s, warm JSON
cache 2.554 s median. Cold cache writing alone took 1.707 s; warm reconstruction
1.694 s. Three fresh-process cache repetitions, one-core affinity; filesystem
cache was not flushed. Parent peak working set rose from about 156 MiB without
the cache to 307-324 MiB with it. Keep this separate from Rust gains. Initial
row discovery now bypasses this cache and avoids geometry normalization for
authored skeletons. Conversion cache policy is unchanged; compare a typed
replacement in a dedicated worker/stress-validated change. Evidence:
`<archive>/rust_conversion/results/measurements.json` and `RESULTS.md`.
Direct inspection also confirms lost UV/normal sharing: each 174,975-entry
array grows from 39,714 distinct canonical objects to 174,975 after JSON decode,
despite value equality. That defeats identity-based authoring format reuse;
warm Python writing rises from 0.255 s to 0.382 s. Preserve sharing or typed
buffers when replacing this cache, not only its JSON encoder.

Big Spruce triggered `0xC0000005` during generic JSON serialization and once
reconstructed a `Vector3` where a face-owner tuple was expected. Even successful
large-model serialization can cost more than XML parsing and normalization.
Proxy Mesh therefore uses its typed projection cache; Fracture Preview reloads
XML in a fresh worker. Normal conversion still uses the generic cache.

Do not restore this cache for Proxy or Fracture, or add another persistent cache
without registering it in `cache_maintenance.py`. Replace the generic format
only when a real conversion workflow justifies and stress-validates it.

Ordinary native opening now validates in Rust, returns compact facts and reuses
authored Wind data from the same discovery worker. The native DOM still holds
the XML input and a complete native tree: WorldTree peaks near 494 MiB in the
service measurement. Worker/import/IPC and UI application time remain visible
on medium trees. Leaf-only discovery still needs canonical geometry and Wind
retains synthetic-rig preparation; clustered grass has no measured total gain.
Legacy encodings/namespaces, nested Bones and structural tags inside
LeafReferences use Python; unusual numeric forms retain full LeafReferences.
Locations: `opening_xml.py`, `native/xml_reader`,
`discovery_service.py`, `wind_pipeline.py`. Deferred to preserve the validated
opening boundary. Next step: profile native DOM/traversal and worker startup
before proposing streaming or concurrency. Evidence:
`<archive>/rust_xml/RESULTS.md`; the earlier Python-only boundary is recorded
in `<archive>/xml_opening/RESULTS.md`.

Related:
- `src/xml_to_usda/canonical_loader.py`
- `src/xml_to_usda/worker_file_protocol.py`
- `src/xml_to_usda/proxy_source_projection.py`
- `tests/test_canonical_loader_cache.py`

## Validation gap: Experimental Rust kernels are not a packaged backend

This concerns the original normalization/transform prototype in
`<archive>/rust_conversion/`. The separate production XML opening reader and
numerical writer adapter now pass Package and real-result worker gates; the
writer also passed byte-identical baseline UE 5.7.4 import/build. See
`<archive>/rust_usda/RESULTS.md`.

`<archive>/rust_conversion/` is a source-only PyO3 prototype. Sample/model,
diagnostic and byte parity do not establish frozen DLL loading, cancellation,
native failure containment, concurrency safety or UE importer acceptance.
Normalization/transform integration remains deferred deliberately. Before
integrating those kernels, retain the FBX helper boundary and test their chosen
module in Package, real-result worker smoke and UE 5.7.x. A full Rust canonical
representation and a multi-threaded writer remain Unverified; measured loop replacements cannot establish their speed.

## Risk: Fracture native and viewport stability lacks broad operator confirmation

Status: Mitigated; native root cause partly unverified

Fresh workers contain Detailed Cuts native state. Qt uploads only from
`paintGL`, and Repeated Parts use hardware instancing. Packaged stress gates
pass, but earlier failures produced incomplete dumps and one current incident
still has ambiguous host/application ownership. Treat recurrence as a crash
investigation: retain build ID, worker stderr, and matching WER evidence before
changing code.

Do not restore a persistent Detailed Cuts worker, disk source-model cache,
callback-side OpenGL upload, or flattened instance geometry.

Related:
- [Encountered Crashes](encountered-crashes.md#cr-008---per-instance-opengl-command-loop-after-preserved-instancing)
- [Encountered Crashes](encountered-crashes.md#cr-011---intermittent-cross-process-access-violations-after-fresh-worker-isolation)
- `src/xml_to_usda/fracture_worker_subprocess.py`
- `src/xml_to_usda/qt_ui/viewport.py`

## Limitation: Detailed Boolean cuts need broader real-tree validation

Status: Partially verified

Preview/export, attachment ownership, normals, collision inputs, synthetic
geometry, SimpleTree, multi-stem cuts, and packaged stability are covered.
Unrelated SpeedTree assets and UE import/runtime behavior still need a wider
visual matrix.

Related:
- `src/xml_to_usda/boolean_fracture_prototype.py`
- `src/xml_to_usda/fracture_export_service.py`

## Limitation: Detailed ownership has no geometric answer outside the cutter

Status: Deliberate fallback

An eligible Repeated Part is classified geometrically only when its pivot
projects inside the cutter triangles. Outside that finite projection it keeps
skeleton ownership. Nearest-edge/global-noise extrapolation was rejected: on
Big Spruce it moved 230 parts where only 88 had cutter support. A remaining
visual defect requires an explicit source attachment-point contract.

Related:
- `src/xml_to_usda/boolean_fracture_prototype.py`
- `tests/test_boolean_fracture_prototype.py`

## Limitation: Detailed Cut cost grows with cut count and density

Status: Open performance limit

Prepared sessions substantially reduce repeat work, but cutter generation and
attribute transfer still scale with selected cuts and Cut Detail. Production
remains sequential: measured thread variants were neutral/slower, and Windows
spawn pools were slower while adding hundreds of MiB of child RSS. Revisit
parallelism only after removing its cold-start and serialization boundary.

Related:
- `src/xml_to_usda/boolean_fracture_prototype.py`
- [Experiments](experiments.md)

## Bug: FBX prototype replacement can fail before export

Status: Open

Rigid FBX replacement requires readable polygon and vertex-color data. ufbx
runs in the isolated helper, which retries remaining tasks with lower
concurrency after a native helper crash and fails loudly at one helper. Use a
rigid FBX with vertex colors; never infer replacement from XML `LOD/@Filename`.

Related:
- `src/xml_to_usda/fbx_adapter.py`

## Validation gap: ufbx output in UE 5.7.x

Status: Unverified

Real FBX fixtures, the packaged worker, and deterministic stress reads prove
the parser contract, but no UE 5.7.x editor import was rerun after replacing
the parser. ufbx may choose a different but valid triangle-corner ordering for
some quads. Import Twig/Fern as static payloads and Alder as a skeleton in UE
before declaring byte-identical USDA output; compare importer success, visible
geometry, material sections, and skeleton topology.

Related:
- `tests/test_ufbx_equivalence.py`
- `src/xml_to_usda/fbx_adapter.py`

## Validation gap: Fracturing in UE 5.7.x

Status: Unverified

USDA generation and dense-sample preview stability do not prove runtime piece
replacement. Likewise, `UCX_`/`UCP_`/`USP_` naming does not prove that the
USD/Interchange path attaches Fracture collision. Keep runtime replacement and
collision provisional until tested in a UE scene and destruction harness.

Related:
- `src/xml_to_usda/fracture_export_service.py`
- `src/xml_to_usda/fracture_collision.py`

## Validation gap: UDIM breadth

Status: Unverified beyond current samples

General and piece-local UDIM contracts are covered by automated tests and the
baseline sample, not a broad tree/shrub/grass UE matrix. Do not generalize that
evidence until material inspection covers representative real exports.

Related:
- `src/xml_to_usda/udim_resolver.py`
- `src/xml_to_usda/material_resolver.py`
- `src/xml_to_usda/assembly_resolution.py`

## Source investigation: Black Alder prototype scale mismatch

Status: Source corrected by operator on 2026-10-11; no converter scale change.

Observed 2026-10-11 in external `SK_Black_Alder_Field_Assembly_03.xml`.
`Mesh_2` / `SK_BlackAlderBranch_02` has `OriginalScale=26.6136` and 980
instances with scales 0.5–0.7243186. Its normalized prototype spans 26.025 m
on its longest local axis; the base mesh height is 6.608 m. Default Proxy
generation reproduces approximately 36 × 33 × 36 m bounds. The referenced
FBX contains local node scaling 100/100/100 and centimeter unit metadata.
The other XML prototypes span approximately 0.463 m and 0.231 m.

Cause of the SpeedTree/XML disagreement is **Unverified**; node scale/unit
handling during source preparation/export is a hypothesis. Proxy and inline
normalization share `_mesh_with_original_scale`, so this is not evidence for
a Proxy-only multiplier defect. A diagnostic in-memory division of only
Mesh_2 coordinates by 100 reduces Proxy bounds to about 4.7 × 6.2 × 4.8 m,
but does not establish the intended authored size. No source changes or
magnitude-based scale heuristic. Source correction was the next validation
step; see the operator confirmation below. Location: `normalizer.py`,
`proxy_source_projection.py`.

The operator re-exported the branch at the intended size and confirmed normal
Proxy geometry. The refreshed XML produces a Mesh_2 longest-axis span of
0.26025 m. The original source-export mechanism remains unverified.

## Fixed: Proxy silhouette retained an overwritten XML revision

Proxy Preview cached its original-tree comparison scene by XML path only.
Regenerating render geometry after re-exporting at that same path could keep
the previous blue silhouette. Disk Projection caching already uses file size
and nanosecond modification time; clearing disk caches does not fix this
in-memory mismatch.

Render and source-scene reuse now require the same resolved-path/size/mtime
signature. Regeneration after a file change clears the old comparison and
requests both results from one source load. Stale dialog callbacks cannot
re-cache an old mesh, stale previews cannot be exported, and worker results
are rejected if the XML changed during generation. Regression gate:
`test_proxy_cache_reuses_collision_but_reloads_overwritten_xml`.

## Validation fragility: Qt typography scale assertion in the full suite

On 2026-10-11, one full-suite run failed
`test_typography_roles_scale_without_resizing_approved_caption_controls[1.75]`:
the label font was 20 px instead of 35 px. The preceding full-suite attempt
passed this test; a subsequent complete Integration run also passed. Cause
is **Unverified**; investigate QApplication/QSS state across tests before
changing production typography. Deferred from the Proxy cache fix because
the failure was outside the changed workflow and did not reproduce in the
Integration layer. Location: `tests/test_qt_ui_theme.py`.

The identical 20-versus-35 px assertion recurred on 2026-10-18 during Source
Opening Facts consolidation: 669 tests passed and this one failed. A separate
theme/opening/Wind/Qt run passed all 76 checks without typography changes.
One subsequent complete rerun passed all 670 default tests.
The cause remains Unverified; retain this as test-state fragility, not evidence
of an XML-reader failure.

## Open: Ground Cover export can disagree with the visible Trunk checkbox

Observed 2026-10-11 in Black Alder Dynamic Wind JSON: `bIsGroundCover=true`
and all three `bIsTrunkGroup=false`, while the operator reports group 0 Trunk
checked in SpeedAssembly. `dynamic_wind.build_dynamic_wind_data` explicitly
clears trunk groups for Ground Cover, including operator-supplied groups;
`qt_ui/panels.py` restores the checkbox from persisted operator values.
UE 5.7 `DynamicWindImportData.cpp` copies SimulationGroups from JSON unchanged.
This is converter/UI policy disagreement, not evidence of UE dropping a flag.
Workaround for trunk behavior: disable Ground Cover, regenerate JSON, and
reimport it. Next step: resolve whether to preserve explicit Trunk with Ground
Cover or visibly disable Trunk under the current policy; do not silently
change the backend contract protected by `test_wind_pipeline.py`.

## Validation gap: Proxy Mesh visual and lighting quality

Status: Open

Proxy USDA import and Box/Capsule collision are confirmed. Distance-field and
low-cost shadow behavior are not. Density/QEM quality, component pruning, and
optional one-millimeter base-mesh welding also need comparison across sparse
trees, dense crowns, grass, and moss. These controls are targeted policies,
not general foliage/interior/shell zoning.

Proxy Preview `Silhouette Diff` currently compares rasterized geometry only.
It does not evaluate material opacity textures or UE masked-material clip
thresholds, so leaf cards appear as solid geometry. Blue means original-only
(Proxy too small); red means Proxy-only (Proxy too large). Treat it as a shape
diagnostic, not an exact UE shadow preview.

Keep QEM until representative comparisons justify a replacement. Do not infer
lighting usefulness or topology quality from successful import.

Related:
- `src/xml_to_usda/proxy_mesh_service.py`
- `src/xml_to_usda/mesh_pruning.py`
- `src/xml_to_usda/qt_ui/viewport.py`

## Limitation: Non-mesh LeafReferences transform space is unresolved

Status: Fail-loud for non-zero host transforms

Observed samples establish Object-local `LeafReferences` on mesh hosts and
equivalent local/world positions on zero-transform non-mesh hosts. No real
sample establishes a non-mesh host with non-zero `Abs*`. Normalization rejects
that shape rather than guessing. Extend the contract only from a retained real
SpeedTree export.

Related:
- `src/xml_to_usda/normalizer.py`
- `src/xml_to_usda/proxy_source_projection.py`

## Validation gap: Skinning Quality 2-4 in UE

Status: Code-mitigated; runtime cost and wider bindings unverified

Quality 2 adds a two-weight collar at child attachments; qualities 3/4 inherit
ancestor deformation for Base Mesh and Repeated Parts. Automated invariants
pass, but representative UE 5.7.x tests must confirm runtime appearance, GPU
cost, and importer preservation of three-/four-weight Part bindings.

Related:
- `src/xml_to_usda/skeleton_processing.py`
- `src/xml_to_usda/authoring_validation.py`
- `tests/test_skeleton_processing.py`

## Validation gap: Scattered Parts skeletal assemblies in UE 5.7.x

Status: corrected; tested grass output imports and animates normally in Unreal

The clustered and unclustered leaf-only samples now produce deterministic USDA
for Whole Mesh, Per Cluster Rigid, Per Cluster Skinned, and Per Instance Rigid.
Automated gates cover instance conservation, Base Mesh topology, deterministic
near-up skeleton frames, minimal skinned rigs, fixed two-weight width,
authoring diagnostics, and Wind Preview.
UE 5.7 rejected the first Whole Mesh output because all parts were baked while
the root still declared `NaniteAssemblyRootAPI`. The writer now emits ordinary
`UsdSkel` whenever no instances remain and reserves Nanite Assembly metadata for
outputs with a real `PointInstancer`. Operator validation now confirms that the
corrected grass output imports and animates normally in Unreal. The complete
four-mode clustered and two-mode unclustered matrix remains a release gate.

The first imported synthetic rigs disappeared exactly when crossing Animation
Min Screen Size. `r.InstancedSkinnedMeshes.ForceRefPose 1` and
`DynamicWind.UseSine 1` each restored the mesh. The generated joints were exact
Stage +Y, which becomes Unreal +Z; the UE 5.7/5.8 non-trunk Dynamic Wind shader
normalizes the zero vector `cross(BoneForward, +Z)`. Synthetic frames now use a
deterministic one-degree tilt with varied azimuths. A controlled Unreal test of
the current three-joint Whole Mesh, two coincident joints without a tip, and two
joints with a 1 mm offset showed identical animation. The no-tip/no-offset
topology is now authoritative and avoids unweighted joints.

The same disappearance was reproduced on a conventional Norway spruce whose
first six trunk joints were exactly Stage +Y. Bind/rest reconstruction,
skinning weights, instance bindings, and bounds were valid; remodeling the
whole tree with a one-degree tilt made Dynamic Wind work. Skeletal Assembly
resolution now detects the singularity and rotates the complete authored asset
one degree around its root pivot. This fix still requires an Unreal import gate
on the converter-generated corrected spruce; local structural validation alone
cannot prove Dynamic Wind runtime behavior.

Import all four clustered outputs plus both unclustered outputs. Confirm that
fully baked outputs import as ordinary Skeletal Meshes, rigid outputs import as
Nanite Assemblies, blade and joint counts match, materials survive, wind pivots
behave correctly, and zero-padded rigid bindings remain one effective influence.

External Unreal Reference prototypes remain fail-loud in Scattered Parts
skeletal modes because no geometry payload exists for the mandatory real Base
Mesh. XML and resolved FBX geometry are bakeable.

Related:
- `src/xml_to_usda/scattered_parts.py`
- `tests/test_scattered_parts.py`

2026-12-06: two full runs reproduced the typography failure while the isolated
11-test theme module passed. The fixture now assigns all typographyRole
properties before applying QSS to the host, avoiding reliance on
ensurePolished() to invalidate a previously cached selector. The unchanged
assertions pass in the complete run: 686 passed, 3 skipped. No production
font behavior changed. Exact historical cross-test trigger remains Unverified.
