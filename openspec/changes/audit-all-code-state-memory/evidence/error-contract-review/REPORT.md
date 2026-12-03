# Error necessity and typed-boundary review

This review covers each of the seventeen retained schedule-shape counterexamples, numeric JSON conversion and the pinned-file traversal. It also retains one newly reproduced combined invalid-UTC/ascent counterexample. All work is confined to SpaceFox reliability.

## The seventeen retained inputs

| Input | Original exception | Decision | Current handling |
| --- | --- | --- | --- |
| Selected launch omits `configuration_id` | `KeyError` | An explicit null represents an unknown model. An omitted key violates the fixed projection and can silently lose the selected rocket. | `ValueError` at the shared boundary. |
| Selected launch omits `country_id` | `KeyError` | An explicit null represents unknown origin. An omitted key must not clear known country context. | `ValueError` at the shared boundary. |
| Selected launch omits `launch_id` | `KeyError` | The countdown, assets and updates need one unambiguous launch identity. | `ValueError` at the shared boundary. |
| Selected launch omits `operator_id` | `KeyError` | An explicit null is supported. An omitted key must not silently replace the operator context. | `ValueError` at the shared boundary. |
| Selected launch omits `rescheduled` | `KeyError` | The source latch must be explicit so a partial row cannot silently clear the reschedule indicator. | `ValueError` at the shared boundary. |
| Selected launch omits `site_id` | `KeyError` | An explicit null is supported. An omitted key must not silently discard the known launch point. | `ValueError` at the shared boundary. |
| Selected launch omits `source_validated_utc` | `KeyError` | Update ordering and freshness need a supplied validated UTC epoch. | `ValueError` at the shared boundary. |
| Selected launch omits `stale` | `KeyError` | The source latch must be explicit so a partial row cannot silently mark old data fresh. | `ValueError` at the shared boundary. |
| Upcoming launch omits `source_validated_utc` | `KeyError` | Update ordering and freshness need a supplied validated UTC epoch. | `ValueError` at the shared boundary. |
| Upcoming `timing` is `null` | `TypeError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |
| Upcoming `timing` is `true` | `TypeError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |
| Upcoming `timing` is `0` | `TypeError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |
| Upcoming `timing` is `""` | `TypeError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |
| Upcoming `timing` is `[]` | `TypeError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |
| Upcoming `timing` is `{}` | `KeyError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |
| Upcoming launch omits `timing` | `KeyError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |
| Upcoming launch omits `timing.exact_utc` | `KeyError` | Refuse the incomplete or incorrectly typed Timing object before calculating a countdown. | `StateError` at the shared boundary. |

The malformed input is refused. The raw KeyError/TypeError failure mode is eliminated through one checked conversion to the existing immutable LaunchRecord, Timing, StableId and AcceptedLaunch types. Selected and upcoming rows use the same decoder. The durable schedule reader shares the LaunchRecord decoder. Callers receive the existing ValueError family. Valid explicit nulls remain supported.

## Other reviewed errors

| Case | Decision and implementation | Evidence |
| --- | --- | --- |
| Invalid source UTC combined with an ascent review | Validate LaunchRecord before comparing epochs. The reproduced `max(None, integer)` TypeError is eliminated. | `typed-boundary-red.log`, `boundary-author.log` |
| Integer conversion exceeds the interpreter limit | A boundary ProviderError remains necessary for a numeric token the selected standard-library representation cannot decode. The interpreter limit is observed in counterexample-results.json. An optional bad detail preserves the accepted primary observation and prior source state. | Integer regression and actual local HTTP optional-detail integration |
| Finite-range overflow from `1e309`, `-1e309`, `9.9e99999` | Preserve ordinary float values and reject nonfinite results directly in JSON parse_float. The later per-node float check is removed. | Numeric type/value controls in boundary-author.log |
| Recursive pin traversal | The iterator already uses an explicit stack and a visited set. Its call-stack failure mode is eliminated. Real JSON decoder recursion limits produce a contained fast-path refusal. | Retained source-fence-depth-red.log and current real-decoder/deep-pin controls |
| Wrong expectation that every page epoch must cover every launch epoch | Remove this obsolete test constraint. The oldest traversal page may precede a newer individual observation. A missing traversal epoch and records newer than the supplied clock still refuse. | selection-age-stale-red.log and affected-integration-author.log |

## Observed simplification

The captured feed contains two upcoming records. JSON decoding decreased from three calls to one. Each launch is converted to the existing domain type once. Recursive reconstruction, encoding and whole-feed validation for upcoming records is removed. The public validator still returns the exact accepted document and checks its canonical bytes once. These observations establish call-count reduction. No timing or physical-watch speedup is asserted.

## Verification and scope

The author set contains 23 unique passing affected tests, including the complete 16-case boundary run, the added deep-pin iterator case, three current selection-age cases, two actual local-HTTP/wire integration cases and the generated schedule serialization/restart model. All seventeen retained inputs were explicitly replayed with domain refusals. Original failing witnesses remain unchanged.

One initial integration command used the absent RolloverTest class name. Six executed tests passed, and the intended RolloverPublisherTest method passed in its separate corrected observation. The original loader ERROR remains visible. self-green.json reconciles the actual results and source identities.

The same retained independent peer reviews this frozen host batch and incorporates the current provider source delta into native source admission. Native SDK, memory and physical-watch acceptance retain their separate scopes.
