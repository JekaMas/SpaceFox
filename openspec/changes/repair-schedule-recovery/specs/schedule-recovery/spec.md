## ADDED Requirements

### Requirement: Recovery of a proven pre-deployment failure

The publisher SHALL automatically admit a new attempt of the exact retained
candidate when the previously armed attempt is positively proven to have failed
before its Pages POST. The authority SHALL require the originating repository,
source, run, attempt and completed deploy step together with exact pre-POST
evidence. Publish and promotion SHALL still require complete exact readback.

#### Scenario: An armed deployment fails on a schedule file read

- **WHEN** an exact originating deploy observation reports a before-POST error in a mutable schedule root, transport sidecar or immutable member
- **AND** the durable Pages intent reports no started deployment and the original attempt evidence proves POST was not reached
- **THEN** the next run SHALL be able to retry with a new intent and preserve provider facts and quota

#### Scenario: A remote deployment outcome is ambiguous

- **WHEN** a Pages POST may have happened and its final outcome remains unknown
- **THEN** the publisher SHALL retain the existing intent and SHALL NOT POST a competing deployment or promote unverified content

#### Scenario: An armed deployment cannot finish its local preflight

- **WHEN** current deploy setup, authority, OIDC or site observation raises an exception before attempting POST
- **THEN** the exact originating step SHALL report a before-POST outcome that a later run can verify
- **AND** a POST call or its subsequent polling SHALL NOT emit that outcome

### Requirement: An accepted schedule can recover on the watch

The watch SHALL retain the current source identity and admitted facts through a
transient schedule failure. It SHALL retry access to a failed same-source
committed snapshot on subsequent eligible lifecycle work subject to a bounded
retry interval. Successful duplicate snapshots SHALL be idempotent.

#### Scenario: A foreground slot read fails temporarily

- **WHEN** one foreground admission of a complete trusted pointer fails before the slot can be read
- **THEN** same-window duplicate notifications SHALL remain suppressed
- **AND** a later eligible notification or foreground wake SHALL accept the same pointer once storage recovers

#### Scenario: The selected durable slot is missing

- **WHEN** the current pointer's publisher stamp is intact, its selected slot is missing and an HTTPS response provides a newer publisher revision
- **THEN** the watch SHALL restore it by committing an inactive slot and then its pointer
- **AND** a lower or unverified same-version response SHALL NOT replace it
