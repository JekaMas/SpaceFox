# Native source review

All 40 current native source bodies were read. Executable verification and the complete event/error/resource matrices remain open. Generated numeric byte literals were range-checked separately while their surrounding executable code was read.

| File in watchface/source | State, failure and ownership review |
| --- | --- |
| SpaceFoxApp.mc | Application owns view/cache and their Method cycle. Stop clears loader/cancel callbacks before hiding. A throwing teardown could skip final app references. Settings/menu/display/background callback effects require injected failures. |
| SpaceFoxView.mc | Display owner gates all redraw and work. Deferred resume and repeating art delivery cancel Method references before SDK stop. Renderer, decoded art, fonts, mask and scaled canvas are released on hide/settings/admission. cancelAdmission has no live assignment. Real resource failures remain outside the substituted PBT view. |
| FieldSources.mc | SelectedFields owns one callback, four selected sources and distinct subscriptions. Epoch cancels reentrant acquisition. Stop detaches before external unsubscribe/unregister. Provider/history values retain explicit availability and age. Complete generated effect and cleanup coverage remains open. |
| NativeDisplayLifecycle.mc | HIDDEN/LOW/ACTIVE/OFF plus frame minute, last fitness and initial LOW lease. Pure scalar transitions. Every context flag, cadence and backward-time transition requires independent assertions. |
| SceneLifecycle.mc | Art job generation rejects obsolete completion. MapPresentation retains compact identity/coordinates only. bind publishes identity before coordinate lookup finishes, requiring a transient-failure recovery decision. |
| FeedService.mc | Session/request serials admit one current callback. Snapshot and immutable assets have separate success boundaries. Callback target invoke is unguarded. Expiry/send/cancel/exit/rearm and reentrancy require a complete effect matrix. |
| NativeForegroundApp.mc | Owns source selection, durable/volatile admission, trusted/failed tokens and queue handoff. Graphics suspension preserves compact facts. savePlan/read failures and source replacement require complete recovery traces. |
| NativeCache.mc | EMPTY/VOLATILE/DURABLE accepted RAM and one pending volatile lease. Publisher comparison precedes replacement. Storage adapter errors propagate to foreground/service handlers. |
| NativeTransfer.mc | Owns hourly success cadence, connected retry, disconnected five-minute retry and persisted attempt. Valid future targets derive from matching pointer/plan. Backward clock forces due. |
| NativeTrustedSnapshot.mc | CANDIDATE/SLOT_WRITTEN/COMMITTED two-slot write ordering. Pointer advances after slot. Trusted positional normalization can throw at input boundary. Equal revisions require equal normalized facts. Packet owns projected scene references. |
| NativeUpcomingCache.mc | At most three source-bound scenes. load mutates returned row to add numeric point and may throw on corrupt point text. Foreground caller catches. Restart and malformed-row recovery remain to verify. |
| NativeImmutable.mc | Bounded raw objects and index with protected active/recovery/batch roots. Index/object and paired marker writes can fail separately. Missing objects must remain retryable. Corrupt index currently refuses put, requiring explicit recovery disposition. |
| NativeIncrementalJson.mc | Incremental descriptor parser has bounded lexical work, stack and tokens. dispose releases owner callbacks and source. Old feed projection branches need caller-based removal decision. |
| NativeJson.mc | Generic parser, exact overflow integer lexemes, canonical serializer and hash. Bounds on depth/nodes/bytes. Residual feed-mode parsing is still used for descriptors, while launch-specific projection branches need reachability review. |
| NativeSfr.mc | Read/hash/parser jobs retain build references and detach on completion/dispose. Decoder retains one shard/block/row plus bounded bitmaps. Closure publishes only complete pixel-verified scene. Actual SDK allocation peaks and constructor/step/dispose errors require complementary tests. |
| NativeFeed.mc | Shared descriptor shape/typed-ID/hex helpers and accepted packet interface. Base no-op methods are implemented by NativeTrustedPacket. Every helper throw is owned by art/admission boundary. |
| NativeRenderSource.mc | Source-bound completed head/pending/transfer projection. Storage failure makes ready false. No bitmap owned. |
| NativeVisualRenderer.mc | Fixed rocket frame bitmap. draw sets DC clip and clears only on success. A draw exception can leave clip active in the caller, requiring deterministic restoration test. |
| NativeAnimation.mc | Validates bounded descriptor timeline. Current renderer always draws a fixed image. No runtime rocket animation timer exists. |
| NativeAssetHelpers.mc | Recursive semantic equality and resumable descriptor hashing. NativeFeedHashJob remains live through NativeSfrReadJob. Bounded string/hash ownership persists until digest. |
| NativeAssetTypes.mc | Source-closure anchor comment, no executable code or memory. |
| FeedScene.mc | Pure accepted packet-to-context projection and freshness delegation. No external resources. |
| SceneContext.mc | Owns copied numeric point and scalar scene metadata. pointText/freshnessPolicy reference accepted packet data. cacheRow preserves bounded queue facts. Retention and freshness are arithmetic. |
| SceneRenderer.mc | Owns prepared icons/fonts/rocket/map/LOW resources and fitted layout caches. Optional art/map drawing catches preserve facts. MenuTests include real resource controls. Complete draw-error and stale-DC state coverage remains open. |
| LocalePresentation.mc | Mandatory font set publishes atomically through restore. Failure suspends partial set. Locale/AOD font preparation, dictionary and grapheme table have explicit release fields. Fitting work depends on bounded selected text. |
| Fitness.mc | Reads actual selected Garmin values. READY/WAITING/UNAVAILABLE and reasons remain separate. Provider errors are caught. Explicit ActivityMonitor steps reader is retained. Every selectable source update remains a coverage obligation. |
| ScheduleState.mc | Long UTC arithmetic, null absence and signed T-/T+ formatting. LOW rounds future minutes up. No accumulation timer. UTC inputs and countdown transitions need integration proof. |
| WatchClock.mc | External UTC, local clock and local calendar ports. Hidden events are inert. Existing clock test read-count assertions are stale. |
| LaunchReminder.mc | Background-only posting. Durable consumption precedes quiet/source recheck and notification. Errors fail closed. Watermark, source/sequence and quiet transitions require event coverage. |
| LaunchReminderForeground.mc | Publishes accepted compact three-scene queue. Failed write attempts removal and catches cleanup failure. No foreground posting. |
| SceneSettings.mc | Owns four slot and color arrays, five-language policy and property load. Validated choices/defaults. Automatic-language API can throw to caller. |
| SettingsMenu.mc | SDK view stack retains delegates/app. Property/storage effects can throw. Page navigation and menu-return graphics ownership require normal and failure traces. |
| SettingsMenuText.mc | Five-language text arrays. Current callers use groups0..3. Invalid group indexes empty array. Caller guards and invalid-input disposition remain to verify. |
| FieldText.mc | Resource dictionary loads occur for picker/selected text. Callers handle resource errors. Finite resource references need validation. |
| generated/NativeModels.mc | Generated configuration IDs, bitmap resources and trim anchors inspected. Actual drawable availability and anchor/bitmap bounds need catalog validation. |
| generated/NativeVersion.mc | Release/build identity constants. No mutable resources. Exact input provenance gate required before build. |
| generated/NativeAssets.mc | Generated map/AOD resource switches and six icon resources inspected. Byte values checked0..255. Coordinate decode, table shape and resource correspondence remain to validate. |
| generated/FallbackWorld.mc | Fixed coastline segment drawing. Byte values checked0..255. Four-byte segment alignment and generator provenance remain to validate. |
| generated/LocaleGraphemes.mc | Trusted packed Unicode property resource and bounded generated lookup counts. Validate offsets, varints, codepoints and pinned generator output. |
| generated/SceneStrings.mc | Retained36locale table, five available languages and English default. Resource/system mapping must match current five-language qualification. |
