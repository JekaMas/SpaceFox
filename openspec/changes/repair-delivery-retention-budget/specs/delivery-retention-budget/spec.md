## ADDED Requirements

### Requirement: Bound publication by its exact retained snapshot union

A Pages delivery SHALL contain the complete current snapshot and the immutable
files of its immediate predecessor. Each snapshot SHALL independently meet the
1 MiB and 256-file bounds, including its text transport. The complete delivery
SHALL be bounded by the sum of the two snapshot limits. The current snapshot
SHALL supply the mutable roots and all overlapping paths.

#### Scenario: Two valid snapshots exceed the single snapshot byte limit together

- **WHEN** the exact current and predecessor union exceeds 1 MiB but meets the derived 2 MiB and 512-file bounds
- **THEN** preflight, reconstruction and exact readback SHALL accept the complete delivery if its ordinary checks also pass
- **AND** the read-only scheduling probe SHALL recognize the same envelope

#### Scenario: A delivery exceeds its permitted bounds or omits protected bytes

- **WHEN** a snapshot exceeds its own bound, the union exceeds its derived bound or authenticated bytes are missing or changed
- **THEN** the publisher SHALL refuse the invalid data with its existing state and quota protections

#### Scenario: Publication advances again

- **WHEN** a third generation is prepared after the second generation has been promoted
- **THEN** its delivery SHALL contain only the third and immediate second generation's required files
- **AND** durable recovery SHALL use the exact saved deployment union
