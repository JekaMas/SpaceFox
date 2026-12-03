# Release and updates

The current public format is `native-motion-v3`, envelope schema 3 with SFR1M at `/feed.json`. SFR1 primitives inside SFR1M are implementation dependencies, not a separate supported public format. Retired wire versions, old static exporters, migration and cross-version gates are not passed compatibility checks. Preserve same-format atomic activation and recovery, exact artifact/digest closure, source age and quota limits. An older content generation in the same format is recoverable content, not a different wire format.

On 3 December 2026 version [0.2.23](https://github.com/JekaMas/SpaceFox/releases/tag/v0.2.23) was published on GitHub and observed on the refreshed anonymous Garmin listing. The signed export identifies source `a9939e032fbad3d65e751ec255ee0faf813e1b87` and native identity `60ab14d1`. Garmin verified the package and signature, Submit completed, and the owner page showed Internal32. Physical corrected-watch execution and report attribution remain unobserved. [Current publication record](../openspec/changes/audit-all-code-state-memory/evidence/release-023/PUBLICATION.md)

The complete code/state/resource audit records native software acceptance, exact source applicability, original failures and the two remaining physical tasks. Version 0.2.22 is retained as the historical predecessor with its original signed-byte and delivery observations. [Current audit](../openspec/changes/audit-all-code-state-memory/RESUME.md) · [Predecessor publication](../openspec/changes/spacefox-watchface/evidence/fr165m-store30-crash/PUBLICATION.md)

## What changes

| Change | Delivery |
| --- | --- |
| Watch-face code, permissions, renderer or embedded fonts | Build and sign a new version; use USB/MTP for a private PRG or the approved Garmin Store route for an IQ package. |
| Rocket art, site, map or supported data in the current format | Validate the catalog and publish a complete digest-bound Pages generation; the watch stages and accepts it under the current-format rules. |
| Schedule or status | The autonomous publisher updates the static feed; the watch calculates countdown seconds locally. |
| Publisher or Actions code | A reviewed source change affects the publisher, not installed watch-face code. |

See [autonomous updates](AUTONOMOUS_UPDATES.ru.md), [cloud delivery](CLOUD_DELIVERY.md), [publisher state](PUBLISHER_STATE.md), and the [visual catalog](GLOBAL_VISUAL_CATALOG.md). A dispatch alone is not publication proof. Current source age changes only after a real successful source check, not a catalog build or artificial version change.

## Signing and release boundaries

The production UUID and signing identity are stable. Use the same protected developer key for updates; keep keys and recovery secrets outside Git, Pages and data jobs. `release/signing-identity.json` holds public identity and backup digest information, not the private key. The [public signing identity record](../release/signing-identity.json) describes the observed local custody and restore checks; copies on one Mac do not prove offsite recovery. Consult `python3 -B -m tools.release --help`, the [handoff](../release/HANDOFF.md) and the owner-held recovery instructions before an authorized build or recovery. Do not generate a replacement identity for an existing production app.

Garmin's platform and review requirements need rechecking against the current [developer documentation](https://developer.garmin.com/connect-iq/) and [review guidelines](https://developer.garmin.com/connect-iq/articles/app-review-guidelines/Overview.html) before submission. The owner publishes through the existing Garmin account and SpaceFox listing. The [owner review](../openspec/changes/spacefox-watchface/evidence/publication-owner-review.md) retains the account and intended-use declarations. Personal ages remain private. Record submission, approval and public package delivery for each version. Source publication is not Garmin approval. MIT covers original source and specifications; third-party rights remain in [THIRD_PARTY_NOTICES](../THIRD_PARTY_NOTICES.md).

The [previous public document](https://github.com/JekaMas/SpaceFox/blob/59f16c43b453db0573a43d5ebec98a0b019a08fd/docs/RELEASE_AND_UPDATES.md) retains the original dated research and source links. Historical observations retain their original evidence boundaries.


## Candidate packaging and update identity

The candidate packaging tool requires a clean source revision, the existing external RSA4096 developer key and a new external output directory. `python3 -B -m tools.release --help` describes the arguments. For an update, `--previous` binds the retained prior receipt and IQ, verifies its digest and requires the same UUID/key and a strictly higher version. For an update, use the exact original receipt and matching IQ identified by `release/signing-identity.json` under `latest_release`. That policy records the public source revision, package digest and original receipt digest. The current predecessor for the next update is 0.2.23. Earlier export-time predecessors retain their original release records. The 0.1.18 Garmin submission and GitHub publication are recorded separately from physical delivery. Build/export and cryptographic verification do not establish migration, physical installation or Store acceptance. Signed receipts retain their original compiled-source bounds; later documentation edits do not establish an exact current-tree match or require a new binary.

Official mode additionally validates supplied key-backup and restore evidence; it does not independently establish custody. Keep keys, recovery passwords and protected backups outside Git, data jobs and Pages. Existing local restore evidence is bounded to one Mac, not offsite disaster recovery. Use the existing identity for updates and never replace a lost key with a newly generated identity while claiming continuity.

The host-only repair promoted generation 50 with two upcoming records after recovering generation 49; live JSON/text readback preserved the prior source-validation time. Hosted source `7eb5220e` is separate from signed native source `bc744093`. Publisher generations, application versions, catalog revisions and source-validation timestamps are distinct. A catalog build or HTTP response alone does not refresh source age. Data updates stage the complete compatible current-format closure, validate digests and use atomic activation/recovery; deployment and hosted scheduling require their own observations. A watch update needs a newly signed binary, while compatible data changes do not. Preserve the open delivery incident and check the executing version rather than inferring installation from a queue.

A local, optional `python3 -B tools/release.py publication-review REVIEW.json`
checks a non-private review declaration before release planning. It accepts only
`publisher`, `account_age_condition`, `audience_review`,
`audience_review_reference`, `store_status`, and `claimed_exemption` fields.
The publisher/account values are `adult_owner_own_account` and `confirmed`;
audience review is `pending`, `no_applicable_restriction`, or `resolved`, with a
nonempty review reference for the latter two. Store status is `not_submitted` or
`pending`, and the exemption value is `none`. Do not put personal ages or other
private facts in this file or its reference. The command checks the declaration's
shape and refuses an asserted approval or exemption; it does not authenticate a
review reference, decide eligibility, perform Store review, or establish readiness.
A signed candidate remains a candidate. Garmin's [developer agreement](https://developer.garmin.com/downloads/connect-iq/sdks/agreement.html)
requires an adult developer account for submission; its separate [review guideline §1(f)](https://developer.garmin.com/connect-iq/articles/app-review-guidelines/Overview.html)
addresses apps designed for children under 13 and qualifies its general-audience
exception when such use is known. Recheck the current terms and the truthful
facts at release review; an adult publisher or PRG installation is not an
exemption.


### Local backup observation and native forks

The opt-in local command `python3 -B -m tools.verify_signing_backup --config /absolute/path/to/private-path-config.json`
uses the existing protected path-only custody config. It checks the committed
public fingerprint and encrypted-backup digest, restores that retained encrypted
copy to a new private temporary destination, compares original/restored challenge
signatures, and removes the restored plaintext. Its JSON contains public metadata
only. Never put this command, the config, the key, the encrypted backup or the
recovery password in a Pages/data workflow. Keep the backup and its recovery
password in separate owner-only directories outside every Git checkout (files0600,
directories0700). Same-Mac recovery does not establish offsite/disaster recovery.
A dated observation supplements the immutable SDK receipt; it does not change a
receipt whose backup status was `not_supplied` or claim custody at build time.

A fork that distributes a **native watch face** must create its own application
UUID and its own external RSA4096 signing key, then bind its own public fingerprint
in its fork's release policy and native toolchain/manifest identity. Preserve that
fork identity for its updates. Do not request or copy the author's signing key,
UUID or recovery password; the official custody initializer intentionally refuses
a bound production identity and is not a fork identity generator. A personal
data-feed fork configured through `FeedBaseUrl` follows [the setup guide](AGENT_SETUP.md)
and requires no author credentials or native signing key in its data workflow.
