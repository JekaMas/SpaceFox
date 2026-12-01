# SpaceFox 0.2.21 delivery

## Source and signed package

- The repair merged into `main` at `551ff440adb5e96be013fc2eed5b509e16ddf4a7`.
  The public tag `v0.2.21` points to that source revision.
- The [GitHub release](https://github.com/JekaMas/SpaceFox/releases/tag/v0.2.21)
  contains 53 uploaded assets. All 52 `SHA256SUMS.txt` entries matched GitHub
  release metadata. The signed IQ contains 42 supported device targets, uses
  native build ID `9e7ca911`, and is 49,639,637 bytes.
- Signed IQ SHA-256
  `ac0b1d7f1037be27c0a74eb27c203562ab3c492447c866d678d916b89356a7ef`.

## Hosted schedule

The [push workflow](https://github.com/JekaMas/SpaceFox/actions/runs/46600302235)
recovered the armed generation 309 from the durable journal. Public
[watch.json](https://jekamas.github.io/SpaceFox/watch.json) and
[feed.json](https://jekamas.github.io/SpaceFox/feed.json) returned HTTP 200
with generation 309 and source validation at 2026-11-28 22:55:42 UTC. Its
HTTP Last-Modified header was 2026-12-01 07:48:40 UTC. This was the retained
candidate from before the freeze.

The next [scheduled dispatch](https://github.com/JekaMas/SpaceFox/actions/runs/46601907475)
obtained new provider data, validated the selection at 2026-12-01 07:56:25
UTC and published generation 310. All three public files returned HTTP 200
with Last-Modified at 07:59:52 UTC. `feed.json` and `feed.json.txt` matched
byte for byte. The compact and rich feeds agreed on the selected launch,
Kuaizhou 11 from Jiuquan with a nominal time of 2026-12-02 11:55 UTC.
The compact record contained the coordinates 40.969117 N, 100.343333 E.

## Garmin

On 2026-12-01 at 09:54 UTC, the existing SpaceFox developer update form
reported `Status: Verified`, `Signature: Verified`, and `Version: 0.2.21`
for the signed package above. Submit returned to the owner listing, where
Garmin reported `Version update pending`. The public [Connect IQ listing](https://apps.garmin.com/apps/7ef095e4-72fe-44cd-bc39-8987b6ab49e3)
returned HTTP 200 and reported version 0.2.20 immediately after submission.
An unauthenticated read on 2026-12-01 at 10:17 UTC returned HTTP 200 and
reported 0.2.21 as the current public version.
Physical delivery to a paired phone and watch remains unverified.
