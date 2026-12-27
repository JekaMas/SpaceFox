## Why

A single failed Git push stopped schedule prepare after the new candidate had
already been saved. The publisher called the failed push a CAS conflict
without checking how the authoritative refs had changed. The next callback
published the saved candidate.

## What Changes

Centralize authority push outcome handling for bootstrap, publisher state,
deployment journals and scheduling witnesses. Separate refusal, confirmed
commit, competing authority and temporary transport interruption. Permit one
retry of the original leased push after reading unchanged authority.

## Capabilities

### New Capabilities

- `authority-git-push-recovery` covers recovery and diagnostics for durable Git writes.

### Modified Capabilities

None.

## Impact

Git authority writers retain their existing leases, exact commit identities,
source checks and process deadlines. The update timers and wire formats use
their existing entry points.
