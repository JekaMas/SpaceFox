## Why

SpaceFox's wake-up jobs kept running after December 13, but the serialized
publisher refused to acquire a fresh schedule. GitHub Pages served a mixture of
exact files and empty HTTP 200 representations of the same files. The publisher
stopped at the first empty response and never reached provider acquisition.

## What Changes

Retry an unexpectedly empty Pages read within the existing observation deadline.
Keep the existing exact delivery, durable state, provider cadence and finality
checks. Verify manual publication and the next natural dispatch at the unchanged
public address.

## Capabilities

### New Capabilities

- `pages-readback-recovery` covers exact publisher observation after an
  empty successful Pages response.

### Modified Capabilities

None.

## Impact

The publisher and freshness check share the existing Pages GET adapter. Git
authority, Pages writes, Cloudflare scheduling and the watchface use their
existing entry points.
