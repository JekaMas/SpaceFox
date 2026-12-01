## 1. Audit and reproduction

- [x] 1.1 Audit dispatch, provider, durable intent, Pages, delivery, native storage and presentation, with evidence for the observed freeze.
- [x] 1.2 Reproduce the exact publisher and native recovery failures with deterministic inputs.

## 2. Repair and verify

- [x] 2.1 Recover proven pre-POST failures while preserving ambiguous-outcome fencing and exact readback.
- [x] 2.2 Recover the same source pointer and missing selected slot on the watch within the existing lifecycle and budgets.
- [x] 2.3 Verify all affected publisher and native boundaries, then independently review the exact batch.

## 3. Publish and observe

- [x] 3.1 Publish and observe the repaired live schedule from GitHub Actions and Pages.
- [x] 3.2 Build and publish the next signed native package and record actual Garmin submission and availability status.

The GitHub release and live schedule receipts are in [PUBLICATION.md](evidence/PUBLICATION.md).
Garmin verified the signature, accepted the update for review and made
version 0.2.21 available in the public Connect IQ listing.

## 4. Pages retry and live freshness

- [x] 4.1 Add bounded transient public GET retries and verify exhaust, deadline and unchanged deployment finality.
- [x] 4.2 Wire a read-only freshness alert and verify thresholds, stale HTTP 200, malformed feeds and recovery.
- [x] 4.3 Independently review the hosted batch and observe the freshness workflow in GitHub Actions.

See [PAGES-RESILIENCE.md](evidence/PAGES-RESILIENCE.md) for author, independent,
and hosted verification.
