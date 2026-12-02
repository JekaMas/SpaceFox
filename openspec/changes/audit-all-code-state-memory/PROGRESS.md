# Progress journal

## 2026-12-02 — Initial capture and scope correction

- The user reports another physical-watch error and explicitly requires a complete audit of all code, file by file and state by state, all error/recovery paths, memory/resource ownership, PBT and fuzzing coverage.
- The initial response incorrectly narrowed the audit to similar risks. The full requested scope is now recorded in PLAN.md. The previous 0.2.22 tests remain evidence for their actual bounded properties.
- New worktree created from public main `341656ee6658d5e363b7521ada3fe74bd6263ae2`. Prior work and raw reports remain preserved.
- Baseline inventory contains 23,082 tracked files. All 23,082 ledger rows are PENDING. No code audit is claimed complete.
- USB inventory finds Garmin vendor091e. The fresh private MTP capture attempt detects one device but session acquisition fails with libusb claim error-3. Garmin Express and Android File Transfer Agent are running. Investigating device ownership before another capture.
- Private capture directory is recorded in `/Users/jekamas/.codex/tmp/spacefox-store31-current-capture.txt`. It contains the read-only reader sources, compilation output and failed transfer evidence. Original 0.2.21 logs were not overwritten.

## Current next actions

Inspect the existing Garmin USB application/session owner, safely release an idle session and capture current reports. Build the state/error/ownership/test coverage tables while continuing the full file ledger. Confirm the new physical error's exact signature before attributing it to a particular subsystem.

## Fresh USB report and version boundary

The new private capture succeeded after idle Garmin Express Service and Android File Transfer Agent released the USB session. The fresh report is dated2026-12-02T07:19:33Z, FR165 Music firmware29.52, CIQ6.0.4, Store-Version30. Its SystemError/Failed invoking symbol addresses match the published0.2.21 unsubscribe path by signed-program symbol proximity. They do not establish an0.2.22 crash. The installed PRG was absent from the exposed MTP listing, so installed-version binding remains open. Raw logs and device identifiers remain private under the current-capture pointer. No live firmware/file transfer was observed before stopping the idle USB services.

## Source audit and first confirmed repairs

Root completed actual executable-body source review of all40current native files. The1508lexically inventoried edge rows are discovery records with executable mapping still OPEN. Native review notes and exact-body receipts are in evidence/native-review.md and native-review-receipt.json. Full state/error/ownership and PBT/fuzz closure is pending.

The live peer and archive auditor continue all source paths. An additive34historical source paths in tests/fixtures/retained-pre-display03 moved from the live shard to archive ownership. Live denominator757, archive1438. These plus40native files preserve the entire currently classified code denominator, pending embedded/executable-content reconciliation. Every unreviewed body remains explicitly pending.

H03provider integer-conversion failure, H04selected/terminal identity AttributeError and H05mutable accepted coordinate aliases were reproduced before repair. The new boundary tests and real updater optional-detail failure regression first produced27errors, then all6tests passed in78.934seconds after repair. Position alias failure also has a separate retained RED witness. Evidence logs are copied into this change. Wider invalidated caller checks remain pending.

## Native test harness repair in progress

The lifecycle-effect generator now derives expected timer acquisition/cancellation/consumption and fitness effects independently from events. A missing-schedule mutant has an explicit rejection control. Required applied/rejected/duplicate/stale event classes are checked per seed. A deterministic real NativeVisualRenderer clip-release fault test was added before changing production drawing.

The standard build correctly refused stale current-language qualification after the host source changes. The five-language admission remains OPEN until reviewed applicability is refreshed once for the stable batch. No release-admission guard was changed. A diagnostic compiler-only SDK test package records exact native/test/generated inputs before and after compilation and is explicitly unqualified for release. Compilation passed. First execution found the simulator unavailable and ran zero tests. That environment failure is retained, no RED product test or GREEN is inferred. Investigating task-owned simulator startup before retrying execution.

## Native callback and graphics counterexamples

The actual FR165 Music SDK run reproduced a retained drawing clip after a bitmap exception. The repair uses finally to restore the caller DC clip. The strengthened independent lifecycle-effects model passed64seeds/3180events, including the missing-scheduling mutation control. Those are bounded logical owner observations, with graphics/provider ports explicitly substituted.

A response-handler exception reproduced an uncaught Method.invoke boundary. A local catch made the framework table PASS while the SDK still printed an Unhandled Exception. The strict result parser correctly rejected that observation. The final tested request dispatcher uses the two actual response kinds and direct calls under the service owner error handler. The subsequent strict SDK batch passed rocketDrawFailureRestoresClip, callbackFailureTerminatesAndRecovers and generatedRequestOwners with no unrecognized error output.

The later callback-lease refinement detaches the service reference before callback delivery or cancellation, and prevents an old reentrant send failure from terminating its successor. Its new callbackLeaseOwnershipAndReentrantCompletion regression is written. This later refinement remains UNVERIFIED. Earlier dispatcher results retain their exact prior-source boundary, with affected checks reopened. The mandatory FR165/FR165 Music final batch remains open. NativeVersion and source-admission metadata are intentionally pending the stable final batch.

H06map provenance wrong-root exceptions and H08supported1100point recursive simplification were reproduced, repaired and passed in the focused host suite. H11deep descriptor input exposed recursive canonical encoding on this interpreter; both decoder and encoder now normalize recursion exhaustion into CatalogError. Its final directed test passed. Wider malformed input, caller and fault campaigns remain open. No result establishes physical-watch acceptance.

## Mandatory preflight and output-delivery hard stop

The new personal instructions were read completely from their resolved source by root and both current-task subagents. Receipts record the exact paths, sizes and digests. Source-read arguments now explicitly override both configurable10000-token defaults. Earlier truncated reads and long-literal substitutions remain preserved with their actual qualified scope.

A stronger same-worker check proved another active truncation layer. With both explicit budgets1000000, the archive worker's full48439-byte RED log was saved first, then its model-visible response still omitted411tokens. The live peer's full60351-byte source was also saved first, then its model-visible response omitted3849tokens. Internal JavaScript receipt of a full payload does not establish full model-visible delivery.

Root changed only the documented top-level tool_output_token_limit in ~/.codex/config.toml to1000000, preserving a private exact backup and every other parsed setting. The same-worker checks above failed after this correction. The setting is saved, but its effective application to the running workers is UNVERIFIED. No model or runtime-context setting was changed. No claim is made that the provider or platform imposes an unavoidable limit.

Per the user's current personal hard-stop instruction, the affected code-reading/log-delivery route, workers, retries and tests are stopped. Both subagents returned preservation receipts. The task-owned idle Garmin SDK simulator was stopped. No external paid API was invoked. Provider token billing is unavailable through these tools.

All original reports, failures, source snapshots, new tests and applied repairs remain preserved in this worktree. The browser resource/proof regressions have54failing subcases and no production browser repair was applied. The complete file audit, state/error/resource matrices, required PBT/fuzz campaigns, final independent GREEN, merge and release remain OPEN. Full output delivery must be reverified through the affected worker's normal entry point after an explicit user resume and effective configuration reload. Followup work resumes this same change and checklist.
