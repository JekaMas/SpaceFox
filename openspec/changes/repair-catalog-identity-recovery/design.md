## Diagnosis

Two independent failed checkpoints, separated by nearly 16 hours, converge
on the same Models offset 400 and declared count 534. The last request had no
matching cached page or ETag. Its earlier pages contained 400 distinct model
IDs, matching the prior complete corpus at those positions.

The preceding page ends with ID 72 and the prior accepted next page begins
with ID 171. Both are named Soyuz STB, and they have different maiden-flight
dates. A different order within that tie can repeat a row across the boundary.
The rejected response was never stored, so its repeated ID cannot be confirmed.
A controlled replay substitutes the recorded neighboring row and reproduces
the refusal with the same count.

## Decision

Use the model query `ordering=name,maiden_flight`. Both fields are listed
for launcher configurations, and comma-separated ordering is documented
by the API framework. The collector verifies that all pagination URLs
retain the exact ordering. A captured 534-ID replay with that secondary
order separates the Soyuz pair at offset 400 and preserves the same rows.
One Falcon 9 pair still shares both ordering fields, within the same
page in this corpus. The collector keeps all existing count, uniqueness,
pagination and exact-byte checks. [LL2 launcher configuration fields](https://ll.thespacedevs.com/2.3.0/launcher_configurations/?format=api&ordering=maiden_flight) · [OrderingFilter documentation](https://www.django-rest-framework.org/api-guide/filtering/#orderingfilter)

Accepted proofs remain immutable and validate against their own original
query. This permission applies to proof validation. New GETs use the single
current query. An incomplete staged prefix under the older ordering is
verified before restarting Models and any staged downstream table. Retain
the earlier stage, unchanged source ages, the previous complete candidate and
independently valid cache identities. The collector keeps the same quota,
per-invocation cap and working-set bounds.

An overlap across pages charges the request and restarts the affected table
through existing recovery. Duplicate IDs within a single body are a hard
response refusal and retain the valid prefix. Neither case contributes rows
to a complete candidate.
