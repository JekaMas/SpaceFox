## Decision

Make the literal path the ordinary request. When Pages returns HTTP 200 with an
empty body and the read requires a nonempty file, repeat the request once and
then vary its cache key by percent-encoding one unreserved ASCII letter or digit
in the filename. [RFC 3986 §2.3](https://www.rfc-editor.org/rfc/rfc3986.html#section-2.3)
defines these spellings as equivalent. The origin, resource path and literal
`.txt` suffix stay fixed, including the text transport MIME check.

Stop at the first substantive response, an exhausted set of equivalent spellings
or the existing deadline. A 404 after an empty 200 cannot establish an empty site.
The observed bytes still pass the existing exact root, complete delivery and
ending root checks. A nonempty mismatch can never advance the publisher or be
retried as an empty response. Existing transport-error retries keep their
attempt count and Retry-After behavior. Pages POST remains single-shot.

The pre-POST evidence gate admits the complete, exact group from the reader
that was on main during the incident, alongside the already recognized source
group. Mixing functions from different revisions does not qualify an origin.

## Discriminators

| Hypothesis | Predicted signal | Observation |
| --- | --- | --- |
| Timer stopped | No new scheduled publisher dispatches | Refuted. Natural dispatches continued, and failed in prepare. |
| Git lost the current snapshot | Active or pending root cannot supply exact saved files | Refuted. Authoritative Git retained active generation 570, no pending, and a terminal successful deployment with all expected hashes. |
| The producer itself discarded response bytes | Independent HTTPS would always retrieve the correct response while the Python worker returned empty | Refuted. Both independent HTTPS and the worker received genuinely empty entities with matching response metadata. |
| A permanently missing file blocked recovery | The same path would lack exact bytes across caches and request spellings | Refuted for the incident capture. Exact bytes were retrieved for all 116 saved files. |
| Different caches serve empty and exact HTTP 200 bodies | Direct requests can exhibit 0-byte or exact entities for the same path and deployment, and an equivalent URL spelling can retrieve the saved bytes | Confirmed on macOS and the Ubuntu runner. The internal Pages cause is unobserved. |

See [observations](evidence/OBSERVATIONS.md).
