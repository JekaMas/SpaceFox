## Why

The metadata workflow repeatedly failed while reading launcher configurations
at offset 400. The schedule publisher and freshness monitor continued to
work. A restart of the Models table with the same query repeatedly reached
the same boundary.

## What Changes

Order new launcher configuration requests by name and maiden-flight date.
Bind pagination links to that query and resume incomplete older drafts
from the first Models page. Keep earlier verified tables and accepted catalog
proofs. Distinguish invalid duplicate IDs within one response from overlap
between pages.

## Capabilities

### New Capabilities

- `catalog-identity-recovery` covers restart and identity validation in the catalog collector.

### Modified Capabilities

None.

## Impact

The existing off-watch catalog collection keeps the same API version,
schema, source-first priority and request allowance.
