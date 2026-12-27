## December 26 incident

[Run 51996381154](https://github.com/JekaMas/SpaceFox/actions/runs/51996381154)
stopped with the generic projection witness CAS error. Authenticated Git
retained pending generation 816 at `cd31dc10c97835fb9bc4dca3b722b4a240572af6`
with its original 19:25:53 UTC source validation and the older witness.
[Run 51998173213](https://github.com/JekaMas/SpaceFox/actions/runs/51998173213)
recovered the pending candidate with zero provider requests, and the public
snapshot showed generation 816. The exact historical Git error is unavailable.

## Local verification

The initial local tests showed nonzero exits and lost acknowledgments being
reported as conflicts despite an unchanged or already-updated bare remote.
A real Git receiver exiting before advertisement produced the generic
repository-read message. The same receiver exiting after advertisement
produced Git's interrupted sideband and broken-pipe outcomes. The corrected
path retried once after verifying the unchanged remote and committed one
reservation.

Directed tests used real local Git for durable refs and injected the otherwise
unobservable acknowledgment or competing response. They covered exact
already-landed state, late completion and a stale lease on retry, source and
anchor change, a real hook refusal, sanitized diagnostics, retry exhaustion,
unavailable readback, and the atomic bootstrap pair. Ordinary state
reservation, scheduling witness, cloud journal arm and bootstrap each used
the common owner through their existing entry point.

Seventeen focused selectors passed across the recorded receipts. Two
intermediate runs preserved their failing receiver tests. The final tests
resolved those cases through the actual pipe/disconnect discriminator,
including Git's POSIX SIGPIPE outcome. Default Ruff reported the same
74 baseline findings and no introduced findings.

## Hosted verification

[Run 52072674470](https://github.com/JekaMas/SpaceFox/actions/runs/52072674470)
completed successfully on reviewed source `32369903`. Prepare and metadata
reported zero requests because both were within their existing cadence.
There was no pending candidate, so arm, deploy and promote were skipped.
The authenticated [state commit](https://github.com/JekaMas/SpaceFox/tree/856af3a6e2a10e9417d1f67dd987ce4e9ba4a8bb)
contains the newly adopted source revision, active generation 826 and
`pending: null`. This verifies the ordinary production authority write.

The literal public `watch.json` endpoint returned HTTP 200 and the same
3,233 bytes before and after the push. At 07:10:16 UTC, generation 826 had a
provider validation age of 3,536 seconds and two upcoming entries. The
workflow retained the existing provider epoch and generation.

The hosted log contains no push-recovery warning. The directed local Git
tests qualify uncertain outcomes and retry. The original December 26
lower-layer Git cause remains unknown. [Hosted evidence](HOSTED.json)
