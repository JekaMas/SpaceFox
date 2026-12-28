## ADDED Requirements

### Requirement: Recover catalog collection from a tied model page boundary

New launcher configuration requests SHALL use the documented name and
maiden-flight ordering. The collector SHALL enforce exact query links,
unique IDs and declared pagination completeness before accepting a catalog.

#### Scenario: A staged Models prefix uses the prior ordering

- **WHEN** the verified staging checkpoint contains Models pages using the prior query
- **THEN** the collector SHALL restart Models and later staged tables and preserve earlier pages, their epochs and the last complete catalog
- **AND** subsequent requests SHALL use the ordered query within existing request and memory bounds

#### Scenario: The last accepted catalog predates ordered collection

- **WHEN** a stored complete catalog has raw proofs for the exact earlier query
- **THEN** the collector SHALL validate those immutable proofs using their recorded query while using the current query for new requests

#### Scenario: The provider returns a duplicate or changed pagination link

- **WHEN** a response contains repeated IDs, overlaps an earlier page, changes the count or links to a different query
- **THEN** the collector SHALL refuse that data, charge the request and preserve the complete accepted catalog
- **AND** an otherwise valid cross-page overlap SHALL restart its affected table while a within-page duplicate SHALL retain the already valid prefix
