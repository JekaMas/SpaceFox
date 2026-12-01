## Context

The public schedule was at generation 308 while Git retained armed generation
309. The completed 28 November workflow's deploy step exited before its Pages
POST after a 503 from `feed.json.txt`. The API returned an empty deployment
status and the saved artifact had expired. The existing pre-POST proof admitted
only an immutable-file 503, but this actual sidecar was labelled `mutable-root`.

## Decisions

1. Reuse the originating run, attempt, step, exit code and source equivalence
   gate. For the unmarked original CLI/deploy pair, qualify its exact source
   spans and Site's typed readback. Current deploys mark any caught setup or
   preflight failure before invoking the Pages POST. The paired detail line
   preserves the cause. A generic deadline shared with Pages POST, unexpected
   run or uncertain POST outcome remains insufficient.
2. Keep the existing publisher ordering, source quota, durable CAS and exact
   HTTPS readback. A proven old pre-POST failure authorizes a fresh attempt of
   the retained candidate. It never authorizes two POSTs for the old intent.
3. Keep a foreground failure deadline tied to the source and pointer sequence.
   A wake or background notification after five minutes may retry the same
   pointer. A new pointer may be admitted immediately. Duplicate notifications
   within the interval remain idempotent and no periodic foreground timer is
   added.
4. An interrupted or missing selected slot can be restored by a newer
   publisher revision through the existing inactive-slot and pointer commit.
   The surviving stamp preserves ordering. An equal revision requires a
   readable slot because the stamp alone cannot prove content equality.
5. Public Pages GETs can try three times in total. Only temporary response
   statuses 429, 502, 503, 504 and typed timeout or connection failures are
   eligible. Retry-After takes precedence over the one- and two-second defaults
   when it fits the existing shared deadline. The final status still reaches
   the verification caller, which requires exact bytes. The Pages API POST
   remains a single attempt. The pre-POST proof binds either the complete
   current readback function group or the exact previously deployed group.
6. A separate read-only Actions workflow reacts when the ordinary publisher
   workflow is requested and can also be started manually. It reads only the
   compact `watch.json` using the same bounded Pages GET path. Age is derived
   from `selectionValidatedUtc` and the normal source request cadence. An
   unavailable or malformed snapshot, missing validation or age of two normal
   intervals produces a failed job with an actionable annotation. Healthy
   results clear on the next observation. This check is outside the writer
   lock and consumes no provider budget.

## Limits

When Pages may have accepted POST and provides no trusted final outcome, the
serialized writer must preserve its intent until finality can be established.
There is no safe inference from HTTP status absence, artifact expiry or visible
older files. No device or phone behavior is inferred from simulated execution.
The monitor needs a GitHub Actions runner and a publisher request or manual
workflow dispatch. GitHub notifications follow the triggering actor's account
settings.
