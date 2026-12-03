# SpaceFox 0.2.23

This reliability update addresses resource retention, callback ownership and recovery paths in the native watch face. It retains the existing four configurable fields, static rocket artwork, launch-site map and local T−/T+ countdown.

## Changes

- Release partially acquired LOW fonts and bitmap resources after preparation failures, display transitions and application stop. A later healthy frame can reacquire them.
- Refuse failed native bitmap allocations before accessing the bitmap context.
- Normalize stored snapshot numbers and optional launch points before typed use. Malformed stored values preserve the accepted scene and allow a later valid update to recover.
- Reuse one synchronous checksum workspace per application VM. Digest completion resets it, checksum failure clears it and application stop releases it.
- Decode selected and upcoming schedule records through the same typed conversion. A complete feed is parsed once. Invalid JSON numbers and record shapes have controlled refusal and recovery paths.
- Preserve valid launch observations when an optional provider detail is malformed. Keep traversal timestamps distinct from individual launch observation timestamps.
- Consolidate the signed export into one SDK IQ build. Standalone device programs come from matching program variants in that signed export.

## Verification

The retained software evidence includes the exact 102-selector native regression set for each Forerunner 165 profile, directed font and bitmap failures, stored-value and animation-descriptor mutations, and nineteen separately recorded state-owner campaigns. Current observations and retained observations identify their own compiled source boundaries. The resource benchmark uses ordinary Storage callbacks and the 131,072-byte watch-face memory budget.

The complete audit retains the original failures, fixes, independent review and file-by-file dispositions. Finite tests cover the recorded input domains. Physical acceptance of this corrected release remains unobserved until a watch has actually run it. [Audit progress](../openspec/changes/audit-all-code-state-memory/PROGRESS.md)

## Installation

Update SpaceFox through its existing Connect IQ listing. A manual USB installation uses the PRG for the exact watch model from the release ZIP. The IQ file is the Store export. [Installation guide](INSTALLATION.md)

The production application identity and signing key are preserved for updates. Release metadata records the signed package, source revision and actual GitHub and Garmin delivery observations. [Release process](../docs/RELEASE_AND_UPDATES.md)
