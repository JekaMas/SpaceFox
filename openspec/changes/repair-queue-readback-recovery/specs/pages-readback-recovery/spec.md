## ADDED Requirements

### Requirement: Retry unexpectedly empty public Pages responses

The publisher SHALL recover an unexpectedly empty HTTP 200 public Pages read
within the existing observation deadline using only the same public resource.
It SHALL preserve the exact artifact, deployment finality and provider quota
requirements of ordinary publication.

#### Scenario: A Pages response is empty before an intact response

- **WHEN** a Pages cache serves an empty HTTP 200 for a nonempty root, sidecar, or closure file
- **AND** an equivalent same-resource GET returns intact bytes before the observation deadline
- **THEN** exact root and complete closure observation SHALL continue using the intact bytes
- **AND** successful ordinary publication SHALL continue to observe genuine source validation times

#### Scenario: No exact observation can be established

- **WHEN** readback remains empty, a nonempty response disagrees with the authoritative bytes, or the root switches during observation
- **THEN** the publisher SHALL refuse the observation without creating a deployment or promoting unverified bytes
- **AND** HTTP 404 following an empty HTTP 200 SHALL NOT constitute proof of an empty site

#### Scenario: A prior deployment attempt failed before the Pages POST

- **WHEN** the exact earlier deployed reader and completed originating attempt prove the Pages POST was not reached
- **THEN** a new attempt MAY use the exact durable pending artifact and existing source facts
- **AND** a mixed or unknown implementation or ambiguous Pages finality SHALL NOT grant POST or promotion permission
