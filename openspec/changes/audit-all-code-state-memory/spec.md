# Complete code and runtime reliability audit

## Required properties

| ID | Guarantee | Required evidence |
| --- | --- | --- |
| A01 | Every tracked source, captured source, script, generated source and embedded executable body has an explicit per-file review. Every remaining file has a content/provenance/dependency disposition. | Full baseline ledger, added-path reconciliation and actual review receipts. |
| A02 | Every state owner defines its states, contextual event classes, accepted/rejected/duplicate transitions and effects. Cross-owner callbacks enter the owning transition before effects. | State/event tables, production-boundary event models and directed traces. |
| A03 | Every throw, external failure, early/silent failure and catch has a specified observable outcome, retained ownership, recovery owner and retry/termination condition. | Per-file failure ledger and injected failure/recovery tests. |
| A04 | Every acquired resource has one current owner. Completion, error, replacement, cancellation, hide/settings/stop release or transfer each reference explicitly. Canceled callbacks cannot act on newer ownership. | Acquisition/transfer/release table, reentrant fault tests and actual SDK resource checks. |
| A05 | Provider JSON conversion errors belong to ProviderError, preserving specific existing ProviderError reasons. An optional malformed detail cannot discard a valid primary schedule observation. | Oversized integer counterexample and real updater/publisher integration regression. |
| A06 | Selected/upcoming/terminal feed identities fail through the documented ValueError family for invalid types and shapes. Valid typed identities retain their existing semantics. | Captured valid-feed control and identity-shape mutation regressions. |
| A07 | PBT computes expected transitions and effects independently, asserts after every event and at trace end, and measures required applied/rejected event classes. Suppressing a required effect makes the oracle fail. | Causal generators, required coverage matrices and negative mutation controls. |
| A08 | Time, timers, provider/request/storage responses and failures are explicit controllable inputs in state-model tests. Real rendering/resource checks cover effects intentionally substituted by logical tests. | External-port inventory and complementary native SDK cases. |
| A09 | Every current input/decoder boundary has a reproducible fuzz corpus, mutation grammar, expected refusal/recovery family and bounded work/ownership assertions. | Boundary inventory, retained failing/minimized inputs and campaign receipts. |
| A10 | Maintained test and tool entry points compile against current APIs. Historical captured evidence retains its original source identity and qualified scope. | Caller/proof reachability, current entry-point runs and historical dispositions. |
| A11 | The final verification set reconciles retained valid greens with newly invalidated checks. Missing coverage remains open. | Command/source receipts, independent peer review and final checklist. |
| A12 | Release claims identify signed bytes, source, public GitHub and Garmin observations. Physical-watch report attribution requires its actual Store version and symbols. | Sanitized report binding, exact release metadata and observed public package. |

## Coverage limits that remain visible

Finite PBT/fuzz campaigns establish the recorded properties over their executed inputs. Firmware behavior, native VM internals and physical-watch acceptance require their own observations. An absent physical report or an unreachable installed PRG remains an explicit evidence gap.
