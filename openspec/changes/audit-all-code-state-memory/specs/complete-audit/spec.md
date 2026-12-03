## ADDED Requirements

### Requirement: A01 Complete file coverage
The implementation and audit MUST establish the following guarantee. Every tracked source, captured source, script, generated source and embedded executable body has an explicit per-file review. Every remaining file has a content/provenance/dependency disposition.
Required evidence is Full baseline ledger, added-path reconciliation and actual review receipts.

#### Scenario: Full baseline and added-path reconciliation
- GIVEN Use baseline341656ee and the complete tracked/new file inventory with each full-body receipt.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A02 Explicit state and event ownership
The implementation and audit MUST establish the following guarantee. Every state owner defines its states, contextual event classes, accepted/rejected/duplicate transitions and effects. Cross-owner callbacks enter the owning transition before effects.
Required evidence is State/event tables, production-boundary event models and directed traces.

#### Scenario: Reachable transition matrix
- GIVEN Use every current state owner, its public event wiring and independently generated contextual traces.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A03 Error containment and recovery
The implementation and audit MUST establish the following guarantee. Every throw, external failure, early/silent failure and catch has a specified observable outcome, retained ownership, recovery owner and retry/termination condition.
Required evidence is Per-file failure ledger and injected failure/recovery tests.

#### Scenario: Failure and recovery outcomes
- GIVEN Inject each recorded external failure and silent refusal at its owning production boundary.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A04 Resource ownership and release
The implementation and audit MUST establish the following guarantee. Every acquired resource has one current owner. Completion, error, replacement, cancellation, hide/settings/stop release or transfer each reference explicitly. Canceled callbacks cannot act on newer ownership.
Required evidence is Acquisition/transfer/release table, reentrant fault tests and actual SDK resource checks.

#### Scenario: Completion cancellation and replacement
- GIVEN Drive acquisition, synchronous reentry, completion, replacement, settings, hide and stop with late callbacks retained.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A05 Provider failure family
The implementation and audit MUST establish the following guarantee. Provider JSON conversion errors belong to ProviderError, preserving specific existing ProviderError reasons. An optional malformed detail cannot discard a valid primary schedule observation.
Required evidence is Oversized integer counterexample and real updater/publisher integration regression.

#### Scenario: Optional provider detail refusal
- GIVEN Provide a valid primary response followed by malformed optional detail JSON and preserve reservation outcomes.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

#### Scenario: Finite numeric conversion
- GIVEN standard JSON finite integer and float values and the retained numeric overflow inputs
- WHEN provider JSON is decoded
- THEN valid numeric types and values are preserved and unsupported numeric conversion is refused through ProviderError at the input boundary

### Requirement: A06 Typed feed identities
The implementation and audit MUST establish the following guarantee. Selected/upcoming/terminal feed identities fail through the documented ValueError family for invalid types and shapes. Valid typed identities retain their existing semantics.
Required evidence is Captured valid-feed control and identity-shape mutation regressions.

#### Scenario: Selected upcoming and terminal identities
- GIVEN Start from captured current selected/upcoming/terminal feeds and change a single identity or required field.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

#### Scenario: Shared typed launch decoding
- GIVEN the captured complete feed with two upcoming launches and the retained malformed record inputs
- WHEN the feed is validated
- THEN JSON is decoded once and selected and upcoming rows use the existing immutable LaunchRecord and Timing invariants before epoch arithmetic
- AND valid explicit nulls and the canonical accepted document are preserved

#### Scenario: Traversal and individual observation epochs
- GIVEN a traversal whose oldest page precedes a newer individually validated launch
- WHEN the complete feed is validated with an explicit clock
- THEN the supplied traversal epoch is preserved and a launch newer than that clock is refused

### Requirement: A07 Independent sequence oracles
The implementation and audit MUST establish the following guarantee. PBT computes expected transitions and effects independently, asserts after every event and at trace end, and measures required applied/rejected event classes. Suppressing a required effect makes the oracle fail.
Required evidence is Causal generators, required coverage matrices and negative mutation controls.

#### Scenario: Per-event model and required dispositions
- GIVEN Generate variable event chains against independent state/effect models with mandatory per-run event dispositions.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A08 Controlled external effects
The implementation and audit MUST establish the following guarantee. Time, timers, provider/request/storage responses and failures are explicit controllable inputs in state-model tests. Real rendering/resource checks cover effects intentionally substituted by logical tests.
Required evidence is External-port inventory and complementary native SDK cases.

#### Scenario: Logical ports and real resource boundary
- GIVEN Supply time, timeout, provider, request and storage events through fake ports and complementary real SDK resource runs.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A09 Decoder and input fuzzing
The implementation and audit MUST establish the following guarantee. Every current input/decoder boundary has a reproducible fuzz corpus, mutation grammar, expected refusal/recovery family and bounded work/ownership assertions.
Required evidence is Boundary inventory, retained failing/minimized inputs and campaign receipts.

#### Scenario: Finite boundary mutation and replay corpus
- GIVEN Mutate each inventoried input/decoder boundary from real corpus data and retain minimal causal counterexamples.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A10 Current executable entry points
The implementation and audit MUST establish the following guarantee. Maintained test and tool entry points compile against current APIs. Historical captured evidence retains its original source identity and qualified scope.
Required evidence is Caller/proof reachability, current entry-point runs and historical dispositions.

#### Scenario: Maintained callers and historical proof scope
- GIVEN Compile and execute each maintained current selector against current APIs while retaining historical source snapshots.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A11 Evidence reconciliation
The implementation and audit MUST establish the following guarantee. The final verification set reconciles retained valid greens with newly invalidated checks. Missing coverage remains open.
Required evidence is Command/source receipts, independent peer review and final checklist.

#### Scenario: Required set and independent acceptance
- GIVEN Reconcile retained valid GREEN observations and directly invalidated checks, then independent repair/review.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open

### Requirement: A12 Release and physical attribution
The implementation and audit MUST establish the following guarantee. Release claims identify signed bytes, source, public GitHub and Garmin observations. Physical-watch report attribution requires its actual Store version and symbols.
Required evidence is Sanitized report binding, exact release metadata and observed public package.

#### Scenario: Signed source-bound public delivery
- GIVEN Bind the new signed package to source, GitHub/tag, public Garmin observation and physical report symbols.
- WHEN the complete required verification is reconciled
- THEN the guarantee holds for every recorded required boundary and unsupported, missing or failed evidence remains open
