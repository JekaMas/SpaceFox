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

## Limits

When Pages may have accepted POST and provides no trusted final outcome, the
serialized writer must preserve its intent until finality can be established.
There is no safe inference from HTTP status absence, artifact expiry or visible
older files. No device or phone behavior is inferred from simulated execution.
