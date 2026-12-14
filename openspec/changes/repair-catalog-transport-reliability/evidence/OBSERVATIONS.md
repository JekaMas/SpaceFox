## Hosted incident boundaries

The [07:52 run](https://github.com/JekaMas/SpaceFox/actions/runs/49238888885)
failed on Countries offset 80. Durable Git recorded the failed request from
08:00:28 to 08:00:44 UTC, preserving the earlier four pages. The
[08:07 run](https://github.com/JekaMas/SpaceFox/actions/runs/49241090671)
accepted that URL and extended the traversal to eight staged pages.

The [08:52 run](https://github.com/JekaMas/SpaceFox/actions/runs/49248263812)
published generation 572 successfully, then failed its separate catalog step on
Agencies offset 40. Git recorded the request from 09:01:14 to 09:01:28 UTC and
retained eight staged pages with backoff to 09:06:28. The next natural callback
accepted the same page at 09:12:26 UTC. The public source validation remained
08:56:11 UTC. [Git failure checkpoint](https://github.com/JekaMas/SpaceFox/tree/f463dd75077c614ad716cb928a2ccbd3c5989ad2)

These observations establish recurring, recoverable metadata failures.
The generic hosted message cannot establish which historical child exception
occurred. The real loopback control reproduces the message with a connection
closed before response and shows that the prior collector stops before a healthy
reply. The repaired collector charges the two GETs independently and keeps
malformed data, worker failures, throttling and repeated interruptions visible.

## Local verification

Six focused cases passed with a real loopback HTTP server, bounded child
process and bare-Git authority. They covered distinct reservations across a
successful retry, both request limits, persistent failure and restart,
malformed/MIME/framing refusal, throttling and sanitized worker diagnostics.
The existing ordinary metadata CLI policy, CAS and failure-preservation case
also passed. A separate actual worker control preserved the conditional header,
304 status and empty body. Initial unpatched failures and raw command receipts
are retained. Ruff reported the same 87 baseline findings and no introduced
findings.
