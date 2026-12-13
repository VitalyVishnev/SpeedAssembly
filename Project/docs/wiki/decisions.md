# Decisions

## Export destinations and saved state, 2026-12-13

Reject source collisions and duplicate batch destinations before processing
the first tree. For Parts, strip only a USD file suffix. Preserve existing
directory names and dots in generated folders such as `Tree.v2_StaticParts`.
The Convert tooltip shows the selected destination, including the folder option.

Write each complete text payload to a unique file beside its destination,
close it and replace the destination only on success. A write failure keeps
the previous file. This guarantee applies to each file individually.
Worker IPC retains its separate cleanup rules.

## Experimental terminal joints are contact markers, 2026-12-07

Terminal Bones appends unweighted child joints at uncovered authored Bone End
positions for Force Based Skeletal USD. Existing skinning, joint indices and
simulation groups are preserved. A marker inherits the parent group and the
incoming taper when available. It represents the segment endpoint for a
patched solver that applies contact torque to the original parent joint.
See [the patch contract](ue59-push-capsule-terminal-pivot.md).

## Force Based USD radius profiles use representable intervals, 2026-12-07

At the USD boundary compare sample distances as `float32` in stage units and
again after Unreal's `float32` conversion to meters. For a shared distance,
keep the distal sample, except at zero where the start radius is preserved.
Reject a decreasing or collapsed profile before writing inconsistent arrays.

## Source winding check is advisory, 2026-12-06

Source discovery warns when all three explicitly indexed corner normals are
more than 120 degrees from the triangle's winding normal. Clear the warning on
source change and let export proceed. Never rewrite normals or corner order
based on shading diagnostics. SwordFern showed that an Unreal material's
World Space normal handling can change the appearance with the same geometry.

## Wind editing and structural facts have shared owners, 2026-11-11

Keep Main and Advanced as adapters over `wind_operator_state.py`. Stack edits
retain source-key settings; transfers between panels match exact joint
membership, not final group position. One acceptance rule checks session
version, source path, size/mtime and joint coverage. Final assignments require
a source revision; older display-only sessions remain readable. Main-panel
edits supersede saved final Wind Data, and ordinary operator autosave preserves
the Advanced session. Legacy/Force fields and Trunk flags remain independent.

`opening_xml.py` reads Source Structure; `source_extraction.py` owns its
interpretation. Named Bone/Spine facts replace Wind's dependency on private PVE
rows. Missing radius is an absent fact, not an invented value. Wind may retain
usable bones and warn for missing sections; PVE requires complete chosen-source
facts and selects Spine/Bones for the whole tree. Keep those policies separate.
Force Wind identities and sections share one query snapshot. Legacy's native
opening path, canonical models/caches and the native PVE exchange stay intact.

## Separate wind profiles with one export model, 2026-11-11

The UI defaults to Force Based 5.9. Legacy remains available for 5.7/5.8 and
5.9 Legacy mode. Backend requests default to Legacy for compatibility.
Inactive controls are hidden; switching preserves both profiles, including
independent Trunk flags. Group assignment is shared. Optional Force values use
`None` for no override. JSON writes the override flag; USD omits the attribute.
Neither export changes Unreal's global DynamicWind.Mode.

The Status selector is one 48 px pill with two exclusive halves, using the
conversion buttons' active/muted fills and shared dark outline. The Wind
header keeps its Legacy height in both profiles; Force Based hides the Legacy
global controls and vertically centers Skinning Quality. The actions stay put.

Incoming parent-to-joint links use the parent's section only when the child
start lies on that physical segment. Lateral connectors use the child's root
section, following PVE's branch-root convention, without changing topology.
Unambiguous geometric Spine matches supply taper; Bone Radius supplies a
constant section. Missing profiles warn and defer to Unreal's fallback.
JSON uses meters; USD uses stage units. Root aliases match the exported mesh.

UE 5.9.0 CL60351404 imported all 11 non-default overrides from USD and JSON
identically. Reimport with all overrides disabled cleared them in both paths.
D3D12 registration with Force and Push Capsule components produced valid modal
data for all 42 non-root bones of SimpleTree_01. Legacy output matches HEAD
byte-for-byte, SHA-256 `2c277bf48d0cbfd5f4d8b66ad97042bb5f14ba96698a2d3f1cb67e8fe69945c7`.

## Extended stress is separate from a normal full build, 2026-11-05

Required source checks plus the full Package gate define the normal full build,
including release preparation. The standalone 50-worker/10-UI-cycle stability
sweep is a separate extended repetition test, not an implicit release step.
Run it for an explicit extended-stress request or a justified repeated-state,
native-lifetime or viewport regression. Explain its scope/cost first. Preserve
its strict crash/retry behavior and the ordinary Package smokes.

The 0.6.0-beta.1 preparation added that sweep unnecessarily: it cost 37.49
minutes, versus about 4.5 minutes for source tests and Package. This clarifies
the current full-build contract and supersedes the blanket release-candidate
instruction in historical `raw/local-python-environment.md`. See
[Test policy](testing.md#full-builds-and-extended-stability).

## Durable experiments live outside the repository, 2026-10-18

Store research code, documents and useful evidence in
`D:/3D Personal/XMLtoUSD_miscFiles/SpeedAssembly_Experiments`, abbreviated
`<archive>/` in evidence references. Run generated geometry, caches, build
products and temporary process files in disposable scratch space outside that
archive. Retain compact measurements, environment details and hashes instead
of full generated outputs. Keep maintained conclusions in the wiki and working
production crates/tests in the repository. Source, Package and tests must not
depend on the external archive. `Project/experiments/` is retired. See
[Experiments](experiments.md) for retention and reproduction rules.

## Reuse Unreal acceptance for identical output, 2026-10-18

Operator instruction: do not repeat Unreal import when the final USD is
byte-identical to an accepted baseline. Compare hashes and keep referenced
payloads and import settings unchanged. Source/native/Package gates still
validate the changed execution path. Changed output or importer behavior needs
Unreal validation. This supersedes unconditional reimport for internal changes.

## Source extraction is shared by two projections, 2026-10-18

Architecture candidate 3 moves common source interpretation from private
normalizer helpers into `source_extraction.py`. Canonical and Proxy callers
request Object meshes, selected-LOD prototype meshes and host Repeated Parts.
Skeleton and narrow opening placement/count queries share the same owner.
Projection composition, prototype identity, missing-data diagnostics and
material fallback stay with their callers. Proxy skips UV/normal/color reads;
canonical diagnostics retain mesh, spine, then part order per Object.

Preserve Python float precision, root BoneID=-1 mapping, sibling-block/global
instance order and the fail-loud non-mesh host placement rule. Proxy keeps
schema-4 float64 NPZ storage with pickle disabled. Its cache intentionally omits
material sections and does not promise complete dataclass round-trip equality.
No cache invalidation, UI setting, generic backend framework or Rust extraction
port belongs to this refactor. A native adapter needs profiling and a concrete
implementation first. This change makes no performance claim.

This page stores active project contracts. Rejected or superseded approaches live in [experiments.md](experiments.md). Current limitations and bugs live in [known-bugs.md](known-bugs.md).

## USDA numerical serialization has one owner, 2026-10-18

Architecture candidate 2 moves numeric payload iteration and chunk joining from
`usda_authoring.py` into `usda_numbers.py`. Keep scene authoring, scalar/matrix
fields, validation, canonical models, FBX loading and publication unchanged.
Rust accelerates object-vector and packed float32/int32 arrays; source-only
setups retain the previous Python implementation, including float64 packed data.
Frozen builds require the native module and API version 1. A broken extension
or native formatting error must propagate, never silently retry in Python.

Retain CPython `PyOS_double_to_string` with `g`, precision 6, flags 0 for exact
`%g` text. Keep the GIL during these calls and borrowed-buffer access. Do not
claim this implementation runs concurrently without the GIL. Bound FFI results
to 4096 values; acquire buffer leases only during consumption and release the
iterator in `finally`. UV value caching spans the entire packed array and keeps
the first signed-zero spelling; NaNs bypass the cache to match Python equality.
Primary/secondary UVs have separate caches. Streamed sinks check cancellation
between bounded writes and retain existing partial-file cleanup/publication.

The original `<archive>/rust_conversion/` remains isolated, including its
normalization/transform kernels. Its Python control explicitly disables the
production adapter so comparisons remain valid. Build both production crates
through `build_rust_extensions.ps1`; the XML-only command remains compatible.
No user backend selector, version bump or release publication is introduced.

## Source Opening Facts own reader coordination, 2026-10-18

`opening_xml.py` owns native/Python selection, native projection recovery,
canonical opening classification and authored Wind identity reading. Its two
views return complete `SourceOpeningFacts` or authored Wind joints. Partial XML,
projection flags and optional native scalar collections stay private.
`discovery_service.py` merges those facts with persisted settings and preserves
the existing source worker result. `wind_pipeline.py` owns Dynamic Wind JSON
output and the existing synthetic-rig resolution when authored joints are absent.

Keep native safety checks, import/version errors, source-only Python fallback,
canonical normalization/placement rules, invalid-Generator error ownership,
manual rereads and fresh-worker lifecycle unchanged. Rust exchange format is
unchanged; this consolidation does not establish another performance gain.
Numerical serialization has its own owner and native adapter in `usda_numbers.py`.

## Rust XML opening and one-result Wind reuse, 2026-10-18

The operator requested Rust reading after accepting Python baseline `2621bd2`.
`native/xml_reader` is the default packaged opening backend, separate from the
unintegrated normalization/writer experiment. Pin Rust 1.85.1, PyO3 0.23.5 and
roxmltree 0.21.1; build through `scripts/build_xml_reader.ps1` and the ordinary
Package gate. The user does not install Rust to run the EXE or select a backend.
Source setups without the extension retain Python. Frozen builds require a
present extension with `API_VERSION = 1`; failed native imports/API mismatches
must report errors, not silently degrade.

Rust validates XML, DTD/entity rejection, byte/depth/packed-value/instance/face
budgets before discarding geometry. It returns compact structure/bones plus
material/prototype/count facts. Keep source-axis mapping, skeleton orientation,
ambiguous placement rejection and persisted row merging in the existing Python
owners. Missing usable rest poses reload full XML before Scattered Parts
classification. Skeletonless sources receive full canonical data directly.
Legacy encodings, namespaces, nested Bone elements and structural tags inside
LeafReferences use the canonical reader;
unusual numeric spellings retain full LeafReferences for Python interpretation.

The discovery worker also receives authored Wind data from that same snapshot,
using the opening module's shared bone extraction and `build_dynamic_wind_data`. Request
Ground Cover explicitly. Consume the returned data only for the current input
and matching Ground Cover, through the existing UI completion callback. Invalid
Generator metadata does not erase valid source rows: defer its error to the
existing Wind refresh. Leaf-only synthetic rigs and incompatible results retain
their separate Wind path. Manual refresh still rereads the current source.
Preserve the CR-013 fresh-worker threshold and cancellation; do not keep a
persistent native worker or add another model cache. Full conversion loading,
FBX and USDA authoring are unchanged. Evidence: `<archive>/rust_xml/RESULTS.md`.

## Initial XML discovery projects facts without a geometry cache, 2026-10-17

Opening an XML file reads one document through the existing hardened reader.
Reuse it for material/prototype rows and missing Generator groups. Normalize the
authored skeleton through the conversion helper, preserving source-axis mapping,
missing-end inference and +X orientation for vertical-joint warnings. A nonempty
normalized skeleton excludes Scattered Parts; count its instances through the
canonical LeafReferences payload reader without constructing geometry or instance
transforms, retaining ambiguous position-space rejection. Geometry normalization
and validation remain mandatory at conversion. Its internal exclusion reason is now `skeleton is present`, even
when a base mesh would also exclude it. That reason is not displayed by the UI.

Without a normalized skeleton, perform full canonical normalization on the same
document before Scattered Parts classification. Tag presence is not proof of a
valid mesh, hierarchy or cluster. Initial discovery never reads or creates the
generic full-model JSON cache. Conversion and FBX cache policies are unchanged;
leaf-only Wind inspection can still use its existing canonical fallback.

This restores the intent of raw `ARCHITECTURE_IMPROVEMENT_PLAN.md`, Phase 5,
which explicitly rejected heavy normalization on every UI discovery. Later
Scattered Parts and strict-vertical warnings require canonical structural facts,
but do not justify building all geometry for an authored skeleton. Keep XML
budgets, DTD/entity rejection and the CR-013 fresh-worker boundary at 5 MiB.
See `<archive>/xml_opening/RESULTS.md` for measured costs and remaining reads.

## Rust conversion evaluation stays outside production, 2026-10-17

The operator requested a performance experiment, not a runtime migration.
Keep its Rust/PyO3 build and process-local adapters in
`<archive>/rust_conversion/`; do not add application dependencies or persisted
backend choices. Retain XML safety checks, canonical/resolved models, staged
validation, scene authoring, FBX loading and worker boundaries. Compare complete
real conversions, including FFI, final file publication and cache costs, with
byte-identical output and diagnostics. Profile timings locate work but must not
serve as Python/Rust speed comparisons because cProfile overhead is asymmetric.

An integrated alternate build still needs the Package/native-worker gates and
UE 5.7.x validation. Source benchmark parity alone does not approve it.

## Interactive Tree thresholds and equivalent forks, 2026-10-13

Follow-up operator polish: Tree is the primary automatic selection; retain XML
labels and saved choices. Stable keys remain xml / auto_tree / auto_pve / auto,
with Skeleton Order last. Classification direction overrides do not change
display guide directions. Numeric units belong to values; fork policies have
separate tooltips. Wind error popups explain known failures, retain the filename
and omit traceback; raw diagnostic evidence stays in logs.

Shared bone strokes render as one opaque unlit GPU batch with hardware depth,
above meshes. CPU projection is vectorized; picking compares local depth. Wind
AO only marks strict interior crossings of unrelated bones, never serial joint
contacts or parallel proximity. Shader work is capped at eight crossing centers
per bone. Wind shading defaults on with strength 50% (range 0-100%) and radius 1.20
(range 0-3); one radius unit = screen-height/120
(12 physical pixels at 1440p, independent of DPI). Settings persist separately
from groups/exports. Cache geometry, projection, shadows and GPU payloads apart;
keep sparse annotations separate. Profile rotating complete frames, including
GPU completion, against the 16.7 ms realtime budget before delivering renderer
changes. Source preprocessing timings alone are not a viewport performance gate.

Tree defaults to Keep parent level for comparable daughter subtrees. All
semantic thresholds are editable; Advance together and previous continuation
remain explicit choices. Prepare both direction models and subtree/root metrics
once, then classify in one forward pass. Retain uploaded mesh vertices and
update instance tints/bone overlays. Preserve manual layers/camera; debounce
persistence. Settings use the existing Wind session, with no rig or JSON schema
change. Non-Trunk same-group fork export remains rejected and is reported in
preview. The grouping policy does not authorize invented independent-chain
metadata or automatic Trunk flags. See [Tree hierarchy](wind-tree-hierarchy.md).

## Decision: Application files live in `Project/`

The repository root contains only `Project/`, `.github/`, `.gitignore`,
`README.md`, and `LICENSE`. Source, tests, samples, packaging metadata, and
documentation move together so their internal relative paths remain valid.
The local `.venv310/` stays at the repository root; build/test/preview helpers
resolve it one level above the project directory. Reinstall editable packages
after moving an existing checkout. Build products are generated in `Project/`.

The public README links to project assets. `Project/README.md` owns developer
setup and Python package metadata. `Project/LICENSE` matches the root license
and supplies self-contained Python distributions and release archives.
GitHub Pages automation stays in root `.github/` and builds from `Project/`.
Local development settings and runtime logs are excluded from version control.

## Decision: External FBX diagnostics are read-only and non-blocking

Advanced Wind Settings may load an FBX rest mesh, skin clusters, weights, bind
records, and bone frames for viewport diagnostics. It must not normalize,
reorient, rescale, or rewrite that source. Display Transform remains
viewport-only. Diagnostic findings do not block Dynamic Wind JSON generation;
source-rig corrections belong in the DCC followed by a fresh export. Structural
export ambiguity fails loudly because the JSON could not identify every
RefSkeleton joint exactly once.

The external FBX model mirrors the UE 5.8 default Ufbx import profile before
the user sees or groups it: UE joint inclusion and hierarchy, default bind-pose
priority, Interchange joint-name sanitation/collision suffixes, and the Ufbx
left-handed Z-up centimeter conversion. That canonical projected model is the
only source for viewport selection, group persistence, and JSON. Do not retain
raw source names and add a JSON-only rewrite seam. Changed importer settings or
a reused Skeleton Asset are outside this profile and must be checked with the
UE-side RefSkeleton dump.

## Decision: SpeedAssembly is MIT-licensed

SpeedAssembly original source and documentation are available under the MIT
License: unrestricted personal and commercial use, modification, and
redistribution with preservation of the copyright and license notice.
Third-party code retains its own license. Every public release ZIP includes
`LICENSE`, `THIRD_PARTY_NOTICES.md`, and the vendored `ufbx-LICENSE`; the About
dialog and README expose the same status. The bundled ufbx source is dual
MIT/public-domain and retains its upstream license and pinned provenance note.
Do not claim licenses for input FBX assets, which remain the property of their
respective owners.

## Decision: FBX parsing uses a vendored ufbx C bridge

`xml_to_usda._ufbx` compiles the official ufbx v0.21.3 C source pinned at
`83bc7cf44f76bc8622de63b809a42b5d557cd733`. `fbx_adapter.py` owns the small
Python contract and receives only serializable geometry or skeleton facts.
The existing isolated FBX Helper remains the native crash boundary.

Rigid imports reject animation and skin deformers, preserve world-space points,
triangulated topology, per-corner UVs, control-point colors, and deterministic
material sections. Real fixtures prove payload/skeleton equivalence; the
581 MB BigBranch reads deterministically in 5.58–5.62 s versus 72.61 s for the
former implementation. Do not add a third-party Python ufbx wrapper.

Related files:
- `src/xml_to_usda/_ufbx.c`
- `src/xml_to_usda/fbx_adapter.py`
- `src/xml_to_usda/vendor/ufbx/UPSTREAM.md`
- `tests/test_ufbx_equivalence.py`

## Decision: Public standalone identity is SpeedAssembly

The distributed executable is `SpeedAssembly.exe`; the release archive is
`SpeedAssembly_release.zip`; the Qt application title, Windows application ID,
runtime settings/cache root, diagnostics archive, package help, and current
operator-facing documentation use `SpeedAssembly`.

The release ZIP contains `SpeedAssembly.exe`, `LICENSE`,
`THIRD_PARTY_NOTICES.md`, `licenses/ufbx-LICENSE`, and
`examples/SimpleTree_01.xml`. Keep
`build_info.json` beside the local package for diagnostics, but do not
distribute it; a concise HTML quick-start may be added to the archive later.

The internal Python package remains `xml_to_usda` so existing source imports,
worker commands, and file-format contracts remain stable. Legacy
`XMLtoUSDAWorker.exe` references are retained only for cleanup of obsolete
sidecar releases.

The baseline import workflow has been manually confirmed in UE 5.7 and UE 5.8.
Proxy Mesh exists as a companion Static Mesh for collision, distance-field, and
lower-cost shadow workflows; import confirmation does not by itself validate
lighting quality.

## Decision: Release versions are independent of build attempts

Root `AGENTS.md` contains the agent instructions and is intentionally Git-ignored.
The persistent contract is: full builds run required source checks, Package,
packaged contracts, and real-result smoke without changing the version or
uploading to GitHub. Only an explicit version-change request assigns a candidate;
rebuilds keep it fixed. Choose the next version from all changes since the last
published release: compatible fixes use PATCH, new capabilities use MINOR,
incompatible public-contract changes use MAJOR after 1.0 and MINOR before it.
Use numbered alpha/beta/rc suffixes and `v`-prefixed tags; release-stage changes
require operator instruction and validation.

Requested GitHub release work stops at a draft, even if phrased as publication.
The operator reviews and publishes manually. Match the version/tag to the exact
clean source commit available on GitHub, upload the validated Package ZIP, and
verify the downloaded attachment's SHA-256. Published tags/assets are preserved.
Use title `SpeedAssembly v<version>` and Pre-release for alpha/beta/rc.
Descriptions contain only a short Markdown bullet list of user-visible changes
since the last published release, without headings or extended explanations.

`src/xml_to_usda/version.py::__version__` is the single editable release version.
Setuptools derives Python metadata from it and normalizes prerelease spelling;
the app, Windows version strings, and GitHub tag retain the supplied spelling.
An explicit version such as `0.5.0-beta` takes precedence over the default numbered
suffix convention. The top bar/native title and About show the version; source
previews add DEV. Package embeds commit/time/dirty identity in the EXE, includes
it in diagnostics, and exposes `--build-info PATH` without starting Qt. Unreal
compatibility and build identity remain separate from the visible version.

## Decision: Public user documentation is an isolated MkDocs site

Public operator documentation lives only in `docs/user/`. MkDocs Material
builds that directory through `mkdocs.yml`; the GitHub Pages workflow publishes
the generated static `site/` artifact independently from application releases.
`docs/wiki/`, `docs/raw/`, drafts, templates, and local Obsidian state must not
enter the public artifact.

Documentation dependencies are pinned in `requirements-docs.txt` and remain
outside the application runtime and packaged EXE. Local authoring uses the
canonical `.venv310` environment and `scripts/preview_documentation.cmd`.

Light mode defines the article geometry at every responsive breakpoint. Dark
mode changes colors only; article padding, borders, width, and text wrapping
must stay identical. Desktop search uses the bundled Qt control radius of
18 px, including its results panel; mobile search keeps Material's full-screen
layout. Back to Top is centered with auto margins without a CSS transform so
its text does not depend on hover to be rasterized clearly. Validate site-only
style changes with `mkdocs build --strict` and browser checks, independently
from Qt executable packaging.

Article transitions use Material's `navigation.instant` and its delayed progress
indicator. Keep navigation, history and scroll handling in the theme. The small
`docs/user/assets/javascripts/navigation.js` preloads only article HTML through
the browser HTTP cache after 100 ms of mouse hover or keyboard focus. It cancels
obsolete speculative work, keeps at most one speculative request, and lets a
fetch of the clicked article finish. Touch hover and Save-Data skip preloading.
Do not add an application cache or eagerly fetch article images.

Material 9.7.7's built-in prefetch uses `exhaustMap`, which drops new hover
requests while the first one loads. It is deliberately disabled. The i18n
plugin's automatic Material configuration assumes full page loads; disable that
integration and explicitly configure theme language and ENG/RU entries instead.
`overrides/main.html` resolves alternate destinations from i18n's file map,
and `navigation.js` refreshes retained header links from the new page's head.
Locale transitions, including search results, reload the shell so `html.lang`,
search labels and theme translations remain correct. Static links work without
JavaScript. Run the bilingual build check and browser navigation gate when
changing this contract; see developer setup and Experiments for timings.
The static checker reads MkDocs paths/site URL and checks both header links and
head alternates. Pages runs the existing navigation gate with 240 ms server
latency before artifact upload. Playwright is pinned and locked under
`scripts/`, outside application dependencies; CI installs its Chromium build.
Performance measurements remain separate from the publication gate.

Contextual application help will target explicit stable anchors such as
`workflows/proxy-mesh/#density-resolution`; heading copy may change without
removing an anchor already used by a released application.

The current Qt help links are explicit entries in `qt_ui/documentation.py`.
Documentation opens the public site home in the system browser. Circular 24 px
question buttons open the Proxy Mesh and UDIM workflow pages, with hover/focus
highlighting and action-specific tooltips. Add destinations only for existing
articles registered in `mkdocs.yml`; do not infer URLs from control captions.
UDIM help is shared by Materials, Prototype Preview/Edit, FBX slot rows, and
Fracture Cap material controls. New public articles require site publication
before their application links become usable.

Heading permalink symbols are disabled through `toc.permalink: false`.
Keep heading IDs and table-of-contents links for section navigation.

Overview articles explain artist tasks and visible results in familiar terms.
Keep workflow-specific technical limits in their dedicated guides. Use
plain language and the Google Developer Documentation Style Guide for
concrete procedures. The supported-workflows table lives inside
`overview/what-is-speedassembly.md` rather than a separate overview page.
Public guides use neutral wording or the maintainer's first person, never
third-person phrases such as "the author" or "in the author's tests".
Add every new user article to `mkdocs.yml` navigation as soon as its first
draft exists so the author can review it through the local site preview.

The short format primer is `docs/user/wiki/xml-usd-usda-json.md`. It explains
SpeedTree Raw XML as source exchange, USD as scene description, USDA as its
inspectable text encoding, and Dynamic Wind JSON as separate response metadata.

The Unreal import guide is `docs/user/workflows/unreal-import.md`. Its grouped
settings table is operator-approved, not a blanket diff from native defaults.
Require Wind_TransformProvider on the Blueprint component and PCG template
before vegetation generation in this workflow. The UE 5.7 provider-less PCG
crash has operator-confirmed cause/workaround, supplied assertion evidence,
and matching source allocation/check logic; see CR-016. Exact failing offset
and UE 5.8 reproduction remain unverified. Keep that distinction out of the
public instructions except for the version scope.

The basic conversion guide is `docs/user/workflows/basic-conversion.md`.
Keep Wind JSON settings distinct from geometry skinning: group controls,
Ground Cover, and Gust Attenuation are JSON; Skinning Quality is authored in
USDA and requires reconversion to change. Proxy is recommended when needed,
not a required main-conversion step. Use the latest author-supplied Object Path
and `/Game/` material screenshots, not the earlier Package Path/plugin examples.
Public navigation order is Overview, Basic workflow, Workflows, Wiki.
FAQ is temporarily hidden from navigation and excluded from the build/search;
its source remains at troubleshooting/faq.md for later publication.
Preview-window parameter documentation lives in a collapsible table
inside each workflow article, not separate parameter-reference articles.
Proxy parameters moved to workflows/proxy-mesh.md with their anchor IDs;
incoming FAQ links were updated and the old reference page was deleted.
No current application code targets that old page. Pipeline overview follows What is SpeedAssembly
under Overview and retains its `concepts/pipeline-overview.md` address.
Basic workflow covers Unreal preparation, SpeedTree preparation, conversion,
and Unreal import. Workflows hosts feature guides such as Proxy, UDIM, and
preview windows. The empty Parameter reference navigation group was removed. Quick Start
was deleted on operator request; Getting Started and Concepts navigation
groups were removed, and incoming Quick Start links now use Basic workflow.

The Unreal preparation guide uses the same UI setup for UE 5.7 and 5.8:
Nanite Foliage plus Dynamic Wind, Procedural Vegetation Editor, and Interchange
OpenUSD. Plugin display names and the Nanite Foliage restart requirement were
checked against both local engine source trees. This documents the operator's
project setup, not a claim that every plugin is required by every export mode
or that engine behavior is identical between versions.

Related files:
- `mkdocs.yml`
- `requirements-docs.txt`
- `.github/workflows/documentation.yml`
- `docs/user/`
- `scripts/preview_documentation.cmd`

## Decision: English originals own public documentation

Write all new or updated user documentation in English first. Unsuffixed
`docs/user/**/*.md` files are authoritative; sibling `.ru.md` files are
translations only. Resolve content disagreements against the English original.
Review an existing translation when its original changes. Preserve technical
identifiers, UI labels, explicit anchor IDs, and logical link/image paths.

ENG is the site default at the existing URLs; RU lives under `/ru/`.
Pinned `mkdocs-static-i18n` handles locale builds, navigation, contextual
language links, assets, and search. Small Material overrides provide visible
ENG/RU header links and mark missing translations with a Russian notice while
showing the English content. No browser-language detection or saved preference
redirects the English entry point. Engineering wiki/raw sources stay private.

The operator approved the language-switching preview on 2026-10-07 and
requested translations of all user articles. Russian copy uses familiar 3D
artist language: retain workflow, pipeline, pivot, viewport, skinning, bounds,
distance fields, shadow proxy, and exact UI labels in English. General
descriptions may adapt naturally; procedures, structure, limits, numbers,
formulas, and technical identifiers stay close to the English source.
Describe Fracturing as creating static pieces for destruction in Unreal.
Describe Proxy Mesh as a simplified companion mesh rather than through formal
"computational cost" wording. Hidden FAQ translations stay excluded.
Validate changes with strict MkDocs build,
`scripts/check_documentation.py`, and browser review. The Pages workflow tracks
theme overrides and runs the same generated-site check before upload.

The generated-site check validates every internal link and HTML fragment as
well as locale routing, images, and translation anchor parity. Basic workflow
links to relevant Workflows articles; first file-format mentions link to the
format Wiki and repeated-part authoring links to Choosing what to instance.
All 14 published English articles have Russian translations as of 2026-10-13.
The operator approved Scattered Rig and Assigning materials for publication,
including their Russian translations and supplied images. Both are in site
navigation; the existing Pages workflow deploys after a push to `master`.

## Decision: Tests are organized by system contract and execution boundary

Core tests protect fast deterministic invariants with synthetic fixtures.
Integration tests cover source workflows plus worker/Qt request transport.
Packaged tests prove the frozen executable boundary and must validate actual
geometry results. UE import validation stays manual and separate from pytest.

Simple Tree is the normal workflow fixture and the three-trunk variant owns
multi-stem/stump behavior. Big Spruce is not a general regression fixture: use
it only for measured scale/performance or packaged stress. See
[Test Policy](testing.md) for the contract map and commands.

## Decision: Fast UI previews are source-backed and separate from releases

Low-risk UI iteration uses `build_qt_gui_exe.cmd -Quick` after relevant tests.
It performs an import check and writes the source-backed launcher
`dist-preview/SpeedAssembly_preview.cmd`. It deliberately skips PyInstaller,
packaged contracts, the release ZIP, and smoke, so it must never be treated as
evidence about frozen behavior or as `dist-next/SpeedAssembly.exe`.

The full `-Package` gate remains mandatory for importer-facing/backend work,
worker and cache lifecycle, FBX/USD/OpenGL/native boundaries, packaging or
dependency changes, packaged-only failures, native crashes, and releases.
Ordinary UI defects and visual polish iterate in Quick until the operator
approves the final UI, then receive one full Package gate. Defects unique to
frozen/native execution validate each candidate with Package.

On Windows, Package builds must not trust the host dependency-search `PATH` for
ICU. Generate the PyInstaller spec, remove collected `icu*.dll` entries from
the post-Analysis binary list, and fail if the final package TOC still contains
one. PySide6 6.11 resolves the Windows system ICU; an unrelated Poppler ICU
with the same filename produces a `QtCore` procedure mismatch in the frozen
executable. Do not bundle a System32 copy or bypass the packaged smoke.

## Decision: Detailed Boolean Fracture is the production cut backend

Detailed Cuts in preview and export share connectivity-first `manifold3d`; standalone prototypes only diagnose that backend. The flat plan identifies the connected branch shell; valid degree-two loops are closed, provenance distinguishes temporary closures from cutter caps, and deterministic simplification lets child and parent reuse opposite-wound cap topology.

When several disconnected child-subtree shells cross one cut plane, select the
unique shell with the strongest face ownership by the cut bone. Descendant twig
shells with only transition faces owned by that bone remain untouched in their
planned child piece. Equal strongest evidence remains an explicit error.

Scale requested noise uniformly to the first physical terminal, branch, or allowed bend, reserving one lattice edge. Preserve source-triangle provenance for barycentric UV/color/material/skin transfer; caps use planar cutter UVs, boundary-ring attributes, and explicit tags.

Multi-cut stays sequential: oneTBB already parallelizes internally, Python does
not release the GIL, and 1/2/4-process gates lost at 37 independent cuts while
raising RSS. Revisit only after eliminating serialization/startup, with speed,
RSS, exact-result, and packaged-stability gates.

Prepared sessions are scoped to one window/job. Share source analysis,
triangulation, and connectivity; keep closure/provenance/closed Manifold
immutable per cut; noise rebuilds only cutter/results. Reuse only identical
`FractureCutSite` plus cutter settings, never joint name alone. A changed plan
creates a session, although new stump/branch cuts may reuse unchanged results.

Evaluate same-shell cuts in plan order against the current resolved-parent piece;
keep intersections with parent and assign complements to child. Missing parent
region fails loudly. Distinct cutter provenance preserves cap attribution.
Preserve source normals; harden every source/cap perimeter and cap edges at
dihedral >=90 degrees in authored mesh data. Resolve deepest piece ownership by
one parent-chain walk, shared by Preview, Export, and Boolean preparation.

Repeated Part ownership starts from skeleton binding and only ancestor segment
cuts. Flat mode uses physical-bone projection and `segment_t`; nested pivots
climb parent pieces. Detailed mode uses the already-built matching cutter by
barycentric height, deepest first. No second cutter/noise field. No intersection
keeps flat ownership; never borrow a nearby edge or sibling surface.

An automatic cut may claim an immediate-parent face only with positive child-
subtree influence; centroid projection chooses its side. Parent-only and sibling
collars stay parent-owned. Derive eligibility once per face for flat and
Detailed paths. One topology/attribute/collision/part-ownership contract serves
preview and export.

## Decision: Manual cut `t` is measured on the physical child bone

SpeedTree hierarchy edges may be connector links from a trunk or parent branch to the start of a child branch. They are not necessarily the physical bone displayed for that child.

Keep the token format `parent->child@t`, but interpret `t` on `child.bind → child.bind_end`. Use `parent.bind → child.bind` only when the source has no `bind_end`. The planner, preview overlay, exact Fracture Geometry, and Boolean prototype share this contract. Manual spatial ownership is limited to the child subtree plus local faces owned by the immediate parent; sibling branches sharing that parent must never enter the cut piece.

## Decision: Skeletal assembly remains the primary contract

The project now supports both skeletal and static assembly export shapes.

Keep `skeletal_assembly` as the primary importer-facing contract. Treat `static_assembly` as a supported secondary mode.

The project goal is still the skeletal vegetation pipeline, and UE behavior for that path is the highest-value validation target.

Static-mode simplifications must not erase locality for skeleton, binding, or part-skeleton rules.

Related files:
- `docs/raw/ue_import_contract.md`
- `docs/raw/workflow_status.md`

## Decision: Static Assembly Parts is a prototype-library export

Status: Active; operator-validated in Unreal

`static_parts` uses the same resolved prototype set and output-directory rule
as `skeletal_parts`, then writes one USDA per prototype. Inline XML and FBX
payloads become a root `Xform` with one `SM_`-prefixed static `Mesh`. The file
contains no Assembly Root API, Base Mesh, PointInstancer, skeleton, skeletal
binding, or instance transforms. Explicit Unreal asset reuse remains a pure
external-reference prototype because no geometry payload exists to bake.

This is not Fracture export: it neither clips the Base Mesh nor creates one file
per Fracture Piece. It exports each unique Repeated Part prototype once.

Manual operator validation confirmed that the standalone static parts import as
expected and that a full Static Assembly using those imported assets through
Unreal Reference imports normally.

The main UI shows the `Create Parts Folder` checkbox only for Skeletal Assembly Parts and
Static Assembly Parts. It is enabled by default to preserve the isolated-output
workflow. Enabled output directories are named `<OutputStem>_SkeletalParts` or
`<OutputStem>_StaticParts`; disabled writes the prototype files directly beside
the selected Output USDA. This is path routing only and does not change USDA
authoring.

For either Parts mode, if every discovered prototype uses Unreal Reference,
the UI does not start an empty conversion. It reports `Nothing to export` in
the existing status card without opening an error dialog.

Related files:
- `src/xml_to_usda/conversion_orchestrator.py`
- `src/xml_to_usda/usda_authoring.py`
- `src/xml_to_usda/qt_ui/window.py`
- `tests/test_export_modes.py`

## Decision: The canonical model is source-normalized

The project works from observed SpeedTree XML, not from a public XML spec.

Treat the canonical model as normalized source facts, not as a skeletal-only authoring model.

Static assembly and skeletal assembly both need the same normalized source interpretation.

Authoring mode is chosen after normalization, not inside raw XML traversal.

Related files:
- `docs/raw/speedtree_mapping.md`
- `docs/raw/DECISIONS.md`

## Decision: Mesh-bearing Object LeafReferences use Object-local positions

Observed SpeedTree Raw XML may place `LeafReferences` beside the enclosing
Object's `Points` and `Triangles`. In that shape, both mesh points and repeated
part positions are Object-local and must receive the same `Object/@Abs*`
translation during normalization. Apply this once in the shared Repeated Part
builder used by canonical conversion and Proxy Source Projection; do not infer
position space from hierarchy depth, Object names, instance count, or bounds.

An Object with zero `Abs*` remains unchanged. A non-mesh LeafReferences host
with non-zero `Abs*` is currently ambiguous and must fail loudly until a real
SpeedTree export establishes its transform contract. Source-model and Proxy
Source Projection cache schema versions must change with this normalization
semantic so stale positions cannot survive an application update.

Evidence:

- `SK_Willow_Assembly_12.xml` contains 1,086 mesh-bearing hosts with non-zero
  `Abs*` and 7,894 local repeated-part positions.
- Object-local LeafReferences bounds match their sibling local mesh bounds;
  applying `Abs*` aligns both in world space.
- The shortened Willow, Simple Tree, and three-trunk samples have zero `Abs*`
  on their non-mesh LeafReferences hosts and remain unchanged.

Related files:
- `src/xml_to_usda/normalizer.py`
- `src/xml_to_usda/proxy_source_projection.py`
- `src/xml_to_usda/canonical_loader.py`
- `tests/data/leafrefs_on_branch_levels.xml`

## Decision: Resolved assembly is the seam between source facts and operator intent

Prototype replacement, explicit material choices, output naming, and export mode all depend on caller intent.

Keep a resolved authoring model between canonical source facts and USDA authoring.

Source facts and operator intent have different lifecycles and failure modes.

Request-specific behavior stays out of normalization.

Related files:
- `docs/raw/ARCHITECTURE.md`
- `docs/raw/DECISIONS.md`

## Decision: Validation is staged

Different invariants belong to source interpretation, request resolution, or USDA authoring.

Use source validation, resolution validation, and authoring validation as separate stages.

The stages have different inputs and different failure modes.

Tests and failures stay closer to the invariant that owns them.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/ARCHITECTURE.md`

## Decision: Test density is practical, not exhaustive

The test suite already protects many conversion, UI, runtime, and importer-contract paths. During experimental work, repeatedly adding or rewriting tests for every small attempt slows implementation and can encode temporary behavior before the operator has confirmed that the feature works.

Keep existing tests, but add new tests selectively. New modules, public contracts, stable feature behavior, and importer-facing invariants need focused regression coverage. Simple edits, UI polish, documentation, mechanical cleanup, and intermediate experiments should usually rely on relevant existing checks until the behavior is accepted.

Tests should protect completed intent and dangerous contracts, not mirror every implementation step. Prefer broad intent-level tests that catch meaningful breakage; when they fail, inspect the code to locate the exact cause.

Contributors should not treat every small code change as requiring a new test. For experiments, prove the behavior with the smallest useful manual or focused check first, then freeze the accepted behavior with a compact regression test.

Related files:
- `docs/raw/test_tiers.md`
- `docs/raw/test_suite_map.md`

## Decision: Repeated Part is source-level, Assembly Part is authored

`LeafReferences` are source records, while `PointInstancer` emits authored repeated geometry.

Use `Repeated Part` for source-level repeated geometry and `Assembly Part` for authored repeated geometry.

Source terminology and authored terminology serve different layers.

Static and skeletal exports can share the same source facts without sharing the same importer contract.

Related files:
- `docs/raw/GLOSSARY.md`
- `docs/raw/DECISIONS.md`

## Decision: Attachment is source/resolution, Skeletal Binding is authored

Source placement facts such as `BoneID` are not yet authored USD skeletal binding arrays.

Use `Attachment` for source or resolved placement relationships and `Skeletal Binding` only for authored USD binding.

Static assembly can interpret source placement without authoring skeletal binding.

Binding bugs and placement bugs stay distinguishable.

Related files:
- `docs/raw/GLOSSARY.md`
- `docs/raw/DECISIONS.md`

## Decision: Material terminology is staged

Source materials, resolved material assignment, and authored material binding are different layers.

Keep those terms separate in code and documentation.

XML ids, operator overrides, and USD material bindings have different meanings.

Explicit FBX material modes and piece-local UDIM rules stay readable.

At USD authoring time, Base Mesh sections with the same nonempty resolved
Unreal material path share the first section's material binding. A Base Mesh
with one resulting material uses a direct mesh binding. Source material IDs
still drive per-row UDIM settings before authoring. Sections without an Unreal
path retain their source material identity.

Related files:
- `docs/raw/GLOSSARY.md`
- `docs/raw/DECISIONS.md`

## Decision: Naming and transform terminology stay explicit

The project has had regressions around naming and transform-space confusion.

Keep `Source Name`, `Output Stem`, `Prim Name`, `Authored Asset Name`, `Source Space`, `Stage Space`, `Prototype Space`, `Attachment Space`, and `Instance Transform` distinct.

Naming and transform bugs are easier to reason about when the terms are precise.

Code and docs should not collapse those concepts into generic labels.

Related files:
- `docs/raw/GLOSSARY.md`
- `docs/raw/DECISIONS.md`

## Decision: PySide6 is the supported desktop shell

The old Tk shell has been retired.

Keep PySide6 as the supported UI path and treat the old Tk path as retired.

One supported shell keeps the UI contract and runtime behavior easier to maintain.

UI work should stay behind the PySide6 adapter layer.

Related files:
- `docs/raw/ui_next_architecture.md`
- `docs/raw/DECISIONS.md`

## Decision: UDIM resolution is piece-local

The same numeric material id can appear in different authored pieces without conflict.

Apply UDIM settings independently per authored piece.

The public guide is `docs/user/workflows/udim.md`. Shift UV adds tileOffset to
UV0 and needs direct UV0 sampling. Write UV1 Offset preserves UV0, overwrites
UV1 with tileOffset + (0.5, 0.5), and uses frac(UV0) + floor(UV1) in the Unreal
material. Do not describe that graph as compatible with Shift UV. For mixed
bark/leaves using this one graph, select Write UV1 Offset for both. Material
sharing is not a claim of one GPU fetch or universally faster Nanite rendering.

Piece-local resolution matches operator expectations and avoids cross-piece overwrite.

Duplicate active settings within one piece, or a target that matches nothing, must fail loudly.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/ARCHITECTURE.md`

## Decision: Balanced stays the visible CPU profile

Large jobs need runtime stability more than exposed tuning knobs.

Keep `balanced` as the visible default runtime profile.

The operator should not need to reason about concurrency knobs for the normal workflow.

Deeper runtime tuning stays internal unless a validated need appears.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/workflow_status.md`

## Decision: Conversion preflight requires every discovered Unreal material assignment

Public guide: `docs/user/workflows/materials-tab.md`, with its `.ru.md` translation.
The explicit XML split requires uniform exact-black or exact-white RGB on each
face and both buckets. Explicit FBX split sends all-black faces to Black and
all other faces to White, also requiring both buckets. Alpha is ignored. This
distinction is implemented by material_resolver.py and payload_partition.py;
do not conflate it with legacy source-role policies. Preview labels Vertex Color
and FBX Materials correspond to main-tab Vertex Color Split and Material Slots.

The USDA conversion worker must not start while a discovered Base Mesh material
row or a required inline Part material row is blank. `single_material` requires
Single, `vertex_color_split` requires Black and White, and `material_slots`
requires every discovered slot. Reused Unreal Part assets keep their own
materials and are exempt; Proxy Mesh remains a separate workflow.

This check belongs in application request planning so GUI and CLI callers share
one launch boundary and no Runtime Job is created for an incomplete material
contract.

Related files:
- `src/xml_to_usda/conversion_service.py`
- `src/xml_to_usda/qt_ui/window.py`

## Decision: FBX helper failures are fail-loud

Prototype FBX imports start at the requested helper concurrency. A helper crash
preserves completed payloads and retries only remaining tasks with one fewer
helper; at one helper the failure remains fail-loud. This is process recovery,
not a parser-specific workaround.

Related files:
- `src/xml_to_usda/fbx_import_supervisor.py`
- `tests/test_fbx_prototype_sources.py`

## Decision: Large FBX payloads stay compact across the helper boundary

Keep `GeometryBuffer` and the helper-process boundary unchanged. ufbx writes
packed native buffers directly, then the bridge emits Python `bytes`; only the
existing `array` buffers cross the file protocol. Material partition may view
those arrays via `numpy.frombuffer`, without shared memory or a pool.

The 581 MB `SM_BigBranch_02_HIGH.fbx` completed three fresh processes with the
same checksum at 16,813,048 points and 21,029,320 triangles. Do not replace
the bridge with a Python list-based topology API.

Related files:
- `src/xml_to_usda/fbx_adapter.py`
- `src/xml_to_usda/payload_partition.py`
- `tests/test_fbx_prototype_sources.py`
- `tests/test_payload_partition.py`

## Decision: Large GUI jobs run outside the UI process

Heavy conversions were unstable when too much FBX or USDA work happened inside the UI shell.

Run large conversions in a dedicated worker subprocess and keep the UI shell out of the heavy native path. Source-row discovery and Wind group inspection for XML files at or above 5 MiB follow the same rule, including a restored input at application startup.

Process isolation keeps the interface responsive and contains native failures. A restored 148.5 MB WorldTree must not be parsed synchronously before the main window is shown.

Packaged smoke and stability gates stay required for the worker path. GUI startup must also avoid importing the ufbx C extension merely to define discovery helpers; FBX is loaded lazily only when an FBX-backed action needs it. Bootstrap Python exceptions are appended to the persistent GUI runtime log before being re-raised.

Related files:
- `src/xml_to_usda/discovery_service.py`
- `src/xml_to_usda/source_discovery_worker_subprocess.py`
- `src/xml_to_usda/qt_ui/entry.py`
- `src/xml_to_usda/qt_ui/window.py`
- `docs/raw/workflow_status.md`
- `docs/raw/troubleshooting.md`

## Decision: Preview stability must not redefine mesh quality contracts

Proxy Mesh and Fracture Preview needed crash containment without changing the meaning of the exported geometry.

Keep QEM-based Proxy Mesh and Fracture Preview simplification and file-first worker completion rules intact.

Cheaper diagnostic paths are acceptable only when they do not weaken the exported topology contract.

Face sampling stays rejected for Proxy Mesh and Fracture Preview because it creates disconnected triangle holes. Preview/proxy base-mesh paths may apply deterministic connected-component pruning before their own simplification pass to discard tiny disconnected terminal details: `Remove Small Branches` is a percentage of smallest connected islands to remove, not a relative size cutoff. Both workflows use the shared QEM topology simplification backend. Fracture Preview must not apply a hidden per-piece ceiling below the visible Preview Polycount range. Worker polling must drain result/error files before treating a stopped worker as a crash.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/ARCHITECTURE.md`

## Decision: Preview shell is shared infrastructure, not a mode switcher

Proxy Mesh Preview and Fracture Preview share window behavior but not the same mode payloads.

Use one preview shell module for ownership, modality, focus, and layout, but keep mode-specific dialogs separate.

A shared shell removes duplicated window behavior without coupling payload lifetimes or settings ownership.

Do not introduce a hot-swappable runtime preview shell unless the product becomes a real mode switcher.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/ARCHITECTURE.md`

## Decision: Manual fracture cuts are current XML session state

Pinned fracture cut sites depend on the current source skeleton and do not travel safely across files.

Keep manual fracture cut sites in the active Fracture Preview session only.

Cross-file reuse would create hidden coupling between unrelated trees.

Manual picks are not part of global presets or persisted operator settings.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/ARCHITECTURE.md`

## Decision: Fracturing uses one planner

Operator-facing Fracturing is now a single planner with pinned cuts and deterministic fill.

Keep Manual Fracturing as one planner instead of several separate fracture methods.

Separate modes made the UI look more powerful than the underlying planner.

Legacy fracture method ids should be rejected loudly.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/ARCHITECTURE.md`

## Decision: V1 automatic fracturing detaches natural weak points only

The old automatic fill could refine trunk chains and synthetic face regions, producing visibly unnatural trunk shredding on simple trees.

Treat `target_piece_count` as operator-facing Auto Branches / Branch Count. Automatic V1 cuts may add a stump piece, separate independent root-level stems, and detach branch bases ranked by skeleton path length with optional height bias. Stump and separated stems are counted outside Branch Count. Manual pinned cuts still run first and may cut trunks explicitly. Automatic branch cuts use one configurable physical-bone offset (5–95%, default 30%) in flat and Detailed paths. Detailed Cuts change only Cut Surface geometry; they must not change selected bones or piece structure.

Length-first branch detachment better matches the perceived weak points of vehicle impact and nearby blast workflows while preserving manual control for exceptional cuts.

`preserve_trunk_bias` remains settings-compatible but is no longer an operator-facing V1 control. Preview skeleton segments must use the same realtime exploded offset as their owning pieces. Fracture Preview scales the vertical component of that offset by the fixed factor `0.2`; this is viewport behavior, not an operator setting.

Related files:
- `src/xml_to_usda/fracture_service.py`
- `src/xml_to_usda/fracture_preview_service.py`
- `src/xml_to_usda/qt_ui/fracture_preview.py`
- `docs/fracturing_v1_working_plan.md`

## Decision: Packaged workers use the self executable

The release now ships one executable and launches worker commands through that executable.

Keep packaged worker commands before Qt imports and before GUI bootstrap.

Worker processes must not construct the UI shell, and one executable keeps distribution simple.

The release must not recreate a separate worker executable layout.

Related files:
- `docs/raw/DECISIONS.md`
- `docs/raw/troubleshooting.md`

## Decision: UI shells are adapters over application interfaces

The supported PySide6 shell is only one adapter around the shared conversion system.

Keep UI code thin and keep conversion semantics out of the shell.

One UI surface keeps the package and launcher behavior aligned.

UI state, operator intent, and runtime jobs must stay distinct.

Related files:
- `docs/raw/ARCHITECTURE.md`
- `docs/raw/ui_next_architecture.md`

## Decision: Interactive workflows optimize for low latency by default

The operator repeatedly previews Proxy Mesh, Fracture Preview, materials, and export-adjacent settings while judging visual quality.

Treat avoidable UI pauses as product defects. Preview and setup paths should prefer narrow projections, typed caches, incremental reuse, and measured hot-path simplification over broad object reconstruction.

The converter is an operator tool, not only a batch exporter. A technically correct result that repeatedly blocks the workflow for several seconds still damages the pipeline.

Before adding a broad cache or full-model reload to an interactive path, measure it against a narrow workflow-specific payload. Generic worker-payload JSON remains acceptable for IPC, but not as the default persistent cache for large preview/source models. Keep importer-facing correctness first, but make the default UX target as close to real-time as the workflow safely allows.

Related files:
- `src/xml_to_usda/proxy_source_projection.py`
- `src/xml_to_usda/mesh_pruning.py`
- `src/xml_to_usda/fracture_preview_service.py`

## Decision: Proxy source loading bypasses the generic source-model cache

Proxy Mesh generation on large SpeedTree XML files needs only base geometry, repeated-part transforms, and source prototype geometry. The generic JSON source-model cache can cost more to read or write than reparsing and normalizing the XML, especially on branch-heavy real samples.

Keep the generic cache for normal conversion callers, but use a dedicated Proxy Source Projection and typed `.npz` cache for the Proxy Mesh source request path.

Measured Proxy Mesh timings on `SK_BirchAltai_Assembly_13.xml` improved from about 17.1s before the speed work to about 3.5s cold and about 1.85s warm after Proxy Source Projection cache and local hot-path polish, without changing QEM simplification, pruning policy, output geometry settings, or importer-facing contracts. Projection output matched canonical-derived proxy output on the temporary Birch sample and repo samples.

Proxy preview/export no longer builds a full `CanonicalTreeModel` through authoring resolution. The Projection cache must stay typed and loaded with pickle disabled. Do not put material, skeleton, or authoring-resolution fields into it unless Proxy Mesh starts using them directly.

Related files:
- `src/xml_to_usda/proxy_source_projection.py`
- `src/xml_to_usda/proxy_mesh_service.py`

## Decision: Main UI export parameters are grouped and tooltip-backed

The main PySide6 UI exposes export-tree parameters for wind, prototype source assignment, material overrides, Proxy Mesh, and Fracture Preview. Dense ungrouped lists made it hard to tell whether a value affected source loading, preview mesh quality, fracture planning, viewport-only display, or collision output.

Every operator-facing export parameter in the main UI should have a short English tooltip. Each tooltip must describe the control it belongs to unless the operator explicitly requests otherwise. Button tooltips explain the button's action and result, including the output destination when relevant. Parameter tooltips explain what that parameter controls; lower/higher effects belong only to sliders and numeric inputs where changing the value has that meaning. Checkboxes and combos describe their actual states or choices. Do not attach unrelated parameter advice to an action button. Dense parameter panels should use functional groups with a subtle divider and compact group label.

The operator should not need code knowledge to distinguish preview-only controls from exported geometry contracts.

Material-path tooltips must match conversion validation. Base Mesh and Single
Material paths are required. FBX Vertex Color Split requires both Black and
White; XML split overrides require both when either split path or any UDIM
setting is assigned. Material Slots requires paths for the used slots. Shared
material controls must not promise a fallback that their caller rejects.
Proxy collision help must account for One Primitive per Stem rather than
promise a single primitive for every configuration.

Do not add new main-UI export sliders, checkboxes, combos, path fields, or material/UDIM controls without a concise tooltip. Keep UI-settings controls separate from this rule unless they affect exported tree data.

Related files:
- `src/xml_to_usda/qt_ui/panels.py`
- `src/xml_to_usda/qt_ui/proxy_preview.py`
- `src/xml_to_usda/qt_ui/fracture_preview.py`

## Decision: First-launch tutorial prompt stays inside the main shell

The tutorial prompt is a regular child `QFrame` of `MainWindow`, positioned
under the `How to use` button. It is never a Qt `Tool`, popup, or native
top-level window.

The callout uses main-window coordinates and cannot appear outside a restored
non-maximized shell. Closing it persists immediately for the current build.
The prompt resets only when the persisted build signature changes, so every
new package can be checked once without repeating during later launches of
that same build.

Related files:
- `src/xml_to_usda/qt_ui/window.py`
- `src/xml_to_usda/qt_ui/persistence.py`

## Decision: Viewport previews are modal to the main shell

All operational viewport previews use Qt `WindowModal` ownership through the
shared preview shell. A preview stays above the SpeedAssembly main window and
blocks its controls until the preview is closed.

Construct viewport dialogs with `parent=None` and bind native ownership with
`QWindow.setTransientParent(owner.windowHandle())`. Do not reparent a populated
OpenGL dialog into the shell's QWidget hierarchy. On Qt 6.11 that propagates
texture composition to the visible raster shell, recreates its native window,
and emits Hide/Show. The main HWND and surface type must remain stable across
preview creation, show, close, and reopen. The shell closes all previews on exit;
owner destruction also closes and schedules deletion of detached dialogs.

Preview dialogs must not use popup dismissal behavior or be configured
individually as non-modal. The modality is scoped to this application window;
it does not force the preview above unrelated desktop applications.

Related files:
- `src/xml_to_usda/qt_ui/preview_shell.py`

## Decision: FBX Prototype Preview loads the selected payload directly

Prototype Preview is an interactive inspection workflow for one repeated-part
prototype. The FBX mode previously resolved the full assembly model before
showing one selected FBX replacement, which widened native failure surface and
added avoidable latency.

For `FBX file` Prototype Preview, load the chosen FBX payload directly through
the same FBX read options and payload cache used by export. Keep the full
resolved assembly path for XML mesh preview, where source prototypes and
source material metadata come from the normalized XML model.

The operator needs a responsive local preview of the selected replacement
payload and material split. Full assembly resolution is unnecessary for that
case and can make a preview crash look like an export-contract failure.

FBX Prototype Preview stays isolated from the UI process, keeps strict
vertex-color validation for `vertex_color_split`, and reuses the bounded FBX
payload cache. Node transforms are read once and applied with equivalent
row-vector arithmetic instead of calling the unstable FBX `MultT` binding for
every control point. The viewport receives at most 50,000 evenly sampled source
faces for oversized prototypes; source/export triangle counts remain exact and
export geometry is unchanged. It does not redefine exported instance
transforms, attachment, or skeletal binding. The worker result retains that
prepared source mesh for the lifetime of the dialog. Display-only switches
reuse it locally and must not start a new preview worker or reset the camera.

Related files:
- `src/xml_to_usda/part_preview_service.py`
- `src/xml_to_usda/qt_ui/part_preview.py`

## Decision: Fracture Preview does not remove small branches by default

`Remove Small Branches` is useful as a manual preview simplification control,
but a persisted high value made Fracture Preview hide child branch geometry on
the three-trunk sample and made separated stems look branchless.

Fracture Preview defaults `Remove Small Branches` to `0.0` and does not restore
that field from persisted GUI settings. The operator can still raise it during
the current session when intentionally inspecting a simplified base mesh.

Fracture Preview is primarily a fracture-plan diagnostic. Its default must show
the complete source base geometry for every piece, otherwise missing branches
look like planner or ownership bugs.

Keep Proxy Mesh pruning defaults separate from Fracture Preview. Do not make
Fracture Preview inherit the shared mesh-pruning default again.

Related files:
- `src/xml_to_usda/fracture_preview_service.py`
- `src/xml_to_usda/settings_service.py`

## Decision: Fracture Preview repeated-part visibility is viewport-only

Rapid or unlucky `Hide Repeated Parts` toggles could crash the packaged Qt
process with a native `0xc0000005` fault while rebuilding and re-uploading the
Fracture Preview OpenGL payload. Keeping the full payload resident also failed
on BigSpruce: 3613 hidden instances expanded to 38,044,065 vertices and a
2.59 GB upload, beyond Qt's signed buffer-size limit.

When Repeated Parts are hidden, build and upload only the Base Mesh payload.
On the first explicit show, upload every unique prototype/piece-color batch
once and keep every placement in a compact GPU instance buffer. Render one
hardware-instanced draw per unique source mesh. Later hide/show changes only
the visible instance batches. The 256 MiB safety budget applies to unique
source vertices, not the logical instance-expanded triangle count.

The checkbox is a visual inspection filter, not an operator setting that changes
fracture ownership. Hidden geometry must consume neither CPU expansion memory
nor GPU upload capacity. Reusing a successfully loaded full payload keeps later
toggles realtime without restoring the startup overflow.

Opening Fracture Preview with the default hidden state is bounded by Base Mesh
geometry. Showing Repeated Parts may perform one deliberate upload; later
toggles reuse it, and all source instances remain visible. Future visual-only
controls should update viewport state or shader uniforms whenever possible.

Related files:
- `src/xml_to_usda/qt_ui/fracture_preview.py`
- `src/xml_to_usda/qt_ui/viewport.py`

## Decision: Fracture Preview Detailed Cuts use a fresh native worker per request

The former persistent Fracture Preview worker intermittently produced access
violations and unrelated Python internal errors after Detailed Cuts. A typed
`.npz` cache was already removed after a separate packaged NumPy boundary
failure.

Run each Fracture Preview request in one crash-isolated worker. It loads XML
directly and exits after it writes the result; it does not reconstruct Fracture
source facts from disk or retain native Boolean state for the next request.

The retained persistent state could poison a later request at unrelated Python
locations. The measured fresh-worker overhead on Big Spruce is below one
second, which is preferable to a nondeterministic crash.

The GUI still coalesces to one active request plus the latest settings. A
worker crash is contained to its own result and cannot poison the next job. Do
not reintroduce a persistent native worker, generic JSON cache, or disk source
model cache without packaged evidence that identifies and eliminates the root
native fault.

Related files:
- `src/xml_to_usda/fracture_preview_service.py`
- `tests/test_fracture_preview_service.py`

## Decision: Interactive process previews coalesce instead of cancelling

Rapid UI edits previously terminated an in-flight preview process for every
new value. A result file could additionally exist before the UI consumed it,
leaving a short lifecycle window that was not represented by
`process.is_alive()`.

Every `PreviewProcessJob` owns at most one active lifecycle and one pending
request. New requests replace only the pending request. They never terminate
the active process. A lifecycle remains active until its result/error handles
are consumed, even if the PID already exited. When current work completes, its
stale result/error is suppressed and only the latest pending request starts
after the existing debounce. Explicit dialog close/cancel may terminate work.

Independent preview types are not globally serialized: they do not share a
mutable job payload and a project-wide mutex would create unnecessary stalls.
Conversion/export actions keep their existing single-action guards rather than
entering the interactive latest-request queue.

Fast sliders may wait for the current computation, but cannot create overlapping
jobs or process-restart storms. Crash retry never replaces a newer pending
request. Active-state checks use owned handles, not only live-PID state.

Related files:
- `src/xml_to_usda/qt_ui/preview_jobs.py`
- `src/xml_to_usda/qt_ui/background_jobs.py`
- `tests/test_preview_jobs.py`
- `tests/test_qt_ui_workflows.py`

## Decision: Runtime caches are centrally bounded

The converter now has several useful persistent caches: FBX payloads, generic
source models, and Proxy Source Projections. The file-signature keys keep them
correct, but old entries from changed XML files would otherwise accumulate
indefinitely. Maintenance also removes legacy Fracture Preview `.npz` files
left by releases that used the retired disk cache.

Keep disk-retention policy in `cache_maintenance.py`. GUI and CLI startup sweep
runtime/job leftovers, bounded FBX payload cache, source-facts caches, and stale
cache temp files through that module. FBX keeps its operator-configurable size
and age limits. Source-facts caches use a shared default budget of `2 GB` and
`14 days`; stale `.tmp`/`.partial` cache files follow the runtime stale-job TTL.
The Global Settings dialog can clear all managed cache entries.

Cache producers should own payload shape, but not separate unbounded retention
rules. One runtime-facing maintenance module prevents source/proxy caches and
legacy files from becoming invisible disk growth while preserving low-latency
warm preview paths.

New persistent cache directories must be registered with cache maintenance or
explicitly documented as non-user cache. Do not add a workflow cache that only
invalidates by source signature without also giving it age and size cleanup.

Related files:
- `src/xml_to_usda/cache_maintenance.py`
- `src/xml_to_usda/qt_ui/window.py`
- `src/xml_to_usda/cli.py`
- `tests/test_cache_maintenance.py`

## Decision: Wind Preview uses base groups plus manual override layers

Wind Preview started as a read-only XML inspector with explicit Auto Hierarchy
preview grouping. The current workflow uses the same window to author Dynamic
Wind JSON for both SpeedTree XML skeletons and external FBX/USD skeletons
without creating a separate viewport system.

Keep Wind Preview as a separate PySide6 dialog on the shared viewport path, but
move the product contract toward a stack model: XML Generator Groups or Auto
Hierarchy provide the base groups, and manual override layers sit above them.
Higher layers win, empty manual groups are ignored, and final non-empty visible
groups are compacted bottom-up before Dynamic Wind JSON export. Manual edits are
stored as explicit child-joint token assignments, so visual colors and exported
JSON describe the same final result.

This keeps the XML-derived path, the independent skeleton analyzer, and manual
operator correction in one deterministic model. It also supports non-SpeedTree
trees from Houdini, Blender, or other DCC tools by loading external skeletons
without mesh geometry and running Auto Hierarchy before optional manual fixes.

Group order is bottom-up like layer stacks: group 0/trunks are the bottom layer
and `+` inserts new manual groups above all existing layers. Auto Hierarchy must
not read XML generator labels; it uses SpeedTree/file joint ordering plus the
explicit `Continue line` policy visible only in Auto mode. Missing coverage,
duplicate external joint names, missing skeletons, missing or unreadable joint
transforms, and unavailable import backends fail loudly. Wind Preview JSON
export uses the existing Dynamic Wind JSON schema and output-path derivation
rather than introducing a new schema.
Every visible final group may disclose Trunk, Dual Influence, and its influence
controls. Those values persist by source-layer key and are applied after
compaction, so a changing final index cannot move settings to another layer.
Base XML/Auto rows may disclose settings but are not selectable for manual bone
picking; only a manual layer can enter edit mode, and clicking it again clears
that selection.
The right panel uses one global settings scroll; Layers is the only nested
scroll, resizes vertically through a local handle even when the global scrollbar
is visible, and owns compact `+`/`-` manual-layer actions. Wind Preview opens
taller than the shared preview default and defaults the right panel to the
midpoint between its minimum and maximum width. Undo/redo remain shortcut-only
and are surfaced through viewport shortcut hints instead of visible panel
buttons. Text `.usda` and ASCII `.usd` external skeleton loading must not depend
on `pxr`; when OpenUSD Python is unavailable, Wind Preview reads text Skeleton
blocks directly. Multiple USD Skeleton prims require an explicit operator
choice through the Skeleton dropdown. The loader must not choose by largest
joint count, prim order, or name. Binary `.usd`/`.usdc` stay behind the `pxr`
requirement.
External Skeleton Display Transform is viewport-only. Loaded/preview unit and
Y-up/Z-up selectors transform rendered bone segments and bounds but never the
loaded skeleton, final group assignments, or Dynamic Wind JSON. The default FBX
loaded space is UE's `cm / Z-up`; old sessions reset to this safe profile. A
non-blocking warning names bind-pose +X vectors parallel to the selected loaded
up axis; it must not apply the main SpeedTree one-degree tilt. This mirrors
`DynamicWindEval.usf`, which derives Bone Forward from bind-pose rotation and
local +X; Pivot Painter is not evidence for this rule.
External JSON is validated against the same RefSkeleton-shaped model before
serialization: every joint must occur exactly once, no unknown name may occur,
and two direct children of one parent cannot remain in the same non-Trunk group.
The branch-chain guard prevents aggregated fork influence/length data. Explicit
Trunk groups permit multiple stems because the trunk shader does not consume
those chain fields. XML and external USD
exports remain byte-semantically unchanged by FBX sanitation.
External Skeleton is a diagnostic/grouping/JSON input, not an FBX-to-USD
conversion path. The FBX adapter may inspect and display mesh skinning, local
frames, bind records, and topology, but it never repairs them. A plausible
source-file preview still cannot prove Unreal's imported reference pose.
The SpeedTree worker result must not contain the full CanonicalTreeModel beside
the already-built viewport scene. It carries only the skeleton, Dynamic Wind
data, and compact Base Mesh scene buffers. Repeated Parts are omitted entirely:
Wind Preview inspects the skeleton, and repeated geometry adds visual noise
without changing grouping or JSON. Grouping edits recolor those existing draw
calls and replace the bone overlay. A restored valid XML
path triggers the same Wind-group refresh as the manual button after startup.
If Preview is requested before that refresh finishes, queue it instead of
normalizing the same large XML concurrently in the GUI and preview worker. A
native Wind Preview process crash receives one clean-process retry; a second
failure remains fail-loud. All worker environments enable Python faulthandler
so native failures can populate the existing stderr crash context.
Detailed V2 behavior lives in `docs/wind_viewport_working_plan.md`.

Related files:
- `src/xml_to_usda/wind_preview_service.py`
- `src/xml_to_usda/wind_viewport_scene.py`
- `src/xml_to_usda/qt_ui/wind_preview.py`
- `tests/test_wind_viewport_scene.py`

## Decision: Tree grouping is calibrated from bare rigs and explicit references

The operator selected `for_assembly` USDA/JSON pairs and four named XMLs on
2026-10-12 as the reference corpus. `Auto Hierarchy (Tree)` is a separate
comparison mode; its classifier sees only bind poses and parent links, never
generator labels, source IDs, names as features, array order, endpoints, source
files, or reference data. Skeleton/binding/USDA contracts remain unchanged.
Keep the benchmark's per-tree errors and per-joint differences visible. Current
96% calibration agreement is not independent generalization or UE validation.
See [Tree hierarchy calibration](wind-tree-hierarchy.md).

Tree guides are display-only estimates rooted at each joint. Terminal markers
are labelled as direction markers; inferred spans never enter the source model
or export. Existing manual layers remain the correction mechanism.

The same-group-fork export guard permits explicitly marked Trunk groups, because
the local UE 5.8 trunk shader path does not consume chain influence/length.
Non-trunk forks still fail; Ground Cover alone does not grant an exception.
This is a source-backed narrowing of the earlier blanket chain guard and needs
operator runtime validation. Do not silently set Trunk/Ground Cover flags to
bypass the guard.

## Decision: PVE-style Wind grouping is an explicit comparison mode

Status: Active; operator-authorized alternative, UE quality Unverified.

The operator explicitly authorized an alternative Wind Preview analysis mode
on 2026-10-12. `Auto Hierarchy (PVE)` applies geometric continuation only to
group assignments, selected beside the existing Auto method. It does not
redefine source generator identity, bone orientation, skeleton topology,
skinning, or Fracturing. The selection persists through the existing session's
`grouping_mode = auto_pve`; old sessions keep their original mode.
See [PVE grouping experiment](experiments.md#pve-style-wind-hierarchy-comparison).

## Decision: SpeedTree bone order identifies generator continuation

Status: Active; validated by UE 5.7 Dynamic Wind repair

SpeedTree skeletons branch heavily, so hierarchy alone does not identify which
child continues the current trunk or branch. Geometry-based longest-path
selection answers a different question and can choose a longer side branch.

Treat Reference Skeleton order as semantic for SpeedTree-derived skeletons. At
each fork, the direct child with the lowest skeleton index continues the current
generator line; every other direct child starts its own line. In the normal
preorder shape the continuation is `parent index + 1`, but consumers must use
the lowest direct-child index when they need the general continuation rule.
Leaf bones use the incoming segment direction. Coincident terminal joints use
the nearest usable direction on the same line.

Keep this separate from Primary Stem Axis selection. Fracturing and Proxy
collision may choose the geometrically longest root-to-leaf path to represent a
physical stem; that path must not redefine generator continuation, wind group
structure, or imported-bone orientation.

Evidence:
The same ordering signal already drives Wind Preview Auto Hierarchy. Manual UE
5.7 testing of the in-place foliage repair confirmed that index-based
continuation correctly orients branching and terminal bones and fixes Dynamic
Wind direction when both the Skeletal Mesh and its dedicated Skeleton Asset are
updated.

Do not infer continuation from numeric name suffixes, child count, nearest
child, or longest subtree. For non-SpeedTree external skeletons, file order is
not assumed to carry this SpeedTree contract without explicit operator intent
or source evidence.

Related files:
- `src/xml_to_usda/wind_viewport_scene.py`
- `scripts/ue57_fix_selected_foliage_bones.py`
- `src/xml_to_usda/fracture_service.py`
- `src/xml_to_usda/proxy_collision.py`

## Decision: Imported foliage orientation must update Mesh and Skeleton reference poses

Status: Active; validated in UE 5.7

Changing only the Skeletal Mesh reference skeleton visibly rotates editor bone
axes, but Dynamic Wind reads bind transforms from the assigned Skeleton Asset.
That produces a plausible-looking repair with unchanged runtime animation.

An in-place foliage orientation repair is complete only when the Skeletal Mesh
and its dedicated Skeleton Asset contain the same updated local reference pose.
Validation runs after both owners have been updated; it must not compare saved
asset state with uncommitted `SkeletonModifier` state.

Pure UE 5.7 Python does not expose `USkeleton::UpdateReferencePoseFromMesh`.
Preserving exact bone names therefore requires two commits: apply all transforms
plus a transient leaf rename so the Skeleton Asset synchronizes, then restore
the original name. Count both commits as potential Nanite Assembly rebuilds.
A future one-commit implementation should expose the native reference-pose
update through a small Editor C++/Blueprint bridge rather than leave a renamed
bone or altered hierarchy.

The Asset Action refuses shared Skeleton Assets because updating their reference
pose would affect unselected meshes and UE's merge path does not provide the
required deterministic replacement. Animation tracks, sockets, Physics Assets,
and reimport remain separate compatibility checks.

Related files:
- `scripts/ue57_fix_selected_foliage_bones.py`
- `docs/wiki/known-bugs.md`

## Decision: Preview dialogs share one viewport system

Proxy Preview, Fracture Preview, Part Prototype Preview, and Wind Preview all
render inspection geometry through the Qt/OpenGL viewport. A crash in one
preview is often a viewport lifecycle, upload, camera, or overlay problem that
can affect other previews later.

Keep `MatcapViewport` and `ViewportScene` as the shared viewport seam. Preview
mode dialogs may differ in controls, source requests, worker strategy, and
Qt-free scene adapters, but they should not invent separate viewport behavior
for rendering, OpenGL upload, camera fit, bone overlay, picking, static-scene
precompute, or trace milestones. When a viewport fix is generally useful, add a
public `MatcapViewport` interface and route the mode dialog through it.

The working previews are evidence that the shared viewport system is the safer
contract. A mode-specific rendering path hides native crash fixes in one dialog
and makes future previews drift. A shared interface keeps leverage high: one
fix improves every preview that uses the same upload and overlay path.

Do not import private viewport helpers from mode dialogs to solve a rendering
or upload problem. Do not add a second OpenGL widget for a new preview unless
the existing viewport cannot represent the required primitive after a measured
attempt to extend it. Heavy static scenes should use the shared
`MatcapViewport.set_scene(..., precompute_static=True)` path or a documented
public equivalent. Visual-only selection, highlight, or visibility changes
should not rebuild or re-upload static mesh buffers; add a small public
viewport update method instead. Scene replacement marks GPU buffers dirty and
lets the next `paintGL` upload them with Qt's context current; result callbacks
must not force eager uploads with `makeCurrent()`/`doneCurrent()`. Every viewport
shows camera controls in the top-right corner as small gray translucent text.
Use one mouse-transparent Qt label in `MatcapViewport`, including Proxy
Silhouette Diff; `set_shortcut_hints` supplies additional mode-specific picking
and history hints. Shared controls are left drag orbit, middle drag pan, wheel
zoom, double-left-click point focus, and `F` frame-all. When unmodified bone
picking is active, orbit drags start on the background. Packaged smoke should
cover any new high-risk viewport path.

Related files:
- `src/xml_to_usda/qt_ui/viewport.py`
- `src/xml_to_usda/viewport_scene.py`
- `src/xml_to_usda/qt_ui/wind_preview.py`
- `src/xml_to_usda/qt_ui/fracture_preview.py`
- `src/xml_to_usda/qt_ui/proxy_preview.py`
- `src/xml_to_usda/qt_ui/part_preview.py`
- `src/xml_to_usda/qt_ui/smoke.py`

## Decision: Qt UI polish uses direct widget screenshots before packaging

Small visual changes in PySide6 dialogs were previously validated mostly by
building the packaged app, then having the operator open the UI manually. That
loop is slow and misses obvious layout issues until late.

For UI layout/style work, first render the target Qt widget or dialog directly
from `.venv310`, call `show()`, `QApplication.processEvents()`, then save a
PNG with `widget.grab().save(...)`. Inspect that image before running the
slower packaged gate. Use this especially for right panels, preview dialogs,
button density, scroll behavior, dropdown styling, and text overlap.

This is the shortest reliable feedback loop for visual regressions. It keeps
design iteration local to the changed widget and lets the agent see the same
layout problems the operator would see, without waiting for PyInstaller.

Direct screenshots do not replace tests or packaged high-risk smoke. They are
a preflight visual check before final validation. Prefer grabbing the smallest
useful widget, for example `dialog.settings_panel.grab()`, so the screenshot is
easy to inspect. Delete temporary screenshots after use unless the user asks to
keep them.

Related files:
- `src/xml_to_usda/qt_ui/`
- `tests/test_qt_wind_preview_dialog.py`
- `docs/wiki/architecture.md`

## Decision: Main-shell status is one telemetry-backed card

Two narrow runtime/material cards and free text above the main tabs split one
workflow across three visual areas and placed transient text directly over the
blurred background.

Use one opaque, internally scrollable `ProgramStatusCard` for current state,
message, progress, conversion stages, and the compact source/configuration
summary. Map the existing conversion phases to Prepare, Normalize XML, Resolve
Geometry, Resolve Materials, and Write USDA; keep FBX detail in the current
message. Other background jobs use the same card without a staged list. Success
resets after five seconds; error and cancellation persist until the next action.
Use semantic terminal colors: green for success/completed stages and red for
errors. Working indicators rotate inside fixed-width marker columns so status
text never shifts. Compact long paths to their basename in the card while
retaining the complete value in the tooltip and log.

Backend telemetry and request models remain unchanged. Full material paths and
runtime choices stay in their owning controls and are copied to the conversion-
start log. The legacy `MainWindow.status_label` name remains an alias to the
card's primary message label.

Related files:
- `src/xml_to_usda/qt_ui/status_card.py`
- `src/xml_to_usda/qt_ui/background_jobs.py`
- `src/xml_to_usda/qt_ui/window.py`

## Decision: Fracture Geometry is one deep preview/export module

The former Fracture path assigned whole faces by centroid and generated caps
from ownership boundaries. Preview, export, collision, Repeated Part ownership,
and cap behavior could not remain exact through that interface.

Keep planning in `fracture_service.py`. Flat cuts use the shared
`prepare_fracture_geometry(...)` contract; Detailed Cuts use the connectivity-
first Manifold backend in `boolean_fracture_prototype.py` and adapt its result
to that same geometry contract. Preview simplifies only after this boundary;
export and collision consume the same final per-piece mesh.

Turning Detailed Cuts off preserves the fast flat path. Repeated Parts remain
with the Fracture Piece determined by their skeleton binding/source bone; their
topology and prototype bounds do not veto cuts. Detailed mode closes each
connectivity-selected source shell temporarily, splits it with a closed
triangular-lattice cutter, removes temporary closures by provenance, transfers
source attributes, and keeps the cutter-derived matching caps. Generate Caps is
therefore forced on in Detailed mode. Displacement is one-sided toward the
detached child and is limited before the next fork, terminal bone, or configured
sharp bend. `Stump Piece` plans one cut per independent stem, including
multi-stem sources. Collision continues to use the existing convex/sphere/
capsule builders on the final Boolean piece mesh.

Fracture Preview uses one persistent crash-isolated worker for sequential
settings changes. This preserves process isolation while avoiding packaged
Python startup and source-cache reconstruction on every slider release. Rapid
changes coalesce behind current work instead of terminating the server. Explicit
cancel terminates the server; the next request starts a clean one. Cyclic GC is
disabled only for this bounded worker lifetime because its payloads are
reference-counted and a packaged access violation was observed during cyclic
collection while rebuilding cached mesh objects. Viewport triangle packing is
NumPy-vectorized rather than a per-vertex Python loop.

Related files:
- `src/xml_to_usda/fracture_geometry.py`
- `src/xml_to_usda/boolean_fracture_prototype.py`
- `src/xml_to_usda/fracture_preview_service.py`
- `src/xml_to_usda/fracture_export_service.py`

## Decision: Proxy base-mesh vertex fusion is opt-in and post-prune

Some SpeedTree generators emit a visually continuous trunk as separate,
near-coincident base-mesh sections. QEM preserves their disconnected seams and
can saturate above its requested triangle budget.

Proxy Mesh exposes `Fuse Base Mesh Vertices`, disabled by default. When enabled,
the density-field path deterministically welds base-mesh points within `0.001`
stage meters and removes faces made degenerate by the weld. Existing
connected-component pruning runs first, so welding does not change which small
branches that control removes. QEM runs after the weld.

Existing trees retain their previous output unless the operator enables the
option. The fixed one-millimeter threshold is intentionally narrow and is not a
general remeshing or Boolean-union operation.

Related files:
- `src/xml_to_usda/proxy_mesh_service.py`
- `src/xml_to_usda/qt_ui/proxy_preview.py`
- `src/xml_to_usda/settings_service.py`

## Decision: Proxy collision fits Fracturing stem axes

Proxy Mesh collision defaults to one enabled Box fitted from the lower `0.5`
of the same base-mesh-owned stem axes used by Fracturing. Width `1.0` is the
largest transverse local AABB span of vertices owned by the selected stem
segments. Each axis stops when the initial stem generator level changes, so a
descendant side branch cannot inflate the collision height or width. Height and
Width zero deliberately omit collision.

Multi-stem sources default to one combined PCA-fitted primitive. `One Primitive
per Stem` instead emits one independently fitted `UBX_` or `UCP_` guide sibling
per stem. Per-stem width excludes vertices owned by the first stem joint when
more than one stem exists: observed SpeedTree skin binding assigns all base
rings to one shared root, so using that ownership measures the distance between
stems instead of one diameter. The next selected stem joints retain an
unambiguous trunk cross-section. Combined and single-stem fitting keep their
existing root coverage. Collision transforms are baked into mesh points because
UE ignored collision prim transforms in the validated Fracture path. Do not
author USD Physics APIs on these siblings.

Box and Capsule import as simple collision on the Proxy Static Mesh was manually
confirmed in UE 5.7.x on 2026-08-08. Proxy Preview retains the fitted collision
when hidden, so `Generate Collision` On/Off never regenerates Proxy Mesh. Other
collision fit changes rebuild locally from a compact stem-only source retained
with the preview result; they do not start a worker or reload the full Proxy
Source Projection. The simplified viewport mesh is not used because it has no
per-stem skin ownership. Guide collision does not contribute to camera/grid
bounds; the grid stays at the tree pivot.

Related files:
- `src/xml_to_usda/proxy_collision.py`
- `src/xml_to_usda/collision_primitives.py`
- `src/xml_to_usda/proxy_source_projection.py`
- `src/xml_to_usda/proxy_mesh_service.py`

## Decision: Proxy foliage extraction

Proxy Preview defaults to Density Field. Triangle Cloud is opt-in. Settings persist
`density_field` or `triangle_cloud`. Keep `instance_bounds` internal.
Density Resolution accepts `1..512`. Clamp larger imported values to 512.

Triangle Cloud uses QEM only on Base Mesh. Reserve its actual face count first.
Reject exhausted budgets. Rebin foliage voxels until the occupied block count fits.
Emit one independent triangle per block. Keep collision fitting separate.
Show Triangle Scale for Triangle Cloud and Bounds Inflation for Density Field.
Persist both independently. Scale each triangle about its centroid after extraction.
Default to 1.0 to preserve existing output.

High-resolution occupancy uses one bounded dense NumPy boolean grid. Prepared
ellipsoid kernels are evaluated through their mathematically equivalent
quadratic form, the surface builder processes only boundary cells, and the QEM
adapter accepts the resulting triangles without a Python face loop. This keeps
the existing extraction and simplification contract rather than introducing a
second high-resolution algorithm.

On `SkeletalAssemblyTest_03_28mil.xml`, the observed full resolution-512 path
improved from 83.1 seconds before this work to a 23.2-second median across three
fresh worker-equivalent processes. All three produced the same mesh SHA-256.
Big Spruce resolution 64 and 256 retained their previous byte-identical mesh
hashes. QEM remains the dominant cost at 512; higher QEM aggressiveness and a
lossless prepass were measured and rejected because they did not improve total
time without changing quality.

The main file action row contains Convert to USDA and Generate Wind JSON only.
Proxy Preview owns its export action in a bottom `Generate Proxy` block. The
displayed path defaults to `<main Output stem>_proxy.usda`, remains editable,
and is treated as the exact destination rather than being suffixed a second
time. If current preview settings match the cached mesh, export writes that
mesh; otherwise the existing isolated Proxy worker generates it.

Related files:
- `src/xml_to_usda/proxy_mesh_service.py`
- `src/xml_to_usda/qem_simplification.py`
- `src/xml_to_usda/qt_ui/proxy_preview.py`
- `src/xml_to_usda/settings_service.py`

Proxy collision guides use a brighter cyan tint with opacity `0.30` in Proxy
Preview. This is a 20% opacity increase over the former `0.25`; the brighter
tint also strengthens the existing rim/Fresnel contribution without adding a
separate shader path.

## Decision: Proxy silhouette comparison is directional Viewport Visual State

Proxy Preview exposes `Shaded` and `Silhouette Diff` inside its viewport. Diff
compares the rasterized original-tree and Proxy silhouettes for the current
camera: original-only pixels are blue (Proxy is too small), Proxy-only pixels
are red (Proxy is too large), and overlap is neutral. Collision and grid are
omitted while Diff is active.

The original tree remains a preview-only `ViewportScene` built from the same
Proxy Source Projection load as the Proxy. Base Mesh and unique prototypes are
uploaded once; repeated parts remain GPU instances. This scene is neither
stored in `ProxyMeshResult` nor used by export. Changing Proxy parameters keeps
the original scene resident and transports it only when the viewport does not
already have one.

The comparison is geometric. It does not claim UE shadow parity until material
opacity textures and clip thresholds have a verified preview contract.

Related files:
- `src/xml_to_usda/proxy_viewport_scene.py`
- `src/xml_to_usda/qt_ui/viewport.py`
- `src/xml_to_usda/qt_ui/proxy_preview.py`

## Decision: Mouse wheel does not edit UI parameters

The application-level Qt event filter consumes wheel input over parameter
sliders, spin boxes, combo boxes, and dials. It forwards vertical movement to
the nearest scroll area when one exists. Scroll bars and 3D viewports retain
their native wheel behavior. This prevents accidental parameter regeneration
while browsing any main or preview settings panel.

Related files:
- `src/xml_to_usda/qt_ui/window.py`
- `tests/test_qt_parameter_wheel.py`

## Decision: Local +X and Skinning Quality are the default skeleton contract

Every normalized bone frame points local +X from `Bone.Start` to `Bone.End`.
Child frames project the parent Y axis onto the new perpendicular plane to
limit chain twist, and SkelAnimation authors the matching local rest rotations.
UE 5.7 tests on fern and spruce assets confirmed that identity local rotations
were incorrect: branches on opposite sides of the trunk bent in opposite wind
directions. +X frames make them bend consistently with the wind, so this is now
the default contract without a UI control or filename suffix.

If an older source omits Bone.End, normalization deterministically infers the
direction from the parent segment or a root child and records a warning. An
isolated bone with no usable direction retains its source frame and warns.

`Skinning Quality` is a discrete Wind-panel setting and the single conversion
contract for skeletal influence width. Quality 1 is the default and preserves
normalized rigid bindings at the lowest runtime cost. Quality 2 uses a two-weight child attachment
collar: the child base inherits the parent surface's `grandparent + parent`
mixture, reaches rigid parent over the first 20% of the child segment, then
transitions `parent -> child`. Qualities 3 and 4 recursively inherit the
parent's deformation vector at child attachments and deterministically clamp
and normalize it to their selected width. The setting does not alter the
output filename.

Repeated Parts stay rigid at quality 1 and use the established two-weight
parent/current path at quality 2. At qualities 3 and 4, each rigid Part receives
the same recursively inherited distribution that Base Mesh has at the instance
position, clamped and padded to the selected width. Persisted settings store one integer `skinning_quality`.
Legacy `dual_skinning` and `attachment_skinning_mode` fields are accepted only
at the JSON loading seam and migrated to qualities 1-4.

SpeedTree `BoneID=-1` is the root-fixed attachment sentinel for Base Mesh
vertices and `LeafReferences`, observed on the trunk base and directly
scattered trunk foliage. Canonical normalization maps it to source bone `0`
and joint `root` before Skinning Quality, Fracturing, or Proxy projection/cache
logic runs. Other negative bone ids remain invalid.

UE 5.8 source inspection establishes that assembly builder ignores zero and
nearly-zero weights, normalizes, quantizes, sorts, and stores the actual
non-zero influence count per Assembly Part. Therefore fixed-width USD padding
does not add a runtime GPU iteration. For Base Mesh Nanite skinning, the builder
reads per-vertex weights until the first zero and stores the maximum active
influence count per cluster; non-zero weights must precede zero padding. One
active high-width vertex raises the cost of its cluster, not necessarily the
whole mesh. Treat matching UE 5.7.x behavior as pending import/runtime validation.

The implementation precomputes bone geometry and inherited candidate tables
once, evaluates Base Mesh in bounded NumPy chunks, and evaluates Repeated Parts
in one NumPy batch before reconstructing their canonical objects. Validation
uses the same bounded strategy while preserving first-invalid-vertex order and
the joint-before-weight diagnostic priority at one vertex. An order-balanced
same-process A/B benchmark on Big Spruce (30,489 points, 1,108 joints, 3,613
Repeated Parts; 11 measured pairs, GC disabled, model preloaded) reduced median
Skinning Quality time by 35.7% for quality 2, 57.5% for quality 3, and 56.9% for
quality 4. Simple Tree reductions were 36.0%, 64.4%, and 60.3%. Joint indices
and binding tokens matched the previous implementation on Simple Tree, Big
Spruce, and `SkeletonTest_01`; maximum absolute weight drift was `4.44e-16`.
Quality 1 remains the unchanged constant-time pass-through.

Related files:
- `src/xml_to_usda/skeleton_processing.py`
- `src/xml_to_usda/usda_authoring.py`
- `src/xml_to_usda/qt_ui/panels.py`

## Decision: Leaf-only sources use Scattered Parts resolution

Public guide: `docs/user/workflows/scattered-rig.md`, with its `.ru.md` translation.
It explains graph structure, all four modes, geometry baking versus instancing,
bone counts/pivots, orientation, and XML/FBX-only skeletal source requirements.

Status: Active; tested grass output imports and animates normally in Unreal

A source is eligible for `Scattered Parts` only when it has Repeated Parts and
resolved prototypes but no Base Mesh or skeleton. Detection is structural:
Object and generator names are not signals. Multiple intermediate, meshless
parents directly below the source root form clusters only when they partition
every part host and each cluster owns more than one part. Direct-root hosts are
unclustered.

Static Assembly and both Parts modes do not synthesize skinning. In particular,
a persisted Skinning Quality value must never be applied before Conversion Mode
resolution. Skeletal Assembly resolves prototype geometry first, then creates a
real Base Mesh and a deterministic synthetic skeleton. External Unreal
Reference prototypes fail loudly because they provide no geometry to bake.

The Scattered Rig slider replaces Skinning Quality for eligible input. Its
ordered modes are:

1. `Whole Mesh (Skinned)`: bake every blade; structural root plus one deform
   joint at the same pivot.
2. `Per Cluster (Rigid)`: bake one cluster as the required Base Mesh and keep
   the remaining blades instanced; root plus one joint per cluster.
3. `Per Cluster (Skinned)`: bake every blade and skin each cluster through its
   own deform joint; structural root plus one deform joint per cluster.
4. `Per Instance (Rigid · Warning)`: bake one blade and keep the remainder
   instanced; root plus one joint per source instance.

The authored asset category follows the resolved geometry, not the selected
slider label. When at least one Repeated Part remains, the output is a skeletal
Nanite Assembly with `NaniteAssemblyRootAPI` and `PointInstancer`. When baking
consumes every Repeated Part, the output is an ordinary `UsdSkel` Skeletal Mesh
and omits the root assembly API, `unreal:naniteAssembly:meshType`, and the root
assembly skeleton relationship. UE 5.7 defines an assembly Base Mesh as
depending on one or more referenced Part Meshes; retaining the assembly API on
a base-only Whole Mesh output was rejected by the importer.

Unclustered sources expose only Whole Mesh and Per Instance; unavailable saved
cluster modes visibly coerce to Whole Mesh. Their middle slider labels remain
disabled, muted, and never bold while only the selected endpoint is emphasized.
Clustered sources default to Per Cluster (Skinned). Every authored binding has
fixed width 2. Skinned modes use the existing structural-root/deform height
blend with coincident pivots. Rigid modes write one non-zero weight plus zero
padding. An Unreal A/B test confirmed that removing the unweighted endpoint
joints and adding no offset produces identical Dynamic Wind animation, so the
minimal two-joint Whole Mesh topology is authoritative.

By default, synthetic physical bone segments are one degree from Stage +Y.
Their azimuths follow a deterministic golden-angle sequence by resolved chain
order, so clusters and instances do not all animate from the same frame while
identical input remains reproducible. `Average Instance Orientation` is an
opt-in Scattered Rig setting: Whole Mesh averages all instances, cluster modes
average within each structural cluster, and Per Instance uses its own axis.
The averaged signal is each instance quaternion's rotated local +Y axis,
weighted by scaled prototype surface area so larger geometry contributes more.
Quaternion components are not averaged. A cancelled or invalid weighted axis
fails loudly because it has no defined direction.

Exact Stage +Y or -Y is forbidden for these non-trunk Ground Cover joints: the
UE 5.7 and 5.8 Dynamic Wind shader normalizes `cross(BoneForward, +Z)`, and a
parallel frame produces an undefined transform. Computed directions within one
degree of either pole are deterministically clamped to the safe one-degree
boundary. Cluster pivots remain deterministic means of member instance pivots
because the observed Zone objects carry zero transforms.

The same singularity is importer-relevant for ordinary source skeletons, not
only synthetic Scattered Rigs. If any source joint forward axis is strictly
parallel to Stage +Y/-Y, Skeletal Assembly resolution bakes one deterministic
degree of rotation into the entire authored asset around its root pivot. Base
Mesh points and normals, absolute bind/end transforms, local rest transforms,
Repeated Part positions/orientations, and collision payloads stay in the same
rotated frame. Static modes and already non-vertical skeletal inputs remain
bit-for-bit unaffected by this projection. Source discovery and conversion
diagnostics expose the automatic correction before export.

All synthetic joints start in one Dynamic Wind group. Wind inspection, JSON,
Preview, and export use the same rig resolver. Proxy Mesh and Fracturing actions
are disabled for Scattered Parts; Part Preview remains available.

Related files:
- `src/xml_to_usda/scattered_parts.py`
- `src/xml_to_usda/assembly_resolution.py`
- `src/xml_to_usda/usda_authoring.py`
- `src/xml_to_usda/wind_preview_service.py`
- `src/xml_to_usda/qt_ui/panels.py`
- `tests/test_scattered_parts.py`

## Decision: Skeleton and influence invariants are mandatory export gates

Source validation rejects duplicate joints, missing parents, hierarchy cycles,
non-finite or non-rigid bases, local +X misalignment, zero-length bones, and
rest transforms that do not reconstruct absolute bind transforms. Multi-root
skeletons are valid. A transported-frame roll above 75 degrees is a warning,
not an error. Missing endpoints remain warnings because older inputs may need
the documented hierarchy-based direction inference.

Skeletal Assembly authoring validates base-mesh and repeated-Part influence
widths, array shapes, joint references, finite `[0, 1]` weights, and per-element
weight sums. Base meshes and Repeated Parts accept one to four influences and
must share the selected Skinning Quality width. Diagnostics identify the exact bone, vertex,
or Part where possible. Errors stop USDA authoring through the existing gate;
warnings use the existing diagnostics/status/log path.

Related files:
- `src/xml_to_usda/skeleton_processing.py`
- `src/xml_to_usda/source_validation.py`
- `src/xml_to_usda/authoring_validation.py`

## Decision: Missing intermediate bone Generator groups warn but do not block export

Source Discovery detects numeric gaps between the minimum and maximum
`Generator` levels authored on XML bones. A gap such as `Group_0`, `Group_1`,
`Group_3` produces a modal GUI warning naming `Group_2`, because later bones may
be attached directly to an earlier group and create long, animation-sensitive
connections. The dialog requires `OK`, but conversion remains available because
an operator may have authored the gap intentionally. The main Program Status
card also keeps a compact yellow warning visible until a gap-free XML is
selected. Object names are not used for this check; they do not reliably
describe bone assignment.

Related files:
- `src/xml_to_usda/source_analysis.py`
- `src/xml_to_usda/discovery_service.py`
- `src/xml_to_usda/qt_ui/window.py`

## Decision: Persist Output together with its Input

The main shell persists the exact Output USDA path currently shown and records
which Input XML it belongs to. Startup restores that pair only when the Input
matches; missing or legacy-unpaired output state is regenerated beside the
Input with the `.usda` suffix. This preserves explicit custom output names
without allowing an older tree's output path to leak into a newer input.

Related files:
- `src/xml_to_usda/qt_ui/operator_state.py`
- `src/xml_to_usda/qt_ui/window.py`
- `src/xml_to_usda/settings_service.py`

## Decision: Main-shell chrome follows window state and readable content

The main title bar hides the development-only `Adjust UI` button. Its dialog
and theme tooling remain available internally.

Window corners are square whenever Qt reports Maximized or FullScreen and
rounded only in normal mode. Update chrome on `WindowStateChange`, including
Windows shortcuts and restored startup state. `windowExpanded` is a separate
title-bar property because QWidget's built-in `maximized` property is read-only.

Caption marks are drawn geometrically: maximize and close center their visible
contours, and minimize aligns with the square's lower edge. Default caption
targets are 19 px (half the shared 38 px chrome size), with caption marks also
halved; preset dots and the top gear retain their intermediate sizes.
The Convert gear keeps its original size. Icon hit targets
must accommodate the glyph even when an older theme override requests a smaller
button. Wind Total bones, Refresh, and Advanced Wind Settings occupy separate
full-width rows; Total bones shares Refresh's compact fixed height. Counts and
button text must fit without clipping at supported runtime scales.

## Decision: Clickable buttons have one subtle outline

Clickable button surfaces use a 1 px dark outline at about 22% opacity, shared
through `theme.BUTTON_OUTLINE_COLOR`. This applies to main actions, tabs,
compound preset controls, preview actions, and section toggles. A compound
control may draw one perimeter on its shared owner instead of separate borders
on its segments. The main caption controls and top settings gear are explicit
operator-requested exceptions and remain borderless. Keep this rule in AGENTS.md
and shared styles when adding controls.

## Decision: Hotkeys are independent of keyboard layout

Letter shortcuts use the physical key shown in the English keyboard layout,
with the same modifiers and focus scope under any active input language.
Text fields continue to use the selected layout for ordinary typing. Do not
implement this by enumerating translated letters such as `F` and Cyrillic `А`.

Shared viewport frame-all uses Windows `QKeyEvent.nativeScanCode()` and the
Scan 1 code `0x21` for physical F. The native scan code takes precedence over
the translated Qt key; logical `Key_F` remains the fallback when native data
is absent or the platform is not Windows. Auto-repeat remains ignored.
This validates the supported Windows path, not native mappings on other OSes.

Sources: [Qt QKeyEvent](https://doc.qt.io/qt-6/qkeyevent.html#nativeScanCode)
and [Microsoft keyboard input](https://learn.microsoft.com/en-us/windows/win32/inputdev/about-keyboard-input).

## Decision: Proxy preview reuse follows the source file revision

An XML path alone is not a reusable Proxy Preview identity: artists may
re-export to the same path while the application stays open. Render geometry,
collision reuse, silhouette comparison, and export must validate resolved path,
file size, and nanosecond modification time. A changed source requests render
and comparison payloads from one load; results spanning a source change are
rejected. Preserve geometry reuse for collision-only settings on unchanged XML.

## Decision: UE 5.8 PVE Growth Data uses one skeleton source

The prototype writes one Growth Data JSON per SpeedTree XML. Prefer Object
Spine curves, with local samples offset by the Object's absolute origin and
ancestry from Object ParentID. Each source sample carries its exported radius.
If the Spine hierarchy or samples are unusable, switch the entire tree to
Bone Start, End, ParentID and Radius and surface the rejected Spine detail as
a warning. Fail without writing if neither source is valid.

On the Bone path, the first direct child whose Start coincides with the
parent's End continues the physical curve. Other children attach to their
parent Bone segment. This rule reconstructs geometry from exported segments.
The existing Dynamic Wind continuation contract applies to joint orientation.

Project each lateral onto its parent's curve and share the resulting point
index. Interpolate the parent radius at the join. Where an offset exists,
retain the original child start and bend the connector toward its outgoing
tangent. The connector carries the child base radius after the shared point.
PVE reconstructs the woody surface from those radii and its mesh settings.
Growth simulation state uses defaults and reconstructed metadata.
