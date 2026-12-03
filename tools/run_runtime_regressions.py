#!/usr/bin/env python3
"""Run the checked-in production Monkey C incident and STM regression suite.

Requires the pinned SDK, external test key and a task-owned running simulator.
Exact selectors run in a single SDK batch per profile; no SDK or simulator is installed.
"""
from __future__ import annotations
import argparse
import json
import hashlib
import re
from pathlib import Path
import sys

from tools.build_watchface import ROOT, BuildBlocked, build, discover, native_build_inputs, retained_compile_inputs
from tools.native_test_cohort import validate_cohort
from tools.run_native_tests import observe_program, parse_output

SELECTORS = (
    'generatedAssetBatch', 'assetBatchRejectsPrematureCompletion', 'assetIndexFuzzAndRecovery',
    'assetTraceFixturesAreIsolated', 'assetStorageFaultsRecoverRepeatedly',
    'assetBatchMalformedIndexStateRecovers', 'assetReferenceOracleRejectsPathAndSize',
    'assetIndexRetainsActiveAndPendingClosures', 'assetIndexCompactsInstalledRowsAndRetriesWrite',
    'assetReadbackRejectsSilentMutation',
    'assetClosuresStayWithinWatchHeap', 'immutableChecksumFailureRecovers', 'immutableChecksumReleasedOnAppStop',
    'nativePackedIndexStorageBudget',
    'nativeReadAndBuildDisposeDropAllReferences', 'settingsEventFailuresAreContainedAndRetryable',
    'realLowFontFailureReleasesAndRecovers',
    'realFontAndColdLowFailuresRecover',
    'realViewFieldCallbacksAndStop',
    'realAssetBuildReadFaultsAndRecovery',
    'realBitmapAllocationFailuresRecover',
    'realAppResourceEntryAndRecovery',

    'stopDuringAcquisition', 'timerStopFailureKeepsCleanup', 'staleTimerCannotAffectSuccessor',
    'timerStartFailureRecovers', 'generatedLifecycleEffects',
    'lifecycleEffectOracleRejectsMissingSchedule', 'rocketDrawFailureRestoresClip',
    'callbackFailureTerminatesAndRecovers', 'callbackLeaseOwnershipAndReentrantCompletion',
    'appStopDetachesAfterTeardownFailure',
    'reminderPostFailureIsContained', 'generatedReminderOwners',
    'timerCallbackFailureReleasesAndRecovers',
    'timerFailureCannotCancelSuccessor', 'visualTimerFailureRetainsFactsAndWaitsForNewBatch',
    'loaderFailureRetainsSceneAndAllowsRetry', 'lowLoaderFailureRetriesOnNextFrame',
    'defaultLoaderFailureKeepsTheOwnedRetry',
    'generatedCacheRetention', 'cacheRetentionOracleRejectsForgottenFloor',
    'generatedFieldLease', 'fieldLeaseOracleRejectsForgottenRelease',
    'malformedPublisherStampDoesNotFreezeValidUpdates', 'foreignPointerCannotBlockCurrentSource',
    'failedSubscriptionReleasesPossibleAcquisition', 'failedSubscriptionReleaseRetainsRetryOwnership',
    'releasedPacketRetainsAcceptedPublisherFloor', 'repairedPointerTokenStillAdmitsNewPublisher',
    'initialHiddenViewDefersDisplayRead', 'viewEntryFaultsAreContained',
    'appEntryModeFaultsAreContained', 'modeFailureQueuesVolatileUntilNextObservedFrame', 'terminalExitFaultDoesNotEscapeAndNextSessionRecovers',
    'reentrantFitnessStop', 'notificationDoesNotTearDown', 'generatedSelectedFields',
    'nativeInputFuzzBatch', 'parserDisposeReleasesOwnedBuffers', 'digestLexicalScanPreservesCanonicalIdentity', 'parserRestartDropsPartialToken',
    'verifiedRocketDecode', 'incidentFreshHistory', 'incidentHistoryPolicy', 'incidentCustomDuplicateOrdering',
    'incidentFreshCacheTransientFailure', 'incidentGeneratedHistory', 'incidentFirstPaintExpiry',
    'physicalHealthRearmRegressionBatch', 'menuAffectedBatch', 'menuPeerControls', 'menuCadenceFrames',
    'countdownAffectedBatch', 'generatedViewLifecycle', 'generatedFitnessOwners',
    'foregroundArtTimerBudget', 'cadenceNoPeriodicTimers', 'coldLowAcquiresOneFieldSnapshot',
    'generatedForegroundCadence', 'anchoredModelFrame', 'stepsCountdownBatch',
    'offToLowReentersAod', 'offLowEventSequences', 'offLateSettingsAndFirstFrame', 'generatedDisplayOwners', 'lowPointRetainedAcrossLifecycle',
    'generatedSourceSwitch', 'generatedForegroundDelivery', 'lateLayoutAndColdBootstrap', 'generatedFieldCatalog', 'generatedLocalFieldCatalog', 'generatedCatalogViewLifecycle', 'generatedLocalViewLifecycle', 'generatedBuiltinSlotMatrix', 'fields018CapabilityInventory', 'fields018ObservedProviderSizes', 'fields018ChangedIdAndSharedSlots',
    'oldSourceCannotClearFailedAdmission', 'missingSnapshotSlotRecoversWithoutRollback',
    'generatedTemporalService', 'generatedServiceFailure',
)
PROFILES = ('fr165', 'fr165m')
DISPATCH_INPUT = 'compile-inputs/runtime-dispatch/RuntimeSelectors.mc'


def runtime_aliases(selectors=None) -> tuple[str, ...]:
    selected = SELECTORS if selectors is None else selectors
    return tuple('sf' + format(SELECTORS.index(name), '03d') for name in selected)


def runtime_dispatch_source() -> str:
    lines = ['// Generated exact runtime selector aliases. Each remains a separate SDK test.',
             'import Toybox.Test;']
    for alias, name in zip(runtime_aliases(), SELECTORS):
        lines.append('(:test,:typecheck(false)) function ' + alias + '(logger) {return ' + name + '(logger);}')
    return '\n'.join(lines) + '\n'


def parse_runtime_alias_output(raw: str, raw_exit: int, selectors: tuple[str, ...]) -> dict:
    aliases = runtime_aliases(selectors)
    parsed = parse_runtime_output(raw, raw_exit, aliases)
    names = dict(zip(aliases, selectors))
    return {**parsed, 'expected_tests': list(selectors),
            'observed_tests': {names[alias]: result for alias, result in parsed['observed_tests'].items()
                               if alias in names},
            'native_aliases': names}


def parse_runtime_output(raw: str, raw_exit: int, selector: str | tuple[str, ...]) -> dict:
    # These are the production lifecycle's precise diagnostics, not a general
    # allowance for unknown output. Any other line remains fail-closed.
    filtered = []
    active = False
    for line in raw.splitlines(keepends=True):
        text = line.strip()
        if re.fullmatch(r'Executing test \w+\.\.\.', text):
            active = True
        elif text in ('PASS', 'FAIL', 'ERROR', 'RESULTS'):
            active = False
        if active and re.fullmatch(r'SF_VIEW mode=(HIGH|LOW|OFF) pending=(true|false)', text):
            continue
        filtered.append(line)
    expected = (selector,) if isinstance(selector, str) else selector
    return parse_output(''.join(filtered), raw_exit, expected)


def validate_runtime_build(root: Path, folder: Path, profile: str, receipt: dict) -> None:
    if (receipt.get('status') != 'compiled' or receipt.get('product') != profile
            or receipt.get('test_scope') != 'runtime'):
        raise BuildBlocked('runtime build does not match the requested profile and test scope')
    dispatch = folder / DISPATCH_INPUT
    if not dispatch.is_file() or dispatch.read_text() != runtime_dispatch_source():
        raise BuildBlocked('runtime selector alias mapping differs from the exact selected tests')
    record = {'inputHashes': receipt.get('input_hashes'),
              'generatedInputs': receipt.get('generated_inputs'),
              'package': Path(receipt.get('package', '')).name,
              'packageSha256': receipt.get('package_sha256')}
    try:
        validate_cohort(folder, record, native_build_inputs(root, tests=True, test_scope="runtime"), retained_compile_inputs(folder))
    except RuntimeError as error:
        raise BuildBlocked(str(error)) from error


def reusable_build(root: Path, folder: Path, profile: str) -> dict | None:
    receipt_path = folder / 'build.json'
    if not receipt_path.exists():
        return None
    receipt = json.loads(receipt_path.read_text())
    validate_runtime_build(root, folder, profile, receipt)
    return receipt


def retained_result(old: dict, receipt: dict, selector: str) -> dict | None:
    if old.get('package_sha256') != receipt['package_sha256']:
        return None
    selectors = tuple(old.get('batch_selectors', ()))
    log = Path(old.get('log', ''))
    if selector not in selectors or not log.is_file() or 'raw_exit_code' not in old:
        return None
    verdict = (parse_runtime_alias_output(log.read_text(), old['raw_exit_code'], selectors)
               if old.get('batch_aliases') else parse_runtime_output(log.read_text(), old['raw_exit_code'], selectors))
    return old if verdict['status'] == 'passed' else None


def execute(root: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    context = discover(root)
    results_path = output / 'results.json'
    previous = json.loads(results_path.read_text()) if results_path.exists() else []
    by_selector = {(row['profile'], row['selector']): row for row in previous}
    results = []
    for profile in PROFILES:
        folder = output / profile
        receipt = reusable_build(root, folder, profile) or build(
            folder, root=root, tests=True, test_scope='runtime', profile=profile)
        validate_runtime_build(root, folder, profile, receipt)
        remaining = []
        for selector in SELECTORS:
            old = retained_result(by_selector.get((profile, selector), {}), receipt, selector)
            if old is None:
                remaining.append(selector)
            else:
                results.append(old)
        if remaining:
            batch = tuple(remaining)
            number = 1
            while (folder / ('runtime-batch-' + str(number))).exists():
                number += 1
            dest = folder / ('runtime-batch-' + str(number))
            validate_runtime_build(root, folder, profile, receipt)
            try:
                actual = observe_program(receipt['package'], dest, context, runtime_aliases(batch), profile)
                verdict = parse_runtime_alias_output(actual['raw'], actual['raw_exit_code'], batch)
                validate_runtime_build(root, folder, profile, receipt)
            except Exception as error:
                dest.mkdir(parents=True, exist_ok=True)
                (dest / 'runner-error.txt').write_text(repr(error) + '\n')
                verdict = {'status': 'failed', 'error': str(error)}
            for selector in batch:
                results.append({'profile': profile, 'selector': selector, **verdict,
                                'batch_selectors': list(batch),
                                'batch_aliases': list(runtime_aliases(batch)),
                                'log': str(dest / 'native-tests.log'),
                                'package_sha256': receipt['package_sha256']})
            results_path.write_text(json.dumps(results, indent=2) + '\n')
            if verdict['status'] != 'passed':
                raise BuildBlocked('runtime batch failed or was incomplete: ' + profile)
        validate_runtime_build(root, folder, profile, receipt)
    results_path.write_text(json.dumps(results, indent=2) + '\n')
    if len(results) != len(PROFILES) * len(SELECTORS) or any(row['status'] != 'passed' for row in results):
        raise BuildBlocked('runtime regressions incomplete or failed; inspect raw result directory')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        execute(ROOT, args.output.resolve())
    except (BuildBlocked, OSError) as error:
        print('BLOCKED/FAILED: ' + str(error), file=sys.stderr)
        return 2
    print('Runtime regressions PASS: both profiles, all exact selectors')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
