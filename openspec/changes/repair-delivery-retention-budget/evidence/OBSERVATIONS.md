## December 19 outage

[Run 50447016230](https://github.com/JekaMas/SpaceFox/actions/runs/50447016230)
failed in prepare with the delivery size error. Generation 660 remained active,
with no pending generation and selection validation at 2026-12-18 16:09:49 UTC.
The last successful journal was 169 files and 606,942 bytes.

[Git state 40620d53](https://github.com/JekaMas/SpaceFox/tree/40620d5339c4be84918ced167201bf55fc264625)
retained a 601,600-byte active snapshot with 168 names and 93,285 bytes in 28
text sidecars. The normal text derivation returned the same files and bytes.
Excluding the old mutable roots left 586,859 bytes. A fresh projection of the
exact retained schedule at 05:09:44 UTC used the original source validation time.
The result contained 116 files and 655,880 bytes. This replay used neither a live
provider request nor a write to the remote authority.

The replay combined the current artifact with 161 exclusive protected paths
totalling 408,278 bytes. The exact result was 277 files and 1,064,158 bytes,
15,582 bytes above the former ceiling. There were no overlapping paths with
different bytes. Both preflight and reconstruction rejected it on the baseline.

## Verification

The repaired reader exported the exact 277-file union and verified it over
loopback with 278 GETs, including the ending root check. The proof used the
same 1,064,158 bytes as the baseline refusal. It also rejected a manifest
missing an earlier immutable file. Seven affected host selectors passed.

The three-promotion selector initially failed after three successful
promotions. Its old oracle treated `watch.json` as a predecessor dependency.
Each watch root contains its generation. The observed delivery must contain
the newest root. The old oracle was corrected to compare the exact current
closure and the exclusive predecessor immutable files, with distinct
assertions for the newest watch root and first-generation retirement. The
initial failure was retained. The provisional unpushed commit's reported
pass for this selector is superseded. The corrected selector passed through
three promotions, complete exact reconstruction, and source adoption. The
historical intermediate failure and the final result remain distinct receipts.

Strict OpenSpec validation passed. Ruff reported the same 345 findings on
the affected pristine and repaired files, with zero introduced findings.

## Hosted budget and cadence follow-up

[Push run 50449496341](https://github.com/JekaMas/SpaceFox/actions/runs/50449496341)
published the existing accepted data as generation 661. Its successful journal
contained exactly 277 files and 1,064,158 bytes across generations 660 and 661,
matching the reconstructed delivery. Publication preserved the prior
provider-validation epoch. The succeeding
[natural callback](https://github.com/JekaMas/SpaceFox/actions/runs/50449803036)
reported no schedule work before the hourly boundary and made four metadata
requests.

[Git state 373b08b7](https://github.com/JekaMas/SpaceFox/tree/373b08b794a25d947304cc9c32288ab2721737eb)
retained a primary result with `outcome: success` and `accepted_source: false`,
with the rest of the batch reporting success. Its completed response at
04:57:06 UTC predated failed delivery preflight. The primary's true flag and
new source epoch are written only in the same CAS that admits the complete
candidate. The earlier cadence decision saw success and waited until 05:56:52
UTC, despite that incomplete admission.

The focused local Git test reproduced the early no-work decision on the
baseline. The corrected cadence selected immediate connected retry when
evaluated with the exact incident ledger and packed schedule bytes. Accepted
future data and an ordinary loopback HTTP 304 kept hourly cadence. Four
focused selectors and an independent seven-event lifecycle trace passed with
their existing source and quota fences.

## Hosted closure

[Cadence deployment 50451337515](https://github.com/JekaMas/SpaceFox/actions/runs/50451337515)
completed all five jobs on source `1f3b5ef8`. Its schedule poll began at
05:56:34 UTC, 18 seconds before the old hourly threshold. It issued four
provider GETs with zero detail failures. The candidate used genuine provider
validation at 05:56:39 UTC, and Pages promoted generation 662. Metadata used
one additional GET and yielded when it reached the shared allowance. The
superseded [05:52 run](https://github.com/JekaMas/SpaceFox/actions/runs/50451135753)
was cancelled in materialization before the arm or Pages POST steps.

The [manual run](https://github.com/JekaMas/SpaceFox/actions/runs/50451807685)
used the default dispatch inputs. The [natural callback](https://github.com/JekaMas/SpaceFox/actions/runs/50452483591)
arrived at 06:07:02 UTC. Both completed their required jobs. Both were within
the hourly refresh interval and issued zero schedule GETs. The separate
[manual freshness check](https://github.com/JekaMas/SpaceFox/actions/runs/50451812111)
and [natural freshness check](https://github.com/JekaMas/SpaceFox/actions/runs/50452486946)
passed.

The literal public `watch.json` endpoint returned HTTP 200 and the same
2,685-byte generation 662 document after deployment and after the natural
callback. At 06:10:55 UTC its provider validation was 856 seconds old. It
showed a Falcon 9 Block 5 and two upcoming launches. The provider traversal
reported 475 launches and returned 20 upcoming records under the existing
request bounds. This receipt qualifies hosted delivery and the public endpoint.
Physical watch delivery remains unobserved. [Verified run and byte evidence](HOSTED.json)
