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

## Hosted restoration and completion

The manually deployed repair reached main as `6aa1519c3498cb4969214d81805186d74906b9a4`, retaining the reviewed author code from `7612510ab856e97f8c9f91b4ed62c53fa3230a05`. The resulting push publication fetched genuine provider data at 07:50:32 UTC and published generation 571. The first queued manual run, 49238330182, was replaced in GitHub's pending concurrency slot. A subsequent explicit manual validation completed successfully. That validation reused the fresh publication and yielded during catalog backoff with zero metadata requests. [Repair publication](https://github.com/JekaMas/SpaceFox/actions/runs/49238329928) · [Successful manual validation](https://github.com/JekaMas/SpaceFox/actions/runs/49239886409)

The ordinary external timer dispatch at 08:07 UTC completed successfully, including resumed catalog metadata work. The automatic freshness workflow also succeeded. At the final 08:14:42 UTC observation, the literal default `/watch.json` URL with the native consumer's exact `Accept: application/json` returned HTTP 200 and 2,667 bytes. Generation 571 retained publisher instance `40655f8a46c4c47ecb6f6d4a8608bde8396c6c440807e09d962b1f7fde006204`, source validation epoch 1797234632 and age 1,450 seconds. The saved 5,663-byte feed agrees with the publisher identity and selects Electron / BlackSky Gen3 6. The watch snapshot includes two future entries. The stale generation 570 baseline remains retained. [Natural dispatch](https://github.com/JekaMas/SpaceFox/actions/runs/49241090671) · [Automatic freshness](https://github.com/JekaMas/SpaceFox/actions/runs/49241097925) · [Hosted receipt](HOSTED.json) · [Exact watch response](watch-after-restore.json) · [Exact feed response](feed-after-restore.json)

An earlier natural run, 49238888885, failed in optional off-watch catalog collection after the fresh generation 571 publication. Its failed Countries offset 80 request, quota charge, staged four-page prefix, previous complete metadata and source validation were retained. The collector applied its existing 300-second backoff. Manual validation inside that interval yielded with zero requests. The 08:07 natural dispatch then retried the missing page and accepted four pages, extending the exact staged prefix from four to eight while preserving the original failure record. The hosted worker's internal failure cause remains unobserved. A separate real loopback disconnect and bare-Git reopen demonstrated refusal before +300 seconds and ordinary recovery at the backoff boundary. Successful resumption leaves completion of the full catalog traversal to its ordinary scheduled process. [Earlier failed run](https://github.com/JekaMas/SpaceFox/actions/runs/49238888885) · [Recovery disposition](HOSTED.json)

All five incident tasks are complete. The 32 author tests and four independent peer controls retain their original source scopes. Hosted recovery required no authority bootstrap, publisher reset or invented source epoch. The hosted and loopback catalog receipts remain at `/Users/jekamas/.codex/tmp/spacefox-catalog-restore-author-OQlqA4oc/hosted-resume-exact/result.json` and `/Users/jekamas/.codex/tmp/spacefox-catalog-restore-author-OQlqA4oc/loopback-recovery-future-selection/result.json`. Original natural failure logs remain at `/Users/jekamas/.codex/tmp/spacefox-restore-20261214-oh8g0kb0/natural-failed-log`.
