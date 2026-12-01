# Pages GET retries and watch freshness verification

Implementation and test revision `38623852f`. Native sources and wire bytes are
unchanged. The signed 0.2.21 package remains the native release for this batch.

## Author checks

| Check | Result |
| --- | --- |
| `python3 -B -m unittest -v tests.test_pages_readback_freshness tests.test_schedule_prepost_recovery tests.test_pages_stale_prepost` | 18 passed in 2.650s. The real loopback text-sidecar adapter recovered from 503 then 502, obeyed Retry-After, and rejected wrong MIME. Mocked time and HTTP boundaries verified date hints, exact retry counts, expiry, no generic POST retry, malformed snapshots, stale HTTP 200 and recovery. The sparse workflow witness also passed. |
| Selected `test_performance021_b_peer` and `test_basic_publisher_clock` deadline, exact-byte, and HTTP admission tests | 9 passed in 60.672s. Both root reads and closure workers share the observation deadline, all HTTP children exit, and invalid or mixed content stays rejected. |
| `python3 -B -m unittest -v tests.test_autonomous_publisher_whole.AutonomousPublisherWholeTest.test_empty_pages_exact_witness_and_nonempty_uncertainty` | Passed in 169.136s. The production CLI on a sparse checkout and bare Git authority made three sidecar GETs during persistent 503 with zero POSTs. Exact attempt evidence qualified a new intent. The next attempt made exactly one POST and promotion required exact readback. |
| Recorded originating log and pre-retry compatibility | The original 503 log was replayed against the actual originals from `ed703dec8fd76b4c0df6fcaddf49f0b3b9da6bed` and the readback code from `551ff440adb5e96be013fc2eed5b509e16ddf4a7`. Both approved source families remained usable. Combining an old reader with one current readback function failed the proof. |
| Live read through the workflow entry point | `python3 -B -m tools.check_feed_freshness --site https://jekamas.github.io/SpaceFox` succeeded from an extracted `tools`-only Git tree. Generation 311 recorded source validation at 2026-12-01 09:11:49 UTC and 2940 seconds of age against a 7200-second limit. This proves a public HTTP read and the entry point, while Actions event delivery needs its own hosted observation. |
| Configuration and specification | Ruby YAML parsed the health workflow and verified the requested trigger, contents-read permission, and absence of the writer lock. `openspec validate repair-schedule-recovery --strict` and `git diff --check` passed. |

The initial focused run exposed one test fixture that omitted the MIME header
and therefore received urllib's default `text/plain`. The fixture now sends
an explicit wrong `text/html` header. The initial sparse test also used the
previous Git HEAD against a modified worktree; the committed-source rerun
passed. The focused run above includes both corrected checks.

## Independent review

Reviewed author revision `a764f65112660efb3616d2fe1d5b4cadb1dc3ff7`
against base `4eff463e2`. A fresh source timestamp previously passed with a
missing compact bridge version. `NativeTrustedStore.normalize` needs that
field before saving the snapshot. The new regression first failed with
`AssertionError: True is not false`. The monitor now checks the version and
the healthy test fixtures originate in the watch snapshot encoder.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest -v tests.test_pages_readback_freshness tests.test_schedule_prepost_recovery tests.test_pages_stale_prepost` | 19 passed in 2.760s after the review fix. |
| Exact historical evidence | Replayed the stored deploy log and recorded step timing for job `141147479092` through `_stale_prepost` with exact Git sources from `ed703dec8fd76b4c0df6fcaddf49f0b3b9da6bed`. The 503 witness passed. A changed status of 700 correctly failed. |
| Health CLI and real loopback transport | Stale HTTP 200 and a fresher malformed bridge each returned 1 and emitted an error annotation. A 503 followed by a fresh HTTP 200 returned 0. Across the three checks, the adapter issued four `GET /watch.json` requests. |
| Public source and workflow | The health entry point read generation 311, with age 3217 seconds against a 7200-second limit. YAML validation confirmed the `requested` trigger, `main` filter and contents-read permission outside the publisher lock. The guarded publisher workflow and native source had no diff. Strict OpenSpec and `git diff --check` passed. |

The monitor-only review fix has no effect on the earlier whole-publisher
qualification or on the signed IQ. The author receipts for those boundaries
remain valid. Hosted delivery of the workflow event is tracked in task 4.3.

## Hosted observation

`main` at `1e4d798881a6b747fa0d81048f9fa13182589267` requested a publisher
run. That request automatically triggered the independent [freshness workflow](https://github.com/JekaMas/SpaceFox/actions/runs/46623434090).
The `watch-feed` job ran and succeeded at 2026-12-01 10:07:46 UTC while the
[publisher run](https://github.com/JekaMas/SpaceFox/actions/runs/46623419305)
was still pending. Its live watch snapshot was generation 311, source
validation 09:11:49 UTC, with age 3,357 seconds out of 7,200 allowed.
The negative alert paths are exercised through the loopback tests above.

The publisher then completed preparation, arm, deploy and exact HTTPS
promotion. Public `watch.json`, `feed.json` and `feed.json.txt` all returned
HTTP 200 with generation 312, provider validation at 10:15:06 UTC, and the
same Kuaizhou 11 launch. The rich feed and its text sidecar matched byte for
byte. This confirms live publication after the readback retry change.
The next normal clock dispatch also triggered a successful [freshness check](https://github.com/JekaMas/SpaceFox/actions/runs/46625854415).
At 10:22:21 UTC it read generation 312, with age 435 seconds out of 7,200.
