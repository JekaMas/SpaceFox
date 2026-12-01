## ADDED Requirements

### Requirement: Safe notification and teardown
The watch face SHALL avoid unsubscribing or deregistering complication providers on a complication notification stack and SHALL detach ownership before provider teardown effects. It SHALL retain the existing four selections and accepted scene and schedule across recoverable provider errors.

#### Scenario: Notification after the display goes low
- **WHEN** a selected complication notification arrives after the display reports LOW or OFF
- **THEN** the notification performs no provider teardown and the next eligible OS display event or frame applies the lifecycle transition

#### Scenario: Teardown reenters
- **WHEN** provider teardown synchronously invokes another teardown
- **THEN** each owned subscription is attempted at most once and no new acquisition begins until teardown returns

#### Scenario: Stop during acquisition
- **WHEN** a provider synchronously stops the owner during callback registration or subscription acquisition
- **THEN** the canceled acquisition cannot reactivate it, any successfully acquired stale subscription is released, and a later active lifecycle can acquire its selections again

### Requirement: Canceled timer deliveries have no effects
The watch face SHALL invalidate a timer delivery and release its view callback before requesting SDK timer stop. A delayed delivery from that timer SHALL perform no work or modify a successor. Recoverable SDK start or stop exceptions SHALL preserve local ownership consistency and allow remaining lifecycle cleanup to finish.

#### Scenario: Timer stop fails
- **WHEN** the SDK throws while stopping a resume or optional image timer
- **THEN** the timer is locally detached, its retained callback is inert, and field and visual cleanup continues

#### Scenario: A successor already exists
- **WHEN** an old queued timer callback arrives after a later show has created another timer
- **THEN** the old delivery cannot clear the new timer, refresh fields, change display readiness or request a frame

#### Scenario: Timer start fails
- **WHEN** SDK timer start throws after retaining the callback
- **THEN** the failed callback is canceled, no timer remains owned, and the next eligible resume or optional image preparation can try again

### Requirement: Real-owner event sequence regression
Regression tests SHALL exercise the production subscription and view owners with controllable provider, display, clock and timer substitutes. Generated variable-length event traces SHALL include show, hide, HIGH, LOW, OFF, timer scheduling and delivery of current or canceled callbacks. They SHALL assert ownership and canceled-delivery invariants after every event and after trace completion on FR165 and FR165 Music.

#### Scenario: An arbitrary display and timer trace
- **WHEN** a reproducible generated trace interleaves display events with current, consumed and canceled timer deliveries
- **THEN** each event and the final hidden state satisfy the lifecycle and resource ownership invariants using the production owners and fake external effects
