## Why

SpaceFox's public schedule stopped advancing after an Actions deployment was
armed and a pre-POST GitHub Pages read returned HTTP 503. Repeated dispatches
could neither prove that the old POST was skipped nor start new work. A separate
native cache failure can also suppress the same committed schedule for the
remainder of a foreground process.

## What Changes

- Recover a positively identified pre-POST readback failure without silently
  assuming that an ambiguous or active Pages request never happened.
- Permit bounded foreground retry of a known complete pointer after transient
  admission failure. Keep the publisher stamp in charge of ordering when a
  missing selected slot must be replaced with a newer revision.
- Record the ordinary and faulted source-to-watch paths, their evidence and
  external limits. Release the hosted repair and native recovery together as
  SpaceFox 0.2.21.
- Absorb temporary public Pages read errors within the current attempt, then
  alert from the public watch snapshot when no source validation is visible
  for two normal refresh intervals.

## Capabilities

### New Capabilities

- `schedule-recovery`: exact deployment and watch schedule recovery through the
  existing publisher and native owners.

### Modified Capabilities

- None.

## Impact

Publisher recovery, foreground schedule admission, trusted snapshot storage,
controlled regression tests and the application version. No new service, wire
format or provider load policy is required.
