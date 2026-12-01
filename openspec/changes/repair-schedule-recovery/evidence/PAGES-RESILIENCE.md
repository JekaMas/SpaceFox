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
