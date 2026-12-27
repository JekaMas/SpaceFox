## Diagnosis

The failed scheduling-witness write had an undifferentiated message. The
earlier state CAS had already stored pending generation 816. The saved
witness still described generation 815. The following natural callback
reused that candidate without a provider call. The available hosted logs
cannot establish the exact lower-layer Git error.

Real local Git distinguishes an early disconnect with the generic
repository-read message from a receiver dropping an in-progress exchange.
The generic case remains unknown. A directed failure after ref advertisement
produced a broken transport pipe or the client disconnect diagnostic. A
separate directed test applied the exact commit and lost the reply.

## Decision

Send the existing leased push with Git's porcelain status format, keeping
the existing 60-second process deadline. A known hard refusal stops.
An uncertain outcome requires an authenticated read of state, anchor and
source refs. Exact target refs confirm durable completion. A different
source, anchor, or state fails closed. If the unchanged base is confirmed,
only a classified transport interruption can retry, using the same commit
and lease once. A lost first response may arrive late. A stale-lease reply
on the retry can still be reconciled if the exact original commit and
anchor/source are observed. This read proves the committed bytes, without
attributing who completed the transport.

Bootstrap remains explicit and requires two absent refs before atomic creation.
Its acknowledgment requires both refs at the exact committed object. An
incomplete pair cannot authorize a repair or another bootstrap. Reservation
IDs, content, and deployment intent come from the original commit. Ref recovery
does not allocate a new request or repeat Pages POST.

Diagnostics contain fixed classifications and bounded outcome descriptions.
Raw remote or subprocess text is excluded from production logs.
