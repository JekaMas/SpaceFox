"""Portable inventory/parser controls; these do not run native code."""
import re
import unittest
from pathlib import Path
from tools.run_runtime_regressions import SELECTORS, PROFILES, parse_runtime_output
from tools.run_native_tests import parse_output

ROOT = Path(__file__).resolve().parents[1]

class RuntimeRegressionInventory(unittest.TestCase):
    def test_exact_selectors_exist_once_in_compiled_runtime_sources(self):
        names = ('stm-property-tests', 'activity-menu-tests', 'health-incident-tests', 'countdown-tests',
                 'physical-six-tests', 'fields018-tests')
        source = '\n'.join(p.read_text() for name in names for p in (ROOT / 'watchface' / name).glob('*.mc'))
        self.assertEqual(PROFILES, ('fr165', 'fr165m'))
        self.assertEqual(len(SELECTORS), len(set(SELECTORS)))
        self.assertEqual(set(SELECTORS), {
            'lifecycleEffectOracleRejectsMissingSchedule', 'rocketDrawFailureRestoresClip',
            'callbackFailureTerminatesAndRecovers', 'callbackLeaseOwnershipAndReentrantCompletion',
            'appStopDetachesAfterTeardownFailure', 'reminderPostFailureIsContained', 'generatedReminderOwners',
            'timerCallbackFailureReleasesAndRecovers', 'timerFailureCannotCancelSuccessor',
            'visualTimerFailureRetainsFactsAndWaitsForNewBatch', 'loaderFailureRetainsSceneAndAllowsRetry',
            'lowLoaderFailureRetriesOnNextFrame', 'defaultLoaderFailureKeepsTheOwnedRetry',
            'generatedCacheRetention', 'cacheRetentionOracleRejectsForgottenFloor',
            'generatedFieldLease', 'fieldLeaseOracleRejectsForgottenRelease',
            'malformedPublisherStampDoesNotFreezeValidUpdates', 'foreignPointerCannotBlockCurrentSource',
            'failedSubscriptionReleasesPossibleAcquisition', 'failedSubscriptionReleaseRetainsRetryOwnership',
            'releasedPacketRetainsAcceptedPublisherFloor', 'repairedPointerTokenStillAdmitsNewPublisher',
            'initialHiddenViewDefersDisplayRead', 'viewEntryFaultsAreContained', 'appEntryModeFaultsAreContained',
            'modeFailureQueuesVolatileUntilNextObservedFrame', 'terminalExitFaultDoesNotEscapeAndNextSessionRecovers',
            'nativeInputFuzzBatch', 'parserDisposeReleasesOwnedBuffers', 'digestLexicalScanPreservesCanonicalIdentity', 'parserRestartDropsPartialToken',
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
            'reentrantFitnessStop', 'notificationDoesNotTearDown', 'generatedSelectedFields',
            'verifiedRocketDecode', 'incidentFreshHistory', 'incidentHistoryPolicy', 'incidentCustomDuplicateOrdering',
            'incidentFreshCacheTransientFailure', 'incidentGeneratedHistory', 'incidentFirstPaintExpiry',
            'physicalHealthRearmRegressionBatch', 'menuAffectedBatch', 'menuPeerControls', 'menuCadenceFrames',
            'countdownAffectedBatch', 'generatedViewLifecycle', 'generatedFitnessOwners',
            'foregroundArtTimerBudget', 'cadenceNoPeriodicTimers', 'coldLowAcquiresOneFieldSnapshot',
            'generatedForegroundCadence', 'anchoredModelFrame', 'stepsCountdownBatch',
            'offToLowReentersAod', 'offLowEventSequences', 'offLateSettingsAndFirstFrame', 'generatedDisplayOwners', 'lowPointRetainedAcrossLifecycle',
            'generatedSourceSwitch', 'generatedForegroundDelivery', 'lateLayoutAndColdBootstrap',
            'generatedFieldCatalog', 'generatedLocalFieldCatalog', 'generatedCatalogViewLifecycle',
            'generatedLocalViewLifecycle', 'generatedBuiltinSlotMatrix', 'fields018CapabilityInventory',
            'fields018ObservedProviderSizes', 'fields018ChangedIdAndSharedSlots',
            'oldSourceCannotClearFailedAdmission', 'missingSnapshotSlotRecoversWithoutRollback',
            'generatedTemporalService', 'generatedServiceFailure',
        })
        for selector in SELECTORS:
            declaration = r'(?m)^[ \t]*\(:test\b[^\r\n]*\)[ \t]*(?:\r?\n[ \t]*)?function\s+'
            self.assertEqual(len(re.findall(declaration+re.escape(selector)+r'\s*\(', source)), 1, selector)

    def test_runner_rejects_missing_and_late_failure(self):
        raw = 'Executing test one...\nPASS\n===\nRESULTS\nTest: Status:\none PASS\nRan 1 test\nPASSED (passed=1, failed=0, errors=0)\n'
        self.assertEqual(parse_output(raw, 1, ('one',))['status'], 'passed')
        self.assertEqual(parse_output(raw, 1, ('one','two'))['status'], 'failed')
        self.assertEqual(parse_output(raw + 'ERROR\n', 1, ('one',))['status'], 'failed')
        observed = raw.replace('PASS\n===', 'SF_VIEW mode=HIGH pending=false\nPASS\n===')
        self.assertEqual(parse_runtime_output(observed, 1, 'one')['status'], 'passed')
        self.assertEqual(parse_runtime_output(observed.replace('pending=false', 'pending=unexpected'), 1, 'one')['status'], 'failed')
        self.assertEqual(parse_runtime_output(observed + 'ERROR\n', 1, 'one')['status'], 'failed')
        self.assertEqual(parse_output('', 124, ('one',))['status'], 'failed')

    def test_batch_parser_requires_every_requested_identity_and_complete_summary(self):
        raw = ('Executing test one...\nSF_VIEW mode=LOW pending=false\nPASS\n'
               'Executing test two...\nPASS\n===\nRESULTS\nTest: Status:\n'
               'one PASS\ntwo PASS\nRan 2 tests\nPASSED (passed=2, failed=0, errors=0)\n')
        self.assertEqual(parse_runtime_output(raw, 1, ('one', 'two'))['status'], 'passed')
        self.assertEqual(parse_runtime_output(raw, 1, ('one', 'three'))['status'], 'failed')
        self.assertEqual(parse_runtime_output(raw + 'ERROR\n', 1, ('one', 'two'))['status'], 'failed')

    def test_sdk_batch_names_are_separate_arguments(self):
        import subprocess
        import tempfile
        from unittest.mock import patch
        from tools.run_native_tests import observe_program
        context = {'java': Path('/test/java'), 'compiler': Path('/test/compiler.jar'), 'sdk': Path('/test/sdk')}
        with tempfile.TemporaryDirectory() as folder, patch('tools.run_native_tests.run') as run:
            run.return_value = subprocess.CompletedProcess([], 1, 'test output')
            for selection, arguments in [('one', ['one']), (('one', 'two'), ['one', 'two'])]:
                result = observe_program('/test/program.prg', Path(folder), context, selection)
                self.assertEqual(result['command'][-1-len(arguments):], ['-t', *arguments])
                self.assertIsNone(run.call_args.kwargs['timeout'])

    def test_short_aliases_preserve_every_native_test_boundary(self):
        from tools.run_runtime_regressions import runtime_aliases, runtime_dispatch_source, parse_runtime_alias_output
        aliases = runtime_aliases()
        self.assertEqual(len(aliases), len(SELECTORS))
        self.assertEqual(len(set(aliases)), len(aliases))
        # The observed SDK transport truncated the original list at byte975.
        self.assertLess(len(' '.join(aliases).encode('ascii')), 975)
        source = runtime_dispatch_source()
        calls = re.findall(r'function (sf\d+)\(logger\) \{return (\w+)\(logger\);\}', source)
        self.assertEqual(calls, list(zip(aliases, SELECTORS)))
        selected = SELECTORS[:2]
        raw = ('Executing test sf000...\nPASS\nExecuting test sf001...\nPASS\n'
               'RESULTS\nTest: Status:\nsf000 PASS\nsf001 PASS\n'
               'Ran 2 tests\nPASSED (passed=2, failed=0, errors=0)\n')
        result = parse_runtime_alias_output(raw, 1, selected)
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(result['observed_tests'], dict.fromkeys(selected, 'PASS'))
        for broken in (raw.replace('sf001', 'sf999'), raw + 'ERROR\n', raw.replace('sf001 PASS\n', 'sf000 PASS\n')):
            self.assertEqual(parse_runtime_alias_output(broken, 1, selected)['status'], 'failed')

if __name__ == '__main__': unittest.main()
