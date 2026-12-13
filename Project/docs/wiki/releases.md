# Versions and GitHub drafts

## Choose a version

- Keep the version across builds, failures and commits. Track Unreal compatibility separately.
- Use `MAJOR.MINOR.PATCH` with optional `-alpha.N`, `-beta.N` or `-rc.N`. Prefix GitHub tags with `v`.
- PATCH covers compatible fixes. MINOR adds features. After 1.0, MAJOR breaks compatibility.
- Before 1.0, bump MINOR for breaking changes and disclose them.
- Check documented export, CLI, settings and preset contracts.
- Alpha means development, beta means feature validation, rc means release candidate.
- Advance stages or declare 1.0 or stable only after explicit instruction and required validation.

## Build requests

- “Full build” runs the [full gate](testing.md). Keep the version. Upload nothing.
- “Full build with version X” assigns X to the candidate and runs the full gate.
- “Next version” uses all changes since the last published release. Explain the bump briefly.
- For the next prerelease of the same target, increment N.
- Keep the candidate version until the user requests another change.

Edit only `src/xml_to_usda/version.py` for the version. Share it across Python metadata, runtime, diagnostics, packaging and release preparation.
Embed it in the EXE. Show `SpeedAssembly v<version>` in the top bar and About.
Mark source previews DEV. Show commit, build time and dirty state in About and diagnostics.
The installed app must work without Git or a local `build_info.json`.

## Prepare a draft

1. Create or update drafts only on request. “Publish” means prepare a draft. The user publishes manually.
2. Authenticate through GitHub CLI. Never request or expose credentials in chat.
3. Require a clean, committed checkout available on GitHub. Match the exact commit, version and tag.
4. Upload the verified Package ZIP. Download the attachment and compare SHA-256. Revalidate any rebuild.
5. Never move a published tag or replace published assets. Use a new version for changes.
6. Title the draft `SpeedAssembly v<version>`. Mark alpha, beta and rc as Pre-release.
7. Use only short Markdown bullets covering user-visible changes since the last published release.
   Omit headings, introductions, conclusions and routine build details.
8. Return the draft link for review.
