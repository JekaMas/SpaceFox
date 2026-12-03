# Host and test coverage gaps

The reconciled peer shards retain 2,195 source-like baseline paths, including 50 HTML/CSS/Swift additions to the initial 2,145. The host shard contains 1,695 files and the test shard 500. Ownership of 1,438 archive/captured paths was handed to the archive auditor. Their rows stay preserved here until root reconciles that separate receipt. The remaining live peer denominator is 757. Production `watchface/source/` remains root-owned. Shard rows record actual reading. PENDING and PARTIAL remain open. No full coverage claim is made.

## N01 — Production graphics, subscriptions and app wiring absent from generated view traces

`watchface/stm-property-tests/GeneratedOwners.mc:330-349` defines `PbtView`. It replaces `onLayout`, `drawScene`, `drawPendingLow`, `applyPixelRest`, `prepareOptionalAod`, `refreshFitnessWork` and `readFitnessSnapshot`. Consequently generated view/timer traces can pass while production SceneRenderer construction, locale/font/bitmap acquisition, LOW renderer release, four-field provider subscription, provider reads or cross-owner callbacks fail. `watchface/stm-property-tests/PbtApp.mc:5-10` separately bypasses SpaceFoxApp construction and normal startup. Existing timer state checks remain meaningful within these seams, while full application/resource ownership requires additional real-entry-point integration and fault-controlled resource ports.

Required uncovered classes in these generated traces include real HIGH→LOW→OFF resource acquisition/release, cold LOW bitmap/font allocation failure, onLayout versus pending admission, provider notification during real read/registration/teardown, selected field menu return, app stop/background/settings wiring, and cleanup errors in the actual graphics/subscription owners. A discriminating test replaces only the external SDK resource/provider ports, constructs the real SpaceFoxView and drives normal draw/show/hide/settings/OS callbacks. Inject each failure before and after ownership transfer, assert held references and provider/timer effects after every event and at final stop. Directed real-resource SDK scenarios must separately measure actual API allocation and release behavior.

`PbtForegroundApp` at GeneratedOwners.mc427-440 does enter the real app and foreground admission paths with a fake view and overridden arm/reminder/settings/time ports. This is retained state-wiring evidence and does not qualify the bypassed resource ports.

## N02 — Long campaign omits the new lifecycle-effect generator

`watchface/stm-property-tests/CampaignPilot.mc:11-26` dispatches fifteen owners. `generatedLifecycleEffects` and the new reentrant acquisition/timer failure witnesses are not dispatched. `tools/run_native_stm_campaign.py:NAMES` covers the same fifteen owners. Longer execution of these owners therefore cannot expand the new acquisition/callback/cleanup fault vocabulary. Existing short effect tests remain retained bounded observations. Required closure needs effect-owner dispatch or equivalent measured campaign coverage with nonzero applied/rejected fault dispositions and independent ownership assertions.

## H01 — Host properties substitute Git transport and product/render admission

`tests/host_stm_support.py:MemoryGit` implements Git commands in dictionaries and `ProductAdmission.validate` replaces native artifact validation with a current feed envelope and captured-art equality. `tools/run_host_stm_pbt.py:execute` runs these ports. This is valid for Publisher/GitState caller state logic. Process timeouts, truncated Git output, real object-size/stream handling, Git repository cleanup, renderer/decoder process errors and real output-memory peaks require separate checks through those actual owners. Input/decoder fuzzing is not supplied by event deletion shrinking.

## H02 — Native campaign validates emitted counters, not a complete owner transition contract

`tools/run_native_stm_campaign.py:coverage_counts` accepts any nonempty dictionary of positive numeric counters. The final gate does not enumerate required per-owner event/error/ownership dispositions. Individual generated models assert their locally declared counters, which protects those finite contracts. Completion of the newly requested full transition/error matrix requires reconciling those declared counters with all reachable production states and fault classes. An owner that omits an entire event class can currently still satisfy the campaign gate. Add a negative control that removes an actually required event/error class from a harness and require qualification to fail.

## N03 — Lifecycle effect generator permits zero effective timer-delivery coverage

`watchface/stm-property-tests/ReentrantEffects.mc:87-105` chooses delivery events but executes them only when `deliveries.size()>0`. The generator has no required per-seed disposition counts, no expected timer-acquisition count and no positive assertion that an eligible queue event installs a delivery. Its after-event invariant checks visible/foreground permission only. Its final stale-delivery loop is empty when no timer was ever created. A regression that makes `queueResumeAfterFrame` silently return therefore need not fail `generatedLifecycleEffects` itself. The directed tests can still detect their narrower scheduling cases, but they do not supply the missing generated event-disposition contract.

Discriminator proposal is a test-only view whose queue method silently returns. Require the generator/oracle to reject zero acquired/current/consumed/canceled deliveries. Add an independently updated expected timer state and mandatory `applied`/`observed_no_mutation` counts per trace, including start/stop failure, repeating-image timer and post-cancel successor events. This is a harness defect against PLAN.md steps6/8 and acceptance requiring nonzero real event coverage.

## N04 — Decoder lease and pending-batch generation bypass their production boundary

`GeneratedOwners.mc:745-760` replaces NativeSfrBuild initialization, step, disposal, heap observation and `sfrReadReserve`, while ArtTrace drives `sfrStep` directly. Its successful fake build even has a null result. This proves selected lease/generation routing, while root/role-descriptor reads, wire hash/JSON continuation, shard offsets, bitmap/scanline allocation, real reserve calculation, renderer handover and each intermediate exception remain separate obligations. Required falsification should corrupt/truncate every descriptor/shard boundary, force null/throw/partial store results at every read, deny allocation at each retained-buffer phase and verify facts/clock survive with all old resources released.

`GeneratedOwners.mc:824` toggles `sf.batch.pending` by directly editing the fake storage dictionary. SourceTrace at718-719 calls SceneLifecycle request/begin/complete directly. Those are injected-state/pure-owner checks. They do not prove that the normal batch or view entry points can reach and clean the modeled state. Retain their finite scope and bind causal batch/request/delivery events through the production creator before claiming the complete transition matrix.

## H03 — Malformed optional detail JSON can escape the best-effort failure boundary

`tools/spacefox/provider.py:83-95` converts Unicode/Recursion/JSONDecodeError into ProviderError but leaves a plain ValueError from Python integer-digit conversion unwrapped. `tools/update_feed.py:130` parses optional detail bytes and the local best-effort handler at141 catches ProviderError or AllowanceUnavailable only. Thus an otherwise byte-bounded detail JSON containing an integer above Python's configured digit limit can escape to the outer handler171-174 and discard the complete valid primary update. The original primary facts stay durable, but a successful new primary acquisition is lost instead of being accepted with an optional detail failure as this function's contract states.

Proposed bounded discriminator uses a valid primary response followed by optional detail bytes `{"n":` plus `sys.get_int_max_str_digits()+1` ASCII digits plus `}` on interpreters with an enabled limit. Assert detail failure is reported, source acceptance/candidate commit succeeds once, and all reservations finish with their correct outcomes. The JSON boundary should normalize every rejected numeric representation consistently, including large integer digits, exponent overflow, duplicate/nonfinite keys and malformed UTF8. This finding is source-derived and awaits the discriminator before a confirmed repair claim.

## N05 — Live diagnostic runners retain test drivers for removed production APIs

`tests/native-runtime/CurrentJobs.mc` and its 36 exact copies define synchronous adapters over `NativeRestoreJob`, `NativeIncoming`, `NativePreparedBridgeFeed` and `NativeFeedPromotion`. Current production `watchface/source` contains no definition of those names. `tools/native_other_batch.py:110-111` and `tools/native_probe_metrics_runtime.py:53-54` actively include the canonical driver for source using TestNative/nativeTestRestoreApp. Their maintained-current compilation path consequently reaches missing production types. `watchface/current-recovery-tests/RecoveryTests.mc:19` reads removed `animationRunning`, and `watchface/current-fields-tests/FieldsTests.mc:119,127` call removed `stopAnimation`.

The strict current runtime build at `tools/build_watchface.py:249-251` excludes these suites, so prior current-runtime GREEN remains its exact observed boundary. Captured historic evidence and source copies must remain preserved. A bounded compile-only case using the current live runner and one advertised TestNative selector discriminates the stale live route. Migrate maintained current runners/tests to the production trusted-snapshot path, or explicitly retire an unsupported live entrypoint while retaining its historical evidence and references. No SDK attempt has been made during this audit.

## H04 — Current feed validator leaks AttributeError for malformed identity types

`tools/spacefox/wire.py:197` invokes split on each non-null launch identity without first asserting a string. The terminal identity branch at238 does the same. A malformed integer identity therefore escapes as AttributeError. `_product_files` in publisher.py196 and the updater CLI error boundary do not normalize that exception. A valid captured frozen-current feed passed validation, while changing only `launch.launch_id` to integer7 produced `'int' object has no attribute 'split'`. This was a bounded 2,446-byte pure-Python input discriminator, with no external effect.

Required correction is a consistent validated identity parser or an equivalent explicit type/shape rejection at every current identity input. Required properties cover null where allowed, integer/bool/list/object/string-with-wrong-components, wrong kind, duplicate identities and terminal/upcoming variants, while preserving admitted launch facts and publisher ownership after refusal. The observation is retained privately at `/Users/jekamas/.codex/tmp/spacefox-store31-peer-boundary-discriminators.json`.

### H03 observed boundary discriminator

The same private observation records a 4,307-byte JSON object whose integer has 4,301 digits. Python3.14.7 emitted plain ValueError from bounded_json, with `is_ProviderError=false`. This confirms the parser exception-type escape. The complete-primary-plus-optional-detail consequence still needs the proposed integration witness.


## N06 — Generated menu labels exceed observed applied transitions

`watchface/activity-menu-tests/MenuTests.mc:55` increments `cov[e]` for the chosen label even for no-op event1 and state-inapplicable sfrStep12. Counters are pooled across eight seeds before the final assertion at78. The generator provides finite real transitions and assertions, while a positive chosen-label count does not establish per-state applied or explicitly rejected transition coverage. Required closure binds each event to an observed applied, rejected or inert disposition with independently expected state and mandatory coverage for each required state/error class. An intentionally disabled effect must cause its required applied disposition to disappear and fail qualification.

## N07 — Maintained default clock tests count hidden lifecycle callbacks as reads

`watchface/tests/NativeClockTests.mc` clockExactPositive expects three clock reads and offlineWakePositive expects four. Both construct a hidden SpaceFoxView, invoke hidden sleep/wake callbacks and make two snapshots. Current NativeDisplayLifecycle rejects hidden lifecycle observations before effects, and the two snapshots are the only reached fake UTC ports. This source-derived stale read-count assertion conflicts with current inert-hidden lifecycle behavior. `tools/build_watchface.py:249-251` and the default run_native_tests route retain this clock suite. A bounded two-selector execution should discriminate actual count2, then assert semantic UTC/snapshot properties and hidden inertness explicitly.

## N08 — Selection-age test retains superseded traversal ordering

`tests/test_wire_selection_age.py:24-29` expects both null selection epoch and a selected-source-minus-one epoch to fail with the removed error message. Current wire requires a non-null traversal epoch but deliberately permits an individual selected record to be newer than the oldest validated page. Its upcoming-record branch preserves that same minimum traversal epoch. Split the stale oracle into null rejection with the current message and positive mixed-age admission, retaining equal/later and empty selection controls. This is source-derived and awaits the focused host test witness.


## H05 — Nested source point mutates accepted immutable schedule state

`tools/spacefox/schedule.py:233-253` validates but retains the caller's mutable `site_position` dictionary. `LaunchRecord.content` returns this same dictionary at326-328, despite promising that its result cannot mutate the record. A bounded normal-entry discriminator created latitude1/longitude2, accepted it in ScheduleState, then assigned latitude999 through `record.content()['site_position']`. The accepted record became invalid and its content revision changed without a merge or validation. The original constructor input changed as well. Existing immutable-state controls test only frozen top-level attributes. Defensively copy/freeze the point at acceptance, serialize an independent plain dictionary, and require caller-input plus content-output mutation attempts to leave the accepted state and revision unchanged.

## H06 — Corresponding-source and notice validators leak malformed-root AttributeError

`tools/spacefox/visual_bridge.py:174-208` calls `.get` on parsed notice/proof/common roots before checking object type. Both `_validate_corresponding` and `_validate_map_notices` raised AttributeError for a valid immutable SHA/length reference to canonical two-byte `[]`. Native artifact validation reaches them through map source descriptors, while Publisher `_product_files` normalizes ValueError/KeyError/TypeError. The helper escape is observed. A complete mutated artifact integration remains open. Guard root/nested object and array shapes and bind independent malformed-type controls across notices, clips, common records, supplement records and each external reference.

## H07 — Historical replay imports current helper implementations

Full live `native_display02_requalification.py`, `native_timing_requalification.py` and `native_delivery_requalification.py` were read. Restoring historical files and loading only the outer checker under a temporary module name leaves imports through the loaded `tools` package bound to current helper modules. Timing directly invokes current bound-file and observation validators on the reconstructed historical tree. These observations establish current-validator compatibility over historical bytes. Exact historical transitive implementation replay is unproven. No false GREEN was demonstrated. Bind the actual executing helper dependencies and qualify the claim, or implement an explicitly isolated historical helper replay if that stronger claim is required. Existing valid source/log observations remain retained.


## H08 — Supported geometry reaches Python recursion exhaustion

`tools/spacefox/geographic_context.py:231-247` recursively subdivides Douglas–Peucker ranges and slices point arrays. Source admission permits 100,000 vertices per clip. The bounded 1,100-point normal helper input `[(i,float(i%2)) for i in range(1100)]` with tolerance0.3 raised RecursionError under the default recursion limit1000, observed in0.18seconds. Production `_segments` reaches this owner during build_view. Use iterative range subdivision preserving point order and tolerance. Bind adversarial source-line shapes to an independently computed distance/order oracle and require complete candidate refusal or success with old accepted output intact after every error. `_objects` also catches VisualError around `_pooled`, which constructs data without validating. No valid quantization failure was found in the separately bounded finite geometry control, so that handler is an uncovered ineffective rejection branch, without a reproduced full candidate defect claim.

## N09 — Current-proof migration leaves maintained receipt readers unreachable

`tests/retained_native_binding.py:16` eagerly evaluates the legacy `integration13DeltaProof` default and raises KeyError under the currentProof-only catalog. This exact normal entry was observed. Current caller inventory includes display03 receipt binding, current native scene, cross-VM persistence, SFR receipts, current format, catalog activation, native cache budget/feed bounds and native geography suites. `tests/public_proof_inputs.py:78-80` similarly obtains a null legacy reference before indexing it. Public UI binding imports that current closure guard. `tests/native_historical_binding.py` checks current sources against pre-DISPLAY03 inputs when all legacy dispatch refs are absent, before its historical resolver can execute. Current data/timing convergence use that helper. Preserve exact retained receipts and their original source scope, route current applicability through current reviewed owners and separately verified semantic checks, and keep source-mutation negative controls. Historical SDK evidence must retain its observed boundaries through this migration.


## H09 — Diagnostic exact-source runner omits compiled package and input fencing

Full `tools/run_native_localization.py` records production hashes only after compiler return. It records no compiled package digest or generated Cohort/manifest/jungle digests. Execution checks stored source names only, so package substitution, generated probe mutation and added unlisted source files do not fail its pre-launch fence. `native_probe_metrics_runtime.py` records packageSha256 but its run branch does not compare the package bytes before launcher spawn. No modified actual SDK run was performed. Required small controls mutate each bound input and assert refusal before spawn. The release builder's stronger whole-input snapshot fence is a separate retained boundary.

## H10 — Corpus replay expands gzip before checking admitted decoded bytes

`tools/display_corpus.py:384-386` decompresses an entire retained raw page with gzip.decompress. Acquisition admits at most16MiB per source response, while replay has no decoded output cap. `load_complete_corpus` compares the trusted collection digest only after replay. A replaced/corrupt compressed page can therefore exceed the admitted source-byte bound before digest refusal. This is source-derived, with no bomb/stress execution. Use bounded streaming decompression and assert the failure path stops atMAX_BYTES+1, preserves original corpus/accepted artifacts and performs no projection or publication.

### Additional maintained native route disposition

`build_watchface.build(tests=True,test_scope='scene')` compiles NativeSceneTests with removed stopAnimation/animationRunning APIs. Its preview parameter compiles PreviewInputs and optional LifecyclePreview using removed animation state methods. No current repo preview= caller was found. Point/cache display04 builders additionally compile removed BodyBatterySource/TestNative adapters. Legacy executable retirement requires an explicit mapping of its still-needed guarantees to actual current runtime checks, preserving all historical source and immutable observed proof bytes. Reintroducing retired production APIs to satisfy these suites would violate the user's legacy-removal direction.


## N11 — Native inventory defaults retain superseded identities and denominator

A bounded pure call to `tools.native_current_batch.inventory` raised ValueError for current-lifecycle declared `finalAnimationLifecycle` versus actual `finalStaticLifecycle`. The current glob also includes current-language-tests without a corresponding current-508 probe, which remains a later source-derived reconciliation obligation. `native_other_batch.inventory` returned nine files and56tests, while `tests/test_display04_native_inventory.py` expects42. Both observations are inventory-only with no SDK launch. Reconcile current executable dispatch, exact selector identities and the supported test denominator, retaining positive controls and deletion/new-unlisted negative controls. Historical-only suites keep their source-bound receipt boundary through any retirement.


## N12 — Historical catalog batch asserts a contradictory latest-tree oracle

Full `tests/test_current_catalog_next.py` builds latest ROOT in setUpClass and expects current_coverage152configurations/147mapped, while current catalog art closure builds the same ROOT and expects175/175. Both cannot pass for one tree. The next-batch suite already uses explicit historical global18/global19 recipes in its retention method, but its first method still binds latest ROOT. Bind historical batch literals to their exact retained recipe and separately map any required current applicability. Preserve historical counts, original rows and independent identity/rights/coordinates negative controls. Refreshing old expected counts alone would erase the original observation boundary.

## Retained peer audit checkpoint

The complete live denominator is757 after root transferred34 retained-pre-DISPLAY03 source paths to archive ownership. All2195 original shard rows remain represented. Archive/captured ownership is1438 paths. At this checkpoint205live paths have full body inspection/disposition, with552live paths stillPENDING. Full transition/fault/fuzz qualification remainsOPEN. Product source fixes belong to root and need one stable-batch independent verification later. No full SDK suite, rendering campaign, external HTTP request, paid API, install or private signing operation was performed by this peer during this audit.


## H11 — Shared catalog JSON parser leaks recursion failures below descriptor byte limit

`tools/spacefox/catalog.py:209-210` catches ValueError, UnicodeError and TypeError but omits RecursionError. A normal call to `_validate_descriptor` with a valid SHA/length reference to2,201bytes comprising1,100nestedarrays raised RecursionError outside the ValueError family, below the4,096byte descriptor cap. This was an observed bounded pure-Python discriminator. Publisher's product admission wrapper excludes RecursionError. Normalize rejected nesting at the shared Decimal-preserving/duplicate-rejecting JSON owner and bind malformed descriptor/corresponding proof inputs through current admission, preserving the accepted artifact on refusal. Resource/schema limits must remain explicit and supported.

The full1,367line transport suite was reviewed including root's added optional-detail case. Its real HTTP/Git tests already bind distinct source epochs, pagination and quota/CAS failure recovery, primary preservation and no-write refusals. The new large-integer fixture depends on an enabled interpreter integer-digit limit, which is an environment binding for that specific regression. Historical successful receipts remain within their original boundaries.


## H12 — Concurrent amendment can overwrite an accepted source revision

`tools/catalog.py:31-140` reads the accepted recipe, validates a candidate and replaces source without a lock or current-source equality fence. Two normal concurrent amendments can derive the same prior state, allowing the last writer to erase the earlier accepted revision. A source edit during validation is also overwritten. Interleave two valid amendments at the validation barrier and require both curations to survive or one explicit conflict that preserves the winning source. This is source-derived with no repository mutation by the peer.

## H13 — Failed new registry write leaves a permanent retry collision

At `tools/catalog.py:119-126`, registry_created is assigned only after the new content-addressed registry write, flush and fsync complete. A failure during those operations leaves a partial file while finally still sees a null ownership flag. Retrying the same valid amendment detects different bytes at the expected immutable registry name and fails collision admission. Inject one post-creation write/fsync failure, require the old recipe unchanged and require a subsequent normal retry to succeed without manual orphan repair. Existing current transaction tests cover semantic refusals, while these IO ownership phases remain untested.

## H14 — Closed coastlines disappear from the live fallback generator

`tools/build_fallback_world.py:12-22` measures a closed line against identical endpoints. Its numerator becomes zero for every point, and the fallback denominator1 makes every contour collapse to the two identical endpoints. The observed square10pixels wide at tolerance1 became only[(0,0),(0,0)]. The actual source has115closed lines among594. SceneRenderer calls the generated fallback in normal/error-recovery and LOW paths at131,132,279. Use a distance-correct iterative simplifier and independent closed-contour/tolerance controls. Only affected generated fallback and its resource assertions are invalidated, with no full asset rerender needed merely for review.

## H15 — Historical replay destinations can mutate original files outside the temporary tree

`tools/native_ux_requalification.py:78-81` joins unchecked priorAbsent names to the temporary root before unlink. Absolute/parent traversal names escape directly, and relative names through symlinked tests/assets/catalog/openspec directories reach original files. Its priorSnapshots destinations and the same pattern in native_ux02, native_ux03, native_delivery and native_display02 requalification also lack destination confinement before copying. Source-pin checks do not validate destination keys. Known retained records use copied native/tool paths. No destructive discriminator or original-file mutation occurred. Required negative controls mock writes/unlinks and demand rejection before any resolved destination outside the owned copied tree. Unsupported live replay routes can be retired while retaining immutable historical bodies and exact proof boundaries.

## Retained peer hard-stop checkpoint 2026-12-02

The two peer shards retain 2197 paths. The current assigned live denominator is 759 with {"PARTIAL": 1, "PENDING": 391, "REVIEWED": 3, "REVIEWED_GAPS": 364}. Archive ownership remains 1438 explicit transferred paths. The exact remaining live set is preserved in `peer-audit-hold-receipt.json`. These are first-pass reading dispositions. State/error/fault/fuzz completeness and final independent verification remain OPEN.

The effective personal instructions were fully read through this worker. Both per-call output settings were raised explicitly to 1000000. Root then added top-level `tool_output_token_limit=1000000` to its owned configuration. The subsequent same-worker required 60351-byte source read returned 15176 nested-tool tokens, while the model-visible result omitted 3849 tokens. Raw stdout and command receipt were preserved before display. The source remains PARTIAL. The full-output read route is stopped. No additional source reads, tests, recipes, retries or configuration changes follow this checkpoint. The preflight and hold receipts retain exact observed boundaries and unknown billing.

## Explicit user continuation after output-limit check

Root relayed the user’s explicit authorization to continue the entire audit with complete numbered fragments and full raw source/log files on disk. Every delivered range will be recorded. The output limit remains effective. The resumed same-worker read at `3ae6c5150cbb7033d7c0eea056bee2d95888ad4f` omitted 3875 tokens despite both numeric budgets and the disk configuration set to 1000000. Configuration investigation and retries stopped at the user’s direction. No restriction-removal claim is made. Full source and omitted audit obligations remain preserved.

## Retained peer host repair ownership

Root authorized this peer to repair the already-confirmed nonoverlapping host boundaries H09/H10/H12/H13/H15 and historical proof/export routes through self-GREEN using local temporary fixtures and mocked failures. Owned files include tools/catalog.py, tools/refresh_catalog.py, tools/release.py, tools/display_corpus.py, tools/run_native_localization.py, replay helpers as necessary and tests/test_audit_host_recovery.py. Root retains native and spacefox provider/wire/schedule/catalog/geographic/visual_bridge owners. Full remaining live audit and final independent review of root-authored changes remain OPEN.

## Peer host repair checkpoint

These observations cover local host state, mocked failure ports and temporary filesystem effects. There were no real provider requests, Git publication, custody initialization, signing or native SDK launches in this peer group. Historical SDK evidence remains bound to its retained source and actual execution scope. H07 mixed reconstructed/current Python imports, N05 unsupported legacy routes, N07 stale clock read-count expectations, N09 retired locale-proof keys, N11 runner inventories, N12 dated catalog expectations and H17 stale site-flag extension bindings remain under this retained peer's complete audit and repair ownership.

The full live denominator currently contains761paths after adding the two peer source files.390have a full first-pass body review,370remain PENDING and one source remains PARTIAL. The1438archive paths are explicit TRANSFERRED rows in the peer shards and remain owned by the archive auditor. A reviewed source row with coverage gaps does not establish exhaustive tests or final closure.

The actual output restriction remains unchanged. The user expressly authorized continued complete numbered fragments with entire source and logs retained on disk. A later oversized inventory response, chunk bad0ee, contained a truncation marker. No semantic source review or denominator completion is inferred from that listing. Current counts were recomputed from complete files with compact output. Actual model spend is unknown.

Detailed bounded host repairs and retained observations are in peer-host-recovery/HOST-REPAIR.md and self-green.json.

## Maintained route and image boundary checkpoint

N07, N11 inventory, N12 retained negative routes, H18 radial dimensions, H19 shared PNG boundary and H20 gzip image references have the scoped observations and remaining obligations recorded in peer-maintained-routes/ROUTE-REPAIRS.md. Original REDs and retained unsupported bodies remain. Full audit and actual new language route remain OPEN.
