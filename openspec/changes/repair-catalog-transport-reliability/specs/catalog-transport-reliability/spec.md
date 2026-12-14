## ADDED Requirements

### Requirement: Retry an interrupted catalog GET within the existing budget

The metadata collector SHALL distinguish a known transport interruption from
an invalid response or unexpected worker error. It SHALL give a known transient
GET at most one immediate retry per invocation, subject to the configured
invocation request limit and existing source-first authority.

#### Scenario: An interruption has a valid response on retry

- **WHEN** a catalog GET is interrupted and quota permits another attempt
- **THEN** the collector SHALL durably account for its failure before reserving the retry
- **AND** the second GET SHALL require a distinct durable reservation and exact validation before changing the staged traversal

#### Scenario: Transport exhaustion remains observable

- **WHEN** the retry also fails or the invocation cannot retry because its allowed request capacity is exhausted
- **THEN** the collector SHALL report the classified failure and retain the failed attempts and ordinary backoff
- **AND** the next eligible invocation SHALL resume the exact durable prefix under normal source and quota checks

#### Scenario: A response or worker is refused

- **WHEN** an HTTP status, framing, MIME type, body or actual worker failure is invalid for the collection
- **THEN** the collector SHALL report the refusal, retain the previous complete candidate and preserve accepted source facts
- **AND** an HTTP 429 SHALL retain existing Retry-After handling without a transport retry
