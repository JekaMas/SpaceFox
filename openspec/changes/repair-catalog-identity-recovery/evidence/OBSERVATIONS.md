## Hosted incident

Of 202 Actions runs in the captured 24-hour interval, 24 publisher runs
failed with the recurring catalog duplicate error. All 101 freshness
checks succeeded, and the public schedule showed generation 848. A separate
[run 52136919517](https://github.com/JekaMas/SpaceFox/actions/runs/52136919517)
failed before Pages POST on a Git fetch deadline. The next callback passed
deployment and then encountered the recurring catalog error. That isolated
fetch failure is distinct from this change.

[First duplicate run 52129457638](https://github.com/JekaMas/SpaceFox/actions/runs/52129457638)
and [latest captured duplicate run 52247156722](https://github.com/JekaMas/SpaceFox/actions/runs/52247156722)
both stopped on the Models request at offset 400. Their durable preceding
stages had six Countries pages, eighteen Agencies pages and four Models
pages. The last captured request had no corresponding cached page. The
existing recovery removed Models and kept the prior complete catalog and
earlier tables. Subsequent runs reached the same offset again.

The exact retained Models corpus has 534 IDs. The old seam at offset 400
splits two rows named Soyuz STB. ID 72 has maiden-flight date 2012-10-12,
and ID 171 has 2011-10-21. The rejected live response is unavailable. A
controlled replay using the exact retained records reproduced an overlap
while preserving the original count. The ordered replay produced all 534
IDs and identical normalized facts for all four tables. Its five model-page
boundaries have distinct ordering tuples. One Falcon 9 pair with equal name
and maiden-flight date remains wholly within one page in the captured data.

## Author verification

An exact query test rejected the former default. In a real local-Git
continuation, an earlier Models and Sites draft restarted while the first
24 pages and last complete catalog remained exact. Three bounded invocations
made 4, 4 and 1 charged requests. The resulting candidate contained the same
captured records and retained the previous complete proof. The controlled
full traversal and the cross-page-duplicate recovery selectors also passed.

The 304 and CLI export control first reached the expected source check
refusal in the edited checkout. That original failure was retained. The
same selector passed from a clean isolated Git snapshot with identical
collector and test bytes. Nine targeted selectors passed. Ruff reported
68 existing findings before and after the batch.

## Hosted closure

[Run 52252313646](https://github.com/JekaMas/SpaceFox/actions/runs/52252313646)
accepted the first ordered Models page on reviewed source `b744ee2f`, then
yielded to the shared allowance. The 08:07 callback made no catalog requests.
[Manual run 52254569410](https://github.com/JekaMas/SpaceFox/actions/runs/52254569410)
then reached its prepare job deadline. Its 760-input materialization took
roughly 500 seconds, compared with 188 seconds for the successful push.
The logs establish the elapsed time but do not count Git blob fetches.
[The next natural run](https://github.com/JekaMas/SpaceFox/actions/runs/52255897589)
completed all five jobs, published generation 849 with four ordinary schedule
requests and accepted one more Models page.

The [metadata-only rerun](https://github.com/JekaMas/SpaceFox/actions/runs/52258185281/job/161608512828)
on attempt 2 used four charged catalog requests and reused the earlier
prepare result. It accepted offsets 200, 300, 400 and 500 with HTTP 200,
including the previous failing boundary at 08:45:00 UTC. Git retained all
six ordered Models pages with 534 distinct IDs. The first 24 Countries and
Agencies pages kept their original bytes and epochs, and the previous
complete catalog remained current. Sites is the next collection.

The literal public `watch.json` endpoint returned HTTP 200 and 3,220 bytes
at 08:48:30 UTC. It showed generation 849, Vega-C and two upcoming launches.
The source validation was 1,208 seconds old. The proof covers hosted catalog
recovery at the old boundary and public schedule availability. Physical
watch receipt remains unobserved. [Hosted evidence](HOSTED.json)
