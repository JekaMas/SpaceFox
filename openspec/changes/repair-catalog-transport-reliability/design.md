## Diagnosis

Two hosted failed metadata attempts stopped with the same generic worker
message after 16 and 14 seconds from reservation. Both were shorter than the
20-second worker process deadline. The older adapter discarded the child
failure subtype. On each next eligible ordinary run the same page was accepted.
The failed reservations, staged pages and accepted launch source state remained
durable.

Real loopback socket disconnect reproduces that generic message, aborting the
invocation even with a healthy response available immediately. Separate
controls show why guessing from the message would be unsafe. Worker expiry,
process launch failure and invalid response all previously shared it. The exact
historical child error remains unknown.

## Decision

The child sends fixed, classified protocol results. A process timeout, socket
timeout, connection interruption or temporary DNS failure identifies a GET that
can be retried. Invalid worker output, invalid HTTP framing, malformed data and
unexpected HTTP status keep the ordinary refusal path. The child boundary
carries fixed messages and the already bounded response, while exceptions and
raw payloads stay out of failure logs.

The collector can try the failed GET once more in the same invocation. Before
this retry it records the first request as failed, preserving the source-first
gate and rolling allowance. It omits adding a new failure cooldown only for this
one eligible retry. Starting the retry still requires a distinct durable
reservation. A failed retry or a failed attempt without remaining capacity
uses ordinary failure and the existing cooldown. HTTP 429 continues to account
for the slot and honor Retry-After. If the source-first gate changes before the
retry reservation, the collector reports the deferral.

Prior pages and ready candidates remain immutable. A crash or a stale source can
leave an uncertain reservation to the existing recovery delay. Resume
validates the same missing URL under the current source commit and does not
renew any accepted source time.
