# Encountered Crashes

This ledger preserves native/process failures after their immediate fix so
recurring classes can be solved systemically. `Known Bugs` remains the list of
current risks; this page keeps both resolved and open incidents.

Evidence labels:

- `Confirmed` - the failing boundary and cause were reproduced or directly
  identified by a stack/dump.
- `Strong` - logs isolate the boundary and the fix removes the failure, but no
  native dump proves the final instruction.
- `Unverified` - a plausible hypothesis only; do not present it as root cause.

## Crash classes

- `NATIVE-LIFETIME` - native objects outlive their safe owner/session.
- `GLOBAL-STATE` - process-global mutation crosses tests, threads, or workers.
- `WORKER-MEMORY` - payload expansion or serialization exhausts a worker.
- `WORKER-CACHE` - reconstructed cached arrays cross an unstable native/runtime boundary.
- `WORKER-PROTOCOL` - process completion races with delivery of its final file-backed result.
- `GPU-LIFECYCLE` - OpenGL work occurs outside Qt's current-context lifecycle.
- `GPU-PRESSURE` - viewport expansion or command volume overwhelms the render path.
- `PACKAGE-NATIVE` - frozen dependency/binary composition changes native stability.

## Incidents

### CR-001 - Wind Preview used a divergent viewport upload path

- Date: 2026-07-05
- Status/evidence: Resolved / Strong
- Signature: packaged Wind Preview viewport terminated while opening/rendering.
- Boundary: Qt/OpenGL GUI process.
- Class: `GPU-LIFECYCLE`
- Cause/fix: removed the Wind-only upload path and routed static precompute and
  upload through shared `MatcapViewport`; packaged Wind smoke guards opening,
  upload, and bone overlay.

### CR-002 - Frozen Wind worker native dependency instability

- Date: 2026-07-10
- Status/evidence: Resolved / Strong
- Signature: packaged Wind Preview worker exited natively at startup.
- Boundary: frozen worker process.
- Class: `PACKAGE-NATIVE`
- Cause/fix: the SpeedTree XML path was coupled to unused External FBX/USD
  imports and an oversized OpenUSD hook. The paths were separated and the hook
  was narrowed to runtime `Usd`/`UsdSkel` dependencies.

### CR-003 - Big Spruce Wind payload exceeded practical process memory

- Date: 2026-07-11
- Status/evidence: Resolved / Confirmed
- Signature: worker grew past 5 GB, then exited with `0xC0000005`.
- Boundary: Wind Preview worker serialization/scene construction.
- Class: `WORKER-MEMORY`
- Cause/fix: stopped returning the full canonical model beside the scene,
  reused one face-range table, and bounded interactive repeated geometry. The
  result became a compact payload while retaining all logical placements.

### CR-004 - Manifold session lifetime combined with global tempfile mutation

- Date: 2026-07-17
- Status/evidence: Resolved / Confirmed
- Signature: full-suite native instability required Boolean tests followed by a
  cache-maintenance test and another Boolean test.
- Boundary: one pytest process containing Manifold/oneTBB and cache tests.
- Classes: `NATIVE-LIFETIME`, `GLOBAL-STATE`
- Cause/fix: native Manifold sessions survived beyond their intended work and
  a test monkeypatched the singleton stdlib `tempfile` module. Sessions now
  close deterministically; tests patch only the project temp-root seam. The
  minimal combination and full suite passed afterward.

### CR-005 - Fracture buffer upload outside `paintGL`

- Date: 2026-07-17
- Status/evidence: Resolved / Strong
- Signature: rapid Detailed Cuts replacement ended after
  `viewport.upload_end`, before `set_preview` returned.
- Boundary: Qt/OpenGL GUI process; Fracture worker completed normally.
- Class: `GPU-LIFECYCLE`
- Cause/fix: callbacks no longer force `makeCurrent()`/buffer upload/
  `doneCurrent()`. They mark buffers dirty and Qt performs upload in `paintGL`.
  Packaged rapid-toggle smoke guards this boundary.

### CR-006 - Fracture typed source-cache reconstruction

- Date: 2026-07-17
- Status/evidence: Resolved / Confirmed
- Signature: packaged worker `0xC0000005` while garbage-collecting/iterating
  cached arrays in `_mesh_from_arrays`.
- Boundary: persistent Fracture Preview worker.
- Class: `WORKER-CACHE`
- Cause/fix: removed production `.npz` reconstruction. A clean worker reads XML
  once and retains the slim source model in memory; recovery starts cleanly
  from XML. Packaged stability and crash-recovery smoke guard the worker path.

### CR-007 - Flattened Repeated Parts exhausted viewport memory

- Date: 2026-07-17
- Status/evidence: Resolved / Strong
- Signature: 3613 instances expanded to about 2.07 GB of vertex data; the GUI
  later disappeared while inspecting the viewport.
- Boundary: Qt/OpenGL GUI process.
- Class: `GPU-PRESSURE`
- Cause/fix: unique source geometry is uploaded once and placements remain
  instances. The upload guard measures unique bytes, not logical triangles.

### CR-008 - Per-instance OpenGL command loop after preserved instancing

- Date: 2026-07-17
- Status/evidence: Mitigated in code / Strong boundary, unverified root cause
- Signature: the Fracture worker completed and returned all 3613 instances;
  the GUI later disappeared immediately after a viewport-ready result. No WER
  event or dump was produced, and the worker remained orphaned.
- Boundary: Qt/OpenGL GUI process after scene delivery.
- Class: `GPU-PRESSURE`
- Current hypothesis: geometry was instanced in memory, but the renderer still
  issued 3613 transform/uniform/draw sequences every frame.
- Current behavior: transforms are batched into one GPU instance buffer and the
  renderer issues one hardware-instanced draw per unique source mesh. The
  packaged Big Spruce rapid-settings scenario passed three consecutive runs
  with all 3613 instances and no retry. Keep status open until operator use
  confirms the crash is gone.

### CR-009 - Mutable material lookup failed during Detailed Cuts attribute transfer

- Date: 2026-07-17
- Status/evidence: Superseded by CR-010 / Traceback confirmed, trigger unverified
- Signature: handled worker error `'int' object does not support item assignment`
  in `_attributed_mesh_data`; this was not a native process crash.
- Boundary: Fracture Preview worker while transferring source material IDs to
  Big Spruce Detailed Cuts output.
- Class: Unclassified Python state corruption or stale frozen runtime.
- Evidence: the reported frozen traceback points to assignment into a local
  material lookup. The exact settings and a Detailed/flat/Detailed sequence do
  not reproduce the failure on current source.
- The atomic lookup avoids one unsafe mutation but did not explain later
  unrelated native and Python failures in the same persistent worker. It is
  retained as deterministic code, not treated as the crash fix.

### CR-010 - Persistent Detailed Cuts worker produced unrelated heap-corruption signatures

- Date: 2026-07-17
- Status/evidence: Mitigated / Strong boundary, native instruction unverified
- Signature: Big Spruce preview produced `0xC0000005` in XML normalization and
  source limits, a `dictobject.c:1605` internal error during attribute
  transfer, and a float-index TypeError in normalizer code. These locations
  cannot share a normal input-validation cause.
- Boundary: long-lived Fracture Preview worker after native Manifold work.
- Class: `NATIVE-LIFETIME`
- Cause/fix: the exact native instruction is unverified. The persistent worker
  retained native Boolean state across requests, allowing a later request to
  observe corruption. Detailed/flat previews now run in one fresh worker per
  request; latest-request coalescing remains in the GUI, so requests do not
  overlap.
- Regression gate: focused worker-lifecycle tests plus repeated packaged Big
  Spruce interactive and rapid-settings smoke. A worker crash or retry fails
  the gate.

### CR-011 - Intermittent cross-process access violations after fresh-worker isolation

- Date: 2026-07-19
- Status/evidence: Open / Strong external context, application-local cause unverified
- Signature: the GUI runtime log records two Big Spruce Detailed Cuts requests
  at 03:58 and 03:59 with neither a result nor a handled worker error. Historic
  Windows Error Reporting records also contain access violations in the former
  `XMLtoUSDAConverter.exe`/`python310.dll`, standalone Python, PowerShell, and
  `AppXSvc`/`msxml6.dll`; WER retains older `0x3B` and LiveKernelEvent 141
  reports as additional system-context evidence.
- Boundary: unknown for the current request. The old
  `xml_to_usda_fracture_preview_server_*` artifacts belong to the retired
  persistent-worker executable, not the current one-request-worker build.
- Class: Unclassified external/system context.
- Cause: Unverified. There are no WHEA hardware-error events in the preceding
  14 days, so RAM/CPU failure is not established. A driver, injected process,
  stale executable, or an application-native defect remain possible.
- Fix/workaround: no code change claimed. On the next reproduction, retain the
  exact executable path/build ID, worker stderr, and matching WER Event 1000/
  1001 before assigning a process boundary. Test the current packaged
  `SpeedAssembly.exe`, not a retained `XMLtoUSDAConverter.exe`.
- 2026-07-24 observation: an interactive `python.exe` process displayed a
  null-address write error after Fracture Preview had already logged a complete
  38-piece viewport result. No dump, WER event, or surviving process identified
  the failing boundary, and the operator reported regular instability in other
  computer workloads. This remains system-context evidence, not an
  application-local root cause; no speculative code change was made.
- 2026-07-24 observation: one combined pytest process completed the Boolean
  tests, then raised `0xC0000005` in `normalizer._read_float_list` while loading
  XML for a later Fracture Preview test. The exact test passed in a fresh
  process, followed by 56 non-Boolean and 19 Boolean fracture tests. This is
  consistent with the existing native/system instability signatures but does
  not identify whether retained native state or the unstable host caused it;
  no ownership-code workaround was added.
- 2026-07-27 observation: PyInstaller analysis repeatedly lost its Python
  process without traceback at different stdlib hooks (`pickle`, then `heapq`)
  with 52 GB memory available. The unchanged package gate passed twice when
  the build process inherited one-core affinity. This is additional host
  instability evidence; no product runtime workaround was added.

### CR-012 - Eager native FBX import failed during packaged GUI bootstrap

- Date: 2026-07-27
- Status/evidence: Mitigated; packaged startup passed / Strong boundary, exact corruption source unverified
- Signature: PyInstaller reported `'builtin_function_or_method' object has no
  attribute 'GenericAlias'` while importing `qt_ui.window` line 100 and the
  Materials/Geometry panels.
- Boundary: frozen GUI bootstrap before `MainWindow` construction.
- Class: `PACKAGE-NATIVE`
- Cause/fix: the panels imported `discovery_service`, which eagerly imported
  the native FBX extension although startup only needed XML discovery.
  FBX import is now lazy and occurs only for FBX material-slot inspection.
  Bootstrap exceptions are appended to `gui_runtime.log` before re-raising.
- Regression gate: importing `qt_ui.panels` leaves `fbx` absent from
  `sys.modules`; packaged startup completed with restored WorldTree state.

### CR-013 - Restored WorldTree was parsed synchronously before window show

- Date: 2026-07-27
- Status/evidence: Mitigated; packaged WorldTree passed / Strong boundary, final crash instruction unverified
- Signature: repeated launches with restored `WorldTree.xml` recorded only
  `app.start`, then disappeared without a handled error or matching
  SpeedAssembly WER event.
- Boundary: GUI process during `_reload_input_dependent_tabs`.
- Class: Unclassified GUI startup / process pressure.
- Cause/fix: the 148.5 MB XML received two full synchronous discovery passes
  before the window was shown, followed by Wind inspection in a GUI-process
  thread. Inputs at or above 5 MiB now use fresh file-backed discovery and Wind
  workers; the GUI opens first and the reads stay sequential. A source-mode
  reproduction constructed the window in 0.421 s, returned one material row,
  two prototype rows, and six Wind groups in 8.64 s total.
- Packaged gate: source discovery returned after 4.42 s, isolated Wind
  inspection returned 2.56 s later, and the timed shell exited normally.
- Regression gate: Qt startup test forbids synchronous discovery for a large
  restored input; real source and packaged WorldTree startup must both return
  the expected rows without GUI termination.

### CR-014 - Successful conversion was reported as an exit-code-zero crash

- Date: 2026-08-08
- Status/evidence: Resolved / Confirmed
- Signature: the packaged worker emitted `USDA export completed`, atomically
  replaced a 15,165,731-byte USDA, and exited with code `0`; the GUI then marked
  `Write USDA` failed and reported an unexpected worker crash.
- Boundary: GUI polling of the file-backed Conversion worker result.
- Class: `WORKER-PROTOCOL`
- Cause/fix: one poll found no final result while the worker was still writing
  its temporary payload. The worker published the result and exited before the
  subsequent liveness check, and the GUI declared a crash without re-reading
  the queue. A stopped worker now gets one immediate terminal drain before a
  crash is reported; no retry or timing delay was added.
- Regression gate: the Qt controller test reproduces the empty-read/publish/
  exit ordering and requires delivery of the result without a crash. Full
  regression passed, and ten clean packaged Big-low Conversion runs completed
  without a crash or retry.

### CR-015 - Third-party Python ufbx wrappers accessed invalid memory

- Date: 2026-08-14
- Status/evidence: Avoided / Strong boundary, wrapper root cause unverified
- Signature: `python.exe` showed a null-address write dialog while evaluating
  the supplied `SM_Black_Alder_Field_Nanite_09_bones.fbx`; an alternate wrapper
  returned corrupt geometry values on small FBX fixtures.
- Boundary: interactive CPython process using external Python-native wrappers.
- Class: `PACKAGE-NATIVE`
- Cause: Unverified. The wrappers' ownership/ABI bridge is unsafe for this
  workload; no product code used the resulting data.
- Fix/workaround: vendor official ufbx C source and expose only a minimal local
  CPython bridge. Do not install or import Python ufbx wrappers in production.
- Regression gate: compile `xml_to_usda._ufbx`; run real Twig/Fern payload and
  Alder skeleton contracts; execute three fresh 581 MB BigBranch reads with
  equal checksums.

### CR-016 - Dense Unreal PCG without a Dynamic Wind Transform Provider

- Reported: 2026-10-06; affected version UE 5.7, exact build/date unspecified.
- Status/evidence: Operator-confirmed diagnosis/workaround; supplied assert
  matches the source-verified allocation/check mechanism. Not rerun here.
- Signature: assertion in Renderer/Private/Skinning/SkinningSceneExtension.h:
  `HierarchyBufferOffset <= (1 << 22) && TransformBufferOffset <= (1 << 22) &&
  (ObjectSpaceBufferOffset == INDEX_NONE || ObjectSpaceBufferOffset <= (1 << 22))
  && MaxInfluenceCount <= (1 << 6)`.
- Boundary: Unreal Editor during PCG generation, not a converter process.
- Context/workaround: assigning Wind_TransformProvider before generating trees
  resolved the operator's test. Configure it for the documented wind path.
- Cause: missing provider disables skeleton batching in UE 5.7
  Engine/Private/SkinningSceneExtensionProxy.cpp:136-156. Renderer/Private/
  Skinning/SkinningSceneExtension.cpp:838-949 shares buffer offsets by Skeleton
  GUID/provider only with batching; otherwise allocations are per component.
  FHeaderData::Pack checks the 22-bit offsets. Dense per-component allocations
  exhausted the range in the operator-confirmed case. The composite assert
  does not identify which offset failed; that detail remains Unverified.
- Geometric instancing remains enabled; this is loss of skeleton-buffer sharing,
  not proof that geometry stops instancing or Skeleton Assets become unique.
- Evidence: `evidence/ue57-skinning-offset-analysis.png` preserves the supplied
  prior analysis. Its x16 transform estimate is not a general no-provider
  formula: that UE 5.7 branch uses UniqueAnimationCount=1, so transform storage
  is bones*2 per component; ObjectSpace storage separately uses 7/10 floats per
  bone. Exact runtime offsets/counts cannot be recovered from this assert alone.
- Regression gate: preserve the failing 5.7 PCG scene and validate the same
  density with batching/provider enabled. Repeat in 5.8 before claiming its
  crash behavior is fixed or unchanged. 5.8 runtime status remains Unverified.
- UE 5.8 source audit: null provider still disables batching; AllocSpaceForPrimitive
  still allocates per-component buffers outside the batch reuse branch. Offsets
  remain 22-bit and Validate() still asserts their range. The maximum is corrected
  to 2^22-1; batch keys now include bNanite and transform-slot bookkeeping changed.
  These changes do not eliminate the source-level overflow risk. This is source
  confirmation of risk, not a new runtime reproduction.

### CR-017 - Streamed Global Foliage Actor in Unreal World Partition

- Reported: 2026-10-06; occurrence date and engine build unspecified.
- Status/evidence: Operator confirms separate prior testing; workaround known
  from those tests. No stack or reproduction captured in this thread.
- Signature: Unreal crash associated with streaming the global wind Blueprint;
  no crash stack or precise stream-in/out event supplied.
- Boundary: Unreal Editor/world streaming, outside SpeedAssembly.
- Context/workaround: operator recommends disabling Is Spatially Loaded on
  BP_GlobalFoliageActor_UE5. World Partition can still unload an actor through
  disabled Data Layers, so spatial-loading alone is not an unconditional pin.
- Cause: Unverified; no subsystem/provider lifetime fault established.
- Regression gate: capture stack and reproduce stream-in/out with a provider-
  backed plant, comparing spatial loading on/off and Data Layer state.

### CR-018 - PVE graph evaluation asserted on missing bud status

- Observed: 2026-11-10, UE 5.8.4 CL 58902052, temporary `PVEProbe` project.
- Signature: `Assertion failed: BudStatus.Num() == 10` in
  `PVUtilities.cpp:331`, after `PVEditor initialized for SimpleTreeGraph`.
- Boundary: Unreal Editor process during automatic PVE graph evaluation.
- Evidence: Crash Reporter, crash context and editor log agree. The test JSON
  has 17 points and no `points.attributes.budStatus`. Epic's Quaking Aspen
  fixture has ten integers per point. Local source confirms the cause:
  the JSON loader and Growth Data validity check accept the missing attribute,
  then `AddInterpolatedPointToCollection` asserts when the accessor returns
  an empty array. Mesh Builder calls that helper during resampling.
- Fix verified for the fragment: supply ten status entries per point. The
  original graph still references the malformed asset. The corrected
  fixture also supplies a nonzero UpVector for Mesh Builder.
- Regression gate: reject missing or malformed status data before export.
  The corrected graph evaluated and baked 3,320 triangles in UE 5.8.4.
  A future exporter must repeat that gate on a full tree.

### CR-019 - UE 5.9 commandlet cannot start without a writable DDC

- Signature: `Unable to use cache graph 'Installed' because it has no writable
  nodes available`, `DerivedDataCacheFactory.cpp:357`, exit status 3.
- Boundary: UE 5.9.0 `UnrealEditor-Cmd` startup, before Python or USD import.
- Evidence: the SwordFern material-section probe reported Zen connection
  failure before the fatal DDC error. The engine's underlying Zen connection
  failure is unverified.
- Recovery: override the disposable project's `Installed` DDC graph with the
  installed engine pak and a writable `FileSystem` store. The first override
  also failed at `FileSystemCacheStore.cpp:3187` because its absolute cache path
  exceeded the 119-character limit. A shorter cache root passed all three
  SwordFern imports and exited with code 0.
- Regression gate: the probe must return the expected Interchange mesh
  sections and material slots, then shut down without a DDC error.

### CR-020 - Invalid saved geometry interrupted Qt state loading

- Date and evidence: 2026-12-13. Confirmed in the source loader before window
  creation. No native crash observed.
- Signature: `AttributeError` on a JSON list and `TypeError` on a null width.
- Cause: `qt_ui/persistence.py` assumed a mapping and directly converted
  coordinates to integers. It now reads object payloads and defaults invalid
  geometry fields individually, keeping the active tab.
- Gate: `test_invalid_window_geometry_keeps_the_saved_tab` and packaged startup.

## System rules derived from the incidents

1. Keep heavy/native geometry in crash-isolated workers; when a native backend
   shows nondeterministic heap faults, use a fresh worker per interactive
   request. Keep Qt/OpenGL in the GUI process and only inside Qt's
   current-context callbacks.
2. Never mutate stdlib or dependency singleton state in tests; patch a narrow
   project seam.
3. Budget transported bytes, unique uploaded bytes, instance count, and GPU
   command count separately. Logical triangle count alone is insufficient.
4. A worker retry is containment, not a fix. Preserve stderr/faulthandler
   evidence and keep repeated failure fail-loud.
5. Do not mark a native crash resolved from a passing unit test alone; require
   the packaged boundary that previously failed.
6. Keep system-level evidence separate from an application-local root cause:
   unrelated-process access violations are diagnostic context, not proof that
   the converter is fixed or at fault.
