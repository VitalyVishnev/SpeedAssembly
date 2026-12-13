# Project workflow

## Read order

Before meaningful changes, read the [index](index.md), [overview](project-overview.md),
[architecture](architecture.md), [decisions](decisions.md), [known bugs](known-bugs.md),
[crashes](encountered-crashes.md), [experiments](experiments.md) and [glossary](glossary.md) in order.
Earlier documents take precedence when sources conflict.

For importer work, continue with [UE contract](../raw/ue_import_contract.md),
[SpeedTree mapping](../raw/speedtree_mapping.md), [workflow status](../raw/workflow_status.md)
and [local Python](../raw/local-python-environment.md).

For architecture reviews, use [architecture](architecture.md), [glossary](glossary.md),
[decisions](decisions.md), [project map](../raw/PROJECT_MAP.md),
[raw glossary](../raw/GLOSSARY.md), [raw architecture](../raw/ARCHITECTURE.md)
and [raw decisions](../raw/DECISIONS.md), in order.

## Verify importer behavior

Trust successful imports in the target UE version first. Then check local schemas,
importer and plugin source, official Epic material and staff replies, OpenUSD docs and real SpeedTree XML.
Use community posts only as leads.

Engine sources are read-only under `D:\3D Personal\ue5.7 source`,
`D:\3D Personal\ue5.8 source` and `D:\3D Personal\ue5.9 source`.

- Check exports, callers, shared utilities and existing decisions before changing behavior.
- Keep source order, hierarchy, geometry and names distinct. Never guess transforms or mix coordinate spaces.
- Preserve repeated parts as instances. Keep static and skeletal contracts distinct.
- Report missing hierarchy, prototype identity, transforms, UE fields or bindings with location and missing assumption.
- Never emit broken USDA or silently substitute geometry. Compare relevant examples in `vault/`.
- Preserve the last working baseline. Change one contract boundary at a time.
  After two contradictory failures, return to that baseline before trying another fix.
- Before changing UE assets, identify editable state, saved owner and runtime reader.
  Validate after the relevant state transition. Count rebuild-triggering commits before delivery.

## Maintain project memory

Use Unslop and Caveman Light for all documentation. Keep commands, paths, units and technical limits exact.
Write public docs in English first. Review sibling `.ru.md` translations whenever originals change.
English is the site default. Keep UI labels and familiar 3D terms in English in Russian copy.
Preserve procedures, structure, formulas and numbers.

After meaningful changes, update the relevant wiki page and append a short [log entry](../log.md).
Keep historical sources in `docs/raw/` unchanged unless explicitly requested.

- Record contracts in [decisions](decisions.md).
- Record open issues in [known bugs](known-bugs.md). Include location, deferral reason and next step.
  Keep root `KNOWN_PROBLEMS.md` retired.
- Log every crash in [encountered crashes](encountered-crashes.md). Include signature, process, context, evidence, cause if known, workaround and regression check.
  Track active risks in known bugs too.
- Mark uncertainty `Unverified`. Preserve useful rejected approaches in [experiments](experiments.md).
  Follow its [storage policy](experiments.md#storage-policy). Keep production crates in `Project/native/` and builds independent of the archive.
