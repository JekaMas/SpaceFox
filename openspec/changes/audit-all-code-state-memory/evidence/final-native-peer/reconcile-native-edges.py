"""Bind baseline native tag rows to reviewed current symbols and finite proof domains."""
from pathlib import Path
import collections
import hashlib
import json
import re
import subprocess
from tools.monkeyc_source import mask_non_code

ROOT=Path.cwd()
EVIDENCE=ROOT/'openspec/changes/audit-all-code-state-memory/evidence'
BASE='341656ee6658d5e363b7521ada3fe74bd6263ae2'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def scopes(source):
    masked=mask_non_code(source)
    found=[]
    for match in re.finditer(r'\b(class|module|function)\s+(\w+)\b',masked):
        start=masked.find('{',match.end())
        if start<0:
            raise ValueError('missing declaration body')
        depth=1
        end=start+1
        while depth and end<len(masked):
            depth += (masked[end]=='{')-(masked[end]=='}')
            end+=1
        if depth:
            raise ValueError('unbalanced declaration body')
        found.append({'kind':match[1],'name':match[2],'start':source.count('\n',0,match.start())+1,
                      'end':source.count('\n',0,end)+1,'bodySha256':digest(source[match.start():end].encode())})
    for item in found:
        parents=[parent for parent in found if parent['kind']!='function' and parent['start']<=item['start'] and parent['end']>=item['end'] and parent is not item]
        item['symbol']='.'.join([parent['name'] for parent in parents]+[item['name']])
    return found

# Each contract is the reviewed state/effect boundary. Selectors identify the
# recorded executable domain. They do not assert every syntactic branch ran.
CONTRACTS={}
def contract(names,owner,property,selectors,boundary):
    for name in names.split():
        CONTRACTS[name]={'owner':owner,'property':property,'selectors':selectors.split(),'boundary':boundary}

contract('FeedScene NativeFeed SceneContext ScheduleState','scene',
 'Accepted facts project into one scene, nullable unavailable values stay unavailable, source age and precision retain their accepted meanings, zero countdown is elapsed arithmetic.',
 'countdownAffectedBatch stepsCountdownBatch nativeInputFuzzBatch',
 'Scene/schedule finite input domains and source inspection. Physical launch status has no inference from countdown zero.')
contract('FeedService NativeTransfer','request temporal wake service-failure',
 'Current request serial owns callback and deadline. Terminal response or error revokes its lease before cancellation/delivery/rearm. Persisted attempt and five-minute OS floor govern next wake.',
 'countdownAffectedBatch generatedTemporalService generatedServiceFailure terminalExitFaultDoesNotEscapeAndNextSessionRecovers',
 'Fake network, OS scheduling and IPC ports verify owner/effect protocol. Actual future Garmin OS event delivery remains device dependent.')
contract('FieldSources','fields field-lease',
 'Selected four slots share distinct source subscriptions. Possible partial acquisition has a release owner. Pending cleanup drains before reacquisition. Missing/error samples retain explicit availability and later callback/read recovers.',
 'generatedSelectedFields generatedFieldLease generatedFieldCatalog generatedLocalFieldCatalog fields018CapabilityInventory fields018ObservedProviderSizes fields018ChangedIdAndSharedSlots realViewFieldCallbacksAndStop',
 'Finite subscription/provider failure controls and real view callback entry. Sensor/hardware delivery is represented by external ports.')
contract('Fitness','fitness fields',
 'Four formatted outputs use accepted provider values, explicit unavailable states and bounded history. A valid zero remains zero. Freshness expiry and later values recover without fabricated measurements.',
 'generatedFitnessOwners incidentGeneratedHistory incidentFirstPaintExpiry incidentHistoryPolicy realViewFieldCallbacksAndStop',
 'Finite clock/history/provider cases. Hardware sensor accuracy remains outside software assertions.')
contract('FieldText SettingsMenuText','field/menu text',
 'Keys project to localized labels, optional help and unavailable states through bounded lookup tables.',
 'menuAffectedBatch menuPeerControls generatedFieldCatalog',
 'Pure text/lookup projection is source reviewed with finite catalog/menu domains. Native-speaker review remains unobserved.')
contract('LaunchReminder LaunchReminderForeground','reminder',
 'Accepted source-scoped reminder queue is bounded. Enable watermark, quiet hours and consume-before-post prevent duplicate owned notification. Post failure retains consumed state and later eligible event recovers.',
 'generatedReminderOwners reminderPostFailureIsContained physicalHealthRearmRegressionBatch',
 'Fake notification/OS ports verify consumption/effect order. Physical notification presentation remains unobserved.')
contract('LocalePresentation','view locale resources',
 'Presentation owns main/AOD vector fonts and bounded localized text projections. Suspend clears owned fonts. Optional AOD preparation failure releases partial fonts before retry.',
 'realLowFontFailureReleasesAndRecovers realFontAndColdLowFailuresRecover realAppResourceEntryAndRecovery menuAffectedBatch',
 'Actual SDK font acquisitions and injected external font failures are observed. Retained five-primary finite glyph/corpus evidence keeps its historical input scope.')
contract('NativeAnimation','art validation',
 'Bounded animation descriptor validates period, frames, dimensions and monotonic phase before renderer use.',
 'nativeInputFuzzBatch realAssetBuildReadFaultsAndRecovery verifiedRocketDecode',
 'Current NativeSfrBuild.finishRole invokes actual validator. Both-profile nativeInputFuzzBatch observes23malformed animation descriptors, valid boundary controls and healthy next admission. Finite grammar domain is retained.')
contract('NativeAssetHelpers NativeImmutable','asset-batch',
 'Source/catalog/transfer-bound immutable closure verifies exact byte count and independent digest. One VM checksum workspace resets after digest and drops after hash error/app stop. Packed index and active/pending pins preserve retry ownership.',
 'generatedAssetBatch assetIndexFuzzAndRecovery assetStorageFaultsRecoverRepeatedly assetReferenceOracleRejectsPathAndSize assetReadbackRejectsSilentMutation assetClosuresStayWithinWatchHeap immutableChecksumFailureRecovers immutableChecksumReleasedOnAppStop',
 'Exact 19th owner campaign, two-profile targeted controls and ordinary real-Storage benchmark retain their source scopes. The benchmark isolates Storage and checksum resources.')
contract('NativeCache','cache-map cache-retention',
 'Current source owns accepted publisher floor, one volatile packet and pending delivery. Disposing full packet retains ordering floor, old publishers and old sources cannot replace newer accepted facts.',
 'generatedCacheRetention releasedPacketRetainsAcceptedPublisherFloor malformedPublisherStampDoesNotFreezeValidUpdates foreignPointerCannotBlockCurrentSource repairedPointerTokenStillAdmitsNewPublisher countdownAffectedBatch',
 'Finite storage fault and publisher-order domains with source-reviewed compact floor transitions.')
contract('NativeDisplayLifecycle','display',
 'HIDDEN/HIGH/LOW/OFF state owns frame/cadence permissions and initial LOW fitness token. OFF/hide suppress work, wake invalidates frame and cadence once.',
 'generatedDisplayOwners offLowEventSequences offToLowReentersAod offLateSettingsAndFirstFrame coldLowAcquiresOneFieldSnapshot',
 'Scalar owner has no external allocation. Actual view/resource effect checks complement finite display transitions.')
contract('NativeForegroundApp SpaceFoxApp','foreground source lifecycle-effects',
 'App binds source-scoped cache and view. Hidden delivery defers visible effects, durable/volatile admission retains accepted facts and retry, stop detaches owners before teardown and releases VM checksum.',
 'generatedForegroundDelivery generatedSourceSwitch appStopDetachesAfterTeardownFailure initialHiddenViewDefersDisplayRead oldSourceCannotClearFailedAdmission missingSnapshotSlotRecoversWithoutRollback realAppResourceEntryAndRecovery immutableChecksumReleasedOnAppStop',
 'Normal app/view entry and fake storage/OS ports. Physical corrected-watch startup remains unobserved.')
contract('NativeIncrementalJson NativeJson','input parser/hash',
 'Incremental parser consumes bounded grammar work slices, refuses incomplete/control-byte input, disposes owned buffers and restarts without partial token retention. Hash sink preserves exact canonical byte identity.',
 'nativeInputFuzzBatch parserDisposeReleasesOwnedBuffers parserRestartDropsPartialToken digestLexicalScanPreservesCanonicalIdentity generatedAssetBatch',
 '4864 JSON/35 raster mutations and 960 digest lexical refusals are finite recorded corpus. Historical removed parser implementation is source provenance only.')
contract('NativeRenderSource NativeSfr','art-lease decode resource',
 'Build/read/parser/hash/decoder/result ownership moves explicitly. Completion requires full verified closure, failure/cancel disposes current leases and preserves accepted scene and active closure. Bitmap null/throw is controlled refusal with healthy reacquisition.',
 'realAssetBuildReadFaultsAndRecovery realBitmapAllocationFailuresRecover nativeReadAndBuildDisposeDropAllReferences verifiedRocketDecode menuAffectedBatch',
 'Actual SDK bitmap allocations and independent Python fixture digest/pixel hashes, 45 read faults and ten allocation faults complement fake-decoder owner campaign.')
contract('NativeTrustedSnapshot','storage foreground input',
 'Two-slot commit writes complete candidate before active pointer. Envelope and numeric cells normalize before typed use. Optional malformed points become unavailable while accepted facts survive. Invalid cells refuse before replacing durable pointer, next valid update recovers.',
 'countdownAffectedBatch nativeInputFuzzBatch generatedForegroundDelivery generatedSourceSwitch',
 'Original storage campaign retains valid schema domain. New finite accidental stored-cell cases extend boundary coverage through both-profile directly affected SDK GREEN.')
contract('NativeUpcomingCache','foreground future queue input',
 'Accepted publisher namespace owns at most three future scenes. Optional stored point shape projects once into typed coordinate/unavailable value before SceneContext, cache facts and subsequent healthy position survive.',
 'countdownAffectedBatch nativeInputFuzzBatch generatedSourceSwitch',
 'Bounded accepted queue and finite accidental point cells. Arbitrary corruption of every cache field is not an exhaustive claim.')
contract('NativeVisualRenderer SceneRenderer','view art resources',
 'Renderer owns current map/rocket/flag/icons/fonts and AOD data. prepare failure releases partial ownership, draw clip restoration survives graphics error, LOW/OFF/hide/wake retain facts and reacquire required resources.',
 'realFontAndColdLowFailuresRecover realLowFontFailureReleasesAndRecovers realBitmapAllocationFailuresRecover realAppResourceEntryAndRecovery rocketDrawFailureRestoresClip menuAffectedBatch',
 'Seven mandatory resource-load failures and actual SDK font/bitmap controls complement finite graphics observer. Exact physical pixels and hardware power remain unobserved.')
contract('SceneLifecycle','scene cache-map art-lease',
 'Scene generation owns ready/pending/building/failed art. Obsolete completion cannot publish, failed generation waits for newer completed batch. Scalar map fallback preserves accepted point.',
 'generatedViewLifecycle generatedSourceSwitch lowPointRetainedAcrossLifecycle countdownAffectedBatch',
 '19-owner scene/cache/art campaigns plus current normal finite view entry controls. Actual SDK allocation effects use separate resource selectors.')
contract('SceneSettings SettingsMenu','settings event ownership',
 'Settings choices validate before save. Failed side effects remain contained and retryable. Settings/menu transition releases owned view work then restores visible facts with new accepted preferences.',
 'settingsEventFailuresAreContainedAndRetryable menuAffectedBatch menuPeerControls menuCadenceFrames',
 'Finite settings/storage/UI-port controls. Phone settings visual rendering remains separately unobserved.')
contract('SpaceFoxView','view lifecycle-effects art-lease fields',
 'View owns renderer/fonts/build/timers and field callback. Current typed timer delivery clears lease before dispatch, stale callbacks are inert. Menu/hide/LOW/OFF/wake/stop release appropriate resources, preserve cached facts and recover through normal frame entry.',
 'generatedViewLifecycle generatedLifecycleEffects timerCallbackFailureReleasesAndRecovers timerFailureCannotCancelSuccessor loaderFailureRetainsSceneAndAllowsRetry lowLoaderFailureRetriesOnNextFrame defaultLoaderFailureKeepsTheOwnedRetry realViewFieldCallbacksAndStop realFontAndColdLowFailuresRecover realLowFontFailureReleasesAndRecovers realAppResourceEntryAndRecovery',
 'Finite owner campaigns plus production draw/layout/resource/fitness entry with fake external ports and actual SDK allocation checks. Physical corrected-watch acceptance remains open.')
contract('WatchClock','clock arithmetic',
 'UTC, local calendar and formatting are clock projections. Countdown age uses supplied monotonic event ordering and Long UTC arithmetic.',
 'countdownAffectedBatch stepsCountdownBatch generatedFitnessOwners',
 'Pure arithmetic/formatting and fake time boundaries. Device timezone configuration remains OS supplied.')
contract('FallbackWorld NativeAssets NativeModels','generated asset lookup',
 'Generated model IDs resolve resource/anchor tables and bounded world coordinates. Lookup creates no external bitmap/font lease, consumers own resource loading.',
 'anchoredModelFrame verifiedRocketDecode realAppResourceEntryAndRecovery',
 'Pure generated table bodies reviewed in full. Lookup/property observations cover recorded model/catalog domains.')
contract('LocaleGraphemes SceneStrings','generated locale lookup',
 'Generated Unicode range/key tables supply grapheme boundaries and localized resource selection. Consumers own loading and text/font fit.',
 'menuAffectedBatch realFontAndColdLowFailuresRecover',
 'Full generated source review plus retained finite locale/font observations. Native speaker review remains unobserved.')

def bind_edge(row, baseline_symbols, current_lines, current_scopes):
    """An identical statement establishes continuity only inside its owner."""
    if not baseline_symbols:
        exact=[number for number,line in enumerate(current_lines,1)
               if line.strip()==row['source'].strip()
               and not any(scope['start']<=number<=scope['end'] for scope in current_scopes)]
        number=min(exact,key=lambda value:abs(value-row['line'])) if exact else None
        return number,[],'FILE_SCOPE_SOURCE_ONLY_REVIEWED'
    corresponding=[scope for scope in current_scopes
                   if any(scope['symbol']==old['symbol'] for old in baseline_symbols)]
    functions=any(scope['kind']=='function' for scope in baseline_symbols)
    exact=[]
    for number,line in enumerate(current_lines,1):
        in_owner=any(scope['start']<=number<=scope['end'] for scope in corresponding)
        in_function=any(scope['kind']=='function' and scope['start']<=number<=scope['end']
                        for scope in current_scopes)
        if in_owner and (functions or not in_function) and line.strip()==row['source'].strip():
            exact.append(number)
    if exact:
        number=min(exact,key=lambda value:abs(value-row['line']))
        owners=[scope for scope in corresponding if scope['start']<=number<=scope['end']]
        return number,owners,'EXACT_CURRENT_SOURCE_REVIEWED'
    status='CURRENT_SYMBOL_REPLACEMENT_REVIEWED' if corresponding else 'HISTORICAL_REMOVAL_REVIEWED'
    return None,corresponding,status


def reconcile():
    rows=json.loads((EVIDENCE/'native-edges.json').read_text())
    files={}
    for name in sorted({row['path'] for row in rows}):
        raw=(ROOT/name).read_bytes();old=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
        current=raw.decode();historical=old.decode()
        files[name]={'currentSha256':digest(raw),'baselineSha256':digest(old),'current':current.splitlines(),
                     'baselineLines':historical.splitlines(),'baselineCodeLines':mask_non_code(historical).splitlines(),'baseScopes':scopes(historical),'scopes':scopes(current)}

    mapped=[]
    for ordinal,row in enumerate(rows,1):
        name=row['path'];file=files[name];stem=Path(name).stem;claim=CONTRACTS[stem]
        assert file['baselineLines'][row['line']-1].strip()==row['source'].strip()
        symbols=[s for s in file['baseScopes'] if s['kind']=='function' and s['start']<=row['line']<=s['end']]
        if not symbols:
            symbols=[s for s in file['baseScopes'] if s['kind']!='function' and s['start']<=row['line']<=s['end']]
        current_line,current_symbols,status=bind_edge(row,symbols,file['current'],file['scopes'])
        declaration=not symbols or all(s['kind']!='function' for s in symbols)
        pure=stem in {'FieldText','SettingsMenuText','NativeAnimation','NativeFeed','ScheduleState','WatchClock','NativeAssets','NativeModels','LocaleGraphemes','SceneStrings'}
        source_only=not file['baselineCodeLines'][row['line']-1].strip()
        disposition=('SOURCE_ONLY_NON_CODE' if source_only else
                     'FILE_SCOPE_DECLARATION_REVIEW' if status=='FILE_SCOPE_SOURCE_ONLY_REVIEWED' else
                     'HISTORICAL_ONLY' if status=='HISTORICAL_REMOVAL_REVIEWED' else
                     'DECLARATION_OWNERSHIP_REVIEW' if declaration else
                     'PURE_HELPER_WITH_FINITE_COMPLEMENT' if pure else 'OWNER_PROPERTY_FINITE_DOMAIN')
        tag_meanings={
            'return':'Control outcome in reviewed symbol. The linked selector tests its recorded owner/input domain.',
            'detach':('Possible lease/reference assignment reviewed with owner contract.' if re.search(r'=\s*null',row['source']) and not declaration else 'Lexical nullability/guard/declaration candidate. No release effect is inferred from this tag.'),
            'allocation':('Constructor/allocation site owned by the linked lifecycle contract.' if re.search(r'\bnew\s+',file['baselineCodeLines'][row['line']-1]) else 'Lexical allocation candidate, reviewed at its current symbol.'),
            'catch':'Failure branch reviewed for retained facts, owned cleanup and retry. Selector scope identifies injected port domain.',
            'finally':'Guaranteed cleanup block reviewed against the current owner lifecycle.',
            'throw':'Explicit input/phase refusal reviewed with valid recovery and caller boundary.',
            'external':('SDK inheritance/type declaration. Runtime effects belong to linked entry methods.' if declaration else 'External SDK/effect port reviewed with linked contract and explicit physical/port limits.')}
        mapped.append({'id':ordinal,'baseline':row,'tagClaims':{tag:('Comment/string lexical candidate, retained as source-only provenance.' if source_only else tag_meanings[tag]) for tag in row['tags']},'baselineSymbols':[s['symbol'] for s in symbols],
                       'currentSourceSha256':file['currentSha256'],'currentLine':current_line,
                       'currentSymbols':[{k:s[k] for k in ('symbol','start','end')} for s in current_symbols],
                       'sourceDisposition':status,'proofDisposition':disposition,'contract':stem,
                       'historicalSuccessor':('NativeIncrementalJson consumes resumable current descriptors; synchronous legacy parser/projection removed' if status=='HISTORICAL_REMOVAL_REVIEWED' and stem=='NativeJson' else
                          'NativeDescriptorHashJob measures full current descriptor bytes; legacy feed span/ignored hashing removed' if status=='HISTORICAL_REMOVAL_REVIEWED' and stem=='NativeAssetHelpers' else
                          'NativeBatch.selectSource/parseIndex validates current catalog/transfer closure; legacy raw header parsing removed' if status=='HISTORICAL_REMOVAL_REVIEWED' and stem=='NativeImmutable' else None)})

    out={'schema':1,'reviewer':'final_native_peer','baseline':BASE,
         'baselineInventory':{'path':'openspec/changes/audit-all-code-state-memory/evidence/native-edges.json','sha256':digest((EVIDENCE/'native-edges.json').read_bytes()),'rows':len(rows)},
         'method':'Each original row retained verbatim and bound to current exact source or reviewed same-symbol replacement/removal. Tags are lexical candidates. Contracts identify finite executable domains and explicit limits, source review has its own receipt.',
         'sourceReview':'final-native-peer/current-native-delta-review.json and native-body-review.json',
         'campaigns':'current-testing-checkpoint.json, nineteen exact prior source scopes retained',
         'normalEntry':'final-native-peer/current-reconciled/reconciled-result.json, original204 observations retained with current semantic applicability changes separately reconciled',
         'currentNativeRepairStatus':'GREEN_TWO_PROFILE_AFFECTED_8_PLUS_EXTENDED_RESOURCE_2_RECONCILED204',
         'externalObligations':['physical corrected FR165/FR165Music device observation','actual OS background delivery and hardware sensor/notification presentation','native-speaker locale review and phone settings rendering'],
         'counts':{'rows':len(mapped),'sourceDispositions':dict(collections.Counter(x['sourceDisposition'] for x in mapped)),'proofDispositions':dict(collections.Counter(x['proofDisposition'] for x in mapped))},
         'currentChangedFunctions':[{
             'path':name,'symbol':symbol['symbol'],'start':symbol['start'],'end':symbol['end'],'bodySha256':symbol['bodySha256'],
             'contract':Path(name).stem,'sourceDisposition':('CURRENT_ADDED_FUNCTION_REVIEWED' if not any(old['symbol']==symbol['symbol'] for old in file['baseScopes']) else 'CURRENT_CHANGED_FUNCTION_REVIEWED'),
             'directedStatus':('DIRECTLY_AFFECTED_TWO_PROFILE_SDK_GREEN' if Path(name).stem in {'NativeTrustedSnapshot','NativeUpcomingCache'} else 'RETAINED_SOURCE_BOUND_FINITE_DOMAIN')}
             for name,file in files.items() for symbol in file['scopes'] if symbol['kind']=='function'
             and not any(old['symbol']==symbol['symbol'] and old['bodySha256']==symbol['bodySha256'] for old in file['baseScopes'])],
         'contracts':CONTRACTS,'files':{name:{k:v for k,v in f.items() if k.endswith('Sha256')} for name,f in files.items()},'rows':mapped}
    assert len(mapped)==1508 and set(x['id'] for x in mapped)==set(range(1,1509))
    assert set(Path(x['path']).stem for x in rows)<=CONTRACTS.keys()
    (EVIDENCE/'final-native-peer/native-edge-reconciliation.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out['counts'],indent=2))


if __name__=="__main__":
    reconcile()
