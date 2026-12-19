## Diagnosis

Generation 660 was active with no pending snapshot. Its 168 files totalled
601,600 bytes, including 28 text sidecars. Running the normal text derivation
produced the same file set and size. Excluding the three mutable roots left
165 protected immutable files totalling 586,859 bytes.

A reconstruction at the time of the failed run, using the exact accepted
schedule and current producer, produced a 655,880-byte snapshot. Sharing
identical paths between generations yielded a 1,064,158-byte, 277-file
delivery. The attempt's candidate had been refused before persistence, so
the reconstruction used the saved schedule and its original validation time.
Both former budget gates refused this exact input.

## Decision

Derive the full-delivery ceiling from two individually validated snapshots.
Each snapshot, including canonical text transport and the watch projection,
remains limited to 1 MiB and 256 files. The retained generation loses its
mutable roots, and the current snapshot supplies every overlapping path.
Therefore 2 MiB and 512 files bound the exact union. A larger manifest fails
before reconstruction. Each reconstructed file must still match its exact
size, hash and durable origin. The no-work probe applies the same manifest
bounds without admitting content or granting write permission.

A journal can name only the current snapshot and its immediate predecessor
at the candidate's source checkpoint. No earlier delivered union becomes the
new predecessor. The public feed and watch readers, source epochs, request
reservation and deployment finality retain their existing contracts.
