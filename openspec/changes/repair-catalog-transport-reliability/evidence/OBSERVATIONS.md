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

## Published-source verification

Merged source `932bb53f973404bf1d54be6be5db97c3745c733e` completed four whole workflows successfully. The push and first natural callback yielded zero catalog calls under the existing source-first and quota gates. The later explicit manual run performed live catalog collection, and the 10:07 natural callback also completed successfully. [Push run](https://github.com/JekaMas/SpaceFox/actions/runs/49258722954) · [First natural run](https://github.com/JekaMas/SpaceFox/actions/runs/49258749033) · [Manual run](https://github.com/JekaMas/SpaceFox/actions/runs/49260970792) · [10:07 natural run](https://github.com/JekaMas/SpaceFox/actions/runs/49261457916)

The manual run received HTTP 200 for Agencies offsets 200 and 220, with a separate durable reservation for each GET. Exact Git comparison confirms that the staged prefix grew from 16 to 18 pages, preserving all 16 earlier page records and the prior complete candidate `624884aa5b5a476cd1ebe5998490a0f522605912de03e6273ecb1f826ae60bf7`. Collection yielded at the shared source-first quota boundary after those two fetches. The exact append receipt is retained at `/Users/jekamas/.codex/tmp/spacefox-catalog-live-gate-DC6AV0rn/manual-exact-catalog-append/result.json`. [Hosted evidence](HOSTED.json)

At 10:22:07 UTC, the literal default `/watch.json` GET with `Accept: application/json` returned HTTP 200 and 2,667 bytes. It contained generation 574, source validation epoch 1797242982 (10:09:42 UTC), age 745 seconds and two future entries. The existing publisher instance was retained. [Hosted request observation](HOSTED.json) · [Exact watch response](watch-after-catalog-repair.json)

All four catalog reliability tasks are complete. Existing local transport, timeout, TLS EOF, quota and deferral controls retain their original input scopes. The successful hosted runs establish actual GET, reservation and workflow behavior. They contain no observed live transient retry. The historical failed worker's OS subtype remains unknown. Prior failures, hard-error visibility and baseline findings remain retained. The public HTTP observation has its recorded request scope, with physical-watch execution unobserved.
