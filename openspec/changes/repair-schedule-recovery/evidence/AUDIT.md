# Schedule recovery audit

## Production incident

Public `feed.json` and `watch.json` served generation 308. Its publisher last
validated the selection on 2026-11-28 at 21:39:14 UTC. The HTTP Last-Modified
header was 21:41:55 UTC. Git retained the armed intent for generation 309.
The [first failed deploy](https://github.com/JekaMas/SpaceFox/actions/runs/46198774409/job/141147479092)
received HTTP 503 for `feed.json.txt` at 22:58:34 UTC and ended with code 2
before its Pages POST.
The diagnostic's kind was `mutable-root`. The old proof recognized only an
`immutable-file` 503. The exact build status was empty and its uploaded artifact
expired. Later dispatches reached the workflow, which preserved the same armed
intent on every attempt. [Origin witness replay](hosted-origin-witness.log)
uses the captured job and log and the actual Git origin source. Observed
live restoration and Garmin publication are separate tasks.

## Source-to-watch audit

| Stage | Owner | Failure, recovery and local evidence |
|---|---|---|
| Clock and serialization | `update-feed.yml`, external dispatch | Actions dispatch was observed throughout the freeze. The shared concurrency group preserves the in-flight job and may replace queued runs. A later permitted dispatch resumes from the Git journal. Trigger revocation or a lasting GitHub outage requires service availability to return. |
| Due gate and provider requests | `cloud_feed.py`, `update_feed.py`, `provider.py`, `publisher.py` | Read-only probe admits a no-work skip only with source and live identity. Requests require a durable reservation. The provider has bounded transport, traversal, status, response and source-age checks. A timeout, refused page, 429 or interrupted traversal preserves accepted facts and provider cadence or backoff controls the next reservation. Existing loopback 304/429, whole producer and host owner PBT exercise these boundaries. |
| Projection and artifact | `native_motion.py`, `watch_snapshot.py`, `publisher.py` | Candidate publication preserves selection epoch, launch identity and point data across stale, omitted, rescheduled and partial responses. The complete candidate and retained files are stored in Git before delivery. A failed artifact upload occurs before arm and the next prepare reuses the saved candidate. Projection and readback use captured source records. |
| Arm and origin | `publisher.py`, `cloud.py`, `cloud_feed.py` | Authority binds source, candidate, generation, run, attempt and artifact. The current CLI marks caught setup/preflight failures before the Pages request and preserves the safe cause. Historical recovery checks the exact original unmarked functions and typed readback. A verified skipped step or proved pre-POST failure permits a new build version of the same candidate. Exact witness negatives include missing, duplicate, foreign, changed-source and post-request outcomes. |
| POST and promotion | `cloud.py` | A request crossing the POST boundary stays fenced until Pages finality. Recovery requires exact HTTPS closure and root reread after finality, including the native JSON and text sidecars. Mixed CDN bytes, missing files, bad MIME, deadlines and uncertain cancellation cannot move the durable active pointer. Failed terminal intent keeps prior active data and allows a later fresh attempt. |
| Native transport and cadence | `FeedService.mc`, `NativeTransfer.mc` | One source-scoped request owner consumes only current callbacks. Schedule transfer is hourly while healthy with future data. Failed or empty schedule becomes eligible at the next connected event, with a five-minute disconnected interval and Garmin's temporal floor. Request errors, expiry, failed storage checkpoint and late replies preserve both retry eligibility and previous facts. SDK tests use fake clock, network, OS and storage ports. |
| Native storage and foreground | `NativeTrustedSnapshot.mc`, `NativeForegroundApp.mc`, `SpaceFoxApp.mc` | The slot is written before the pointer. Changed or lower revisions cannot replace approved facts. Transient same-pointer reads now retry when five minutes elapse and eligible foreground work resumes. Duplicate delivery during the interval does not redraw. Storage loss with an intact stamp recovers from a strictly newer revision. A permanent missing slot cannot prove bytes for a tied response, so the watch waits for a new revision. |
| Selection, time and map | `SpaceFoxView.mc`, `SceneContext.mc`, `NativeUpcomingCache.mc` | Render consumes committed/volatile scene facts from the same source. The local UTC countdown remains independent of transport. Freshness propagates during allowed frames and expired selections advance through the bound queue. The LOW point persists through admission retry. Real-device LCD power and phone handoff are separate from compiled simulator properties. |
| Optional artwork | `NativeImmutable.mc`, `NativeSfr.mc`, `FeedService.mc` | Optional asset requests use scoped leases after an accepted schedule and remain bounded by the request lifecycle. Asset failure can leave bundled art in use while the accepted launch, point and countdown remain available. No change to public visual assets or transport keys. |

## Boundaries still requiring external evidence

Pages can accept a POST and temporarily lose status. Until the same deployment
is authoritatively terminal, a retry would risk a competing publication. A killed
runner with no pre-POST witness, an unavailable GitHub API or an indefinitely
unavailable provider can postpone recovery. Recovery is qualified once the
affected dependency returns and the real preconditions can be read. Physical
delivery of 0.2.21 requires the paired phone and watch.
