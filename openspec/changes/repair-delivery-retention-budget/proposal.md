## Why

The scheduled SpaceFox publisher rejected a replacement requiring the current
snapshot and the preceding generation's immutable files. Each snapshot fit its
own budget. A single-snapshot byte ceiling prevented the shared delivery
from ever reaching deployment.

## What Changes

Use the existing two-snapshot retention rule to derive the complete delivery
byte ceiling. Apply it to preflight, reconstruction and the read-only scheduling
probe. Keep each snapshot independently bounded and retain exact file checks.

## Capabilities

### New Capabilities

- `delivery-retention-budget` covers the complete two-generation Pages delivery bound.

### Modified Capabilities

None.

## Impact

Publisher preflight, export, recovery and scheduling observation use the same
aggregate bounds. The wire format and public URL continue to use their existing entry points.
