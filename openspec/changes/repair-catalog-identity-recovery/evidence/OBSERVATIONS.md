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
