## Why

After schedule publication recovered, the separate catalog metadata step still
failed intermittently and caused failed workflow notifications. The next
ordinary run resumed the same page after durable backoff. A single recoverable
transport interruption should use remaining authorized capacity in the current
run when it can.

## What Changes

Provide precise, sanitized transport and worker failure messages. Allow one
same-invocation retry of a catalog GET after a confirmed transport interruption
when the existing request budget allows it. Each attempted GET still consumes
its own durable reservation.

## Capabilities

### New Capabilities

- `catalog-transport-reliability` covers bounded retry and explicit failure
  handling for off-watch catalog collection.

### Modified Capabilities

None.

## Impact

The off-watch collector and its existing request ledger handle the failure.
Existing schedule publication, catalog content validation, and write authority
continue through their ordinary entry points.
