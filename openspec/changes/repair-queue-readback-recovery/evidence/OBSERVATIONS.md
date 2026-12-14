## December 14 incident

The first failing natural publisher dispatch was [49182842306](https://github.com/JekaMas/SpaceFox/actions/runs/49182842306).
Its prepare step stopped at the initial exact-root comparison. Another run,
[49228428002](https://github.com/JekaMas/SpaceFox/actions/runs/49228428002),
matched the root and received 0 bytes for a descriptor with 1,135 durable bytes.
Later dispatches continued failing before provider refresh. Public source
validation stayed at 2026-12-13 23:39:47 UTC.

A read-only Git reopen established active generation 570, no pending candidate,
and terminal-success Pages build `b98f3ef5728ed9cf219aef0dd17d03f0159f8b4f`
at Git state `70f70ecb20c98bce3e1f7695c55495ed2845c457`. The readable root
was exactly 5,820 bytes and matched the same generation. The durable
`watch.json` is 2,510 bytes. [The original deployment run](https://github.com/JekaMas/SpaceFox/actions/runs/49179796923)
and [the exact Git state](https://github.com/JekaMas/SpaceFox/tree/70f70ecb20c98bce3e1f7695c55495ed2845c457)
bind those observations.

An independent [read-only Ubuntu run](https://github.com/JekaMas/SpaceFox/actions/runs/49233641200)
observed both exact and zero-length HTTP 200 entities across Chicago and Dallas,
including cache misses and the same Pages deployment marker. A Range request
against an empty entity returned 416. The Ubuntu source reopen later stopped
because its diagnostic checkout had no renderer. The HTTP samples were already
recorded independently. The Mac reopened the same durable state through the
production Git and snapshot validator, then reproduced a failed complete readback when Pages returned an empty body for
an immutable 402-byte descriptor.

Changing Accept, adding a query or choosing one fixed encoded spelling did not
reliably repair all files. A Mac probe compared every one of the 116 journal
entries to its saved length and SHA256. It retrieved 86 on the first literal
request, 5 on a repeat, 24 via one of the first three encoded filename letters,
and 1 after a further request with another Accept value. This isolated the
problem to the served representations. The checked-in implementation uses the
literal URL first and may try additional equivalent filename spellings, always
under the normal deadline and validating against Git.

The repaired production adapter then read all 116 exact files and checked both
root reads against generation 570. The artifact revision was
`f91a53de18afa721f82cfd09fecb484688e8b1b44e427bcbb72f60889db761ba`.
This was a read-only observation before publication.

## Author verification

All 32 selected host cases passed on the repaired sources. The batches covered
the shared HTTP transport, exact closure, deployment ordering, and ordinary
prepare under source-cadence and quota constraints. Ruff reported the same 39
findings on the baseline and repaired files. It reported no introduced findings.

The deterministic loopback reproduction failed before the repair for the initial
root, an empty-then-corrupt immutable file, bootstrap absence inference and the
shared deadline. The verification graph records the same exact test identities
and the existing lifecycle controls selected for the repaired source. The
historical source control accepted the current source and each complete
recognized earlier reader group. It rejected a group with one function replaced
by its counterpart from a different revision. Separate hosted receipts are
required for the manual and natural updates.
