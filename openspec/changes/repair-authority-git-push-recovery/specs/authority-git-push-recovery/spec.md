## ADDED Requirements

### Requirement: Recover an uncertain authority push through exact readback

Every Git authority writer SHALL preserve its expected-base lease, source
identity, original commit, and bootstrap atomicity. A failed push SHALL
produce an actionable sanitized diagnosis. A write with an uncertain
acknowledgment SHALL only be treated as completed when the authenticated
state, anchor and source refs identify the exact intended operation.

#### Scenario: The acknowledgment is lost after the commit lands

- **WHEN** an uncertain push reports failure after the intended commit lands
- **THEN** exact current authority SHALL confirm the original operation without another state mutation
- **AND** the same rule SHALL apply if a first attempt lands just before a retry's stale-lease reply

#### Scenario: The original authority remains unchanged after a transport failure

- **WHEN** a known transport interruption occurs and current source, anchor and base are still exact
- **THEN** one retry MAY send the same commit and leases within the existing per-process deadline
- **AND** each intended reservation and deployment remains associated with its original identity

#### Scenario: Authority changed, readback failed or Git explicitly refused

- **WHEN** a competing writer or source change is observed, authority cannot be verified, or Git explicitly refuses the write
- **THEN** the writer SHALL preserve the durable authority and report the refusal without retrying an unverified write
- **AND** an incomplete bootstrap ref pair SHALL NOT grant creation or completion permission
