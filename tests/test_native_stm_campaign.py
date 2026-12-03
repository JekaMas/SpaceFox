"""Controls for the native campaign's output fence, not a model of STM behavior."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
from tools.run_native_stm_campaign import coverage_counts


# Reviewed event vocabulary, independent of the runner's implementation table.
EXPECTED_COVERAGE = {
    'display': frozenset('show hide high low off hidden_no duplicate_no frame invalidate'.split()),
    'request': frozenset('start_applied start_no callback_applied callback_no reset_applied session_no finish_cancel finish_idle'.split()),
    'scene': frozenset('request_applied request_no begin_applied fail_applied cancel_applied complete_applied complete_no replace_applied ready_applied queued_failure building_failure failure_no'.split()),
    'storage': frozenset('commit_applied slot_no pointer_no reopen_no invalid_no'.split()),
    'temporal': frozenset('entry_applied entry_no healthy_no reply_success reply_failure reply_no timeout_applied timeout_entry cancel_applied session_after_terminal'.split()),
    'cache-map': frozenset('queue_applied queue_no delivery_applied delivery_no volatile_no durable_no source_applied map_error map_restored'.split()),
    'view': frozenset('show_applied show_no hide_applied hide_no sleep_applied sleep_no wake_applied wake_no hidden_wake_no low_paint same_minute_no hidden_frame_no timer_applied timer_no os_context_change first_wake_without_sleep wake_reconciles_low'.split()),
    'foreground': frozenset('commit_applied slot_failure pointer_failure create_applied bootstrap_applied show_applied hide_applied frame_applied frame_no hidden_volatile volatile_applied stale_no hidden_durable duplicate_durable_no reopen_applied'.split()),
    'fields': frozenset('start_applied stop_applied stopped_no stopped_read_no read_applied change_applied ready_applied missing_applied failure_applied'.split()),
    'fitness': frozenset('start_applied stop_applied sample_applied ready missing failure zero read_applied inactive_read_no steps_complication steps_fallback'.split()),
    'reminder': frozenset('publish_applied wake_post wake_no quiet_consumed write_failure disabled_no reopen_applied post_failure'.split()),
    'source': frozenset('switch_applied hidden_switch old_source_no delivery_applied hide_applied show_applied frame_applied art_applied late_art_no'.split()),
    'art-lease': frozenset('prepare_applied prepare_no start step refuse cancel_applied cancel_no fail complete hide_release sleep_retains'.split()),
    'wake': frozenset('arm register kept pending offline reminder floor healthy registration_failure'.split()),
    'service-failure': frozenset('empty reconfigured send_throw slot_fail pointer_fail checkpoint_fail ipc_fail commit network_fail stale old_owner timeout cancel healthy_no offline restart'.split()),
    'lifecycle-effects': frozenset('show_applied show_duplicate hide_applied hide_duplicate mode_applied mode_duplicate mode_hidden queue_applied queue_rejected delivery_applied delivery_consumed delivery_cancelled delivery_empty clock start_failure stop_failure loader_failure loader_success mode_failure mode_success'.split()),
    'field-lease': frozenset('acquire_success acquire_before acquire_after release_success release_failure register_success register_before register_after callback_release_success callback_release_failure active_read stopped_read_no terminal_cleanup'.split()),
    'cache-retention': frozenset('durable_applied durable_no volatile_applied volatile_no queue_applied queue_no flush_applied flush_no packet_release source_reset floor_retained pending_superseded'.split()),
    'asset-batch': frozenset('select request complete valid_put invalid_put restart corrupt read_fault write_fault write_noop recovery terminal_cleanup'.split()),

}

class NativeCampaignOutputControl(unittest.TestCase):
    def test_partial_worker_setup_stops_owned_workers_and_preserves_cause(self):
        import subprocess
        from tools import run_native_stm_campaign as runner
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            sdk = root / 'sdk'
            compiler = sdk / 'Sdks' / Path(runner.SDK).parent.name / 'bin/monkeyc'
            compiler.parent.mkdir(parents=True)
            compiler.touch()
            (sdk / 'Devices/fr165m').mkdir(parents=True)
            (sdk / 'Devices/fr165m/compiler.json').touch()
            key = root / 'test.der'
            key.write_bytes(b'test-only')
            output = root / 'output'
            output.mkdir()
            started, stopped = [], []
            def command(*arguments, **kwargs):
                if arguments[:3] == ('docker', 'image', 'inspect'):
                    return SimpleNamespace(stdout='sha256:control')
                if arguments[:2] == ('docker', 'run'):
                    name = arguments[arguments.index('--name') + 1]
                    started.append(name)
                    if len(started) == 2:
                        raise subprocess.CalledProcessError(1, arguments, output='setup cause')
                if arguments[:2] == ('docker', 'stop'):
                    stopped.append(arguments[2])
                return SimpleNamespace(stdout='')
            with patch.dict(runner.os.environ, {'SPACEFOX_TEST_KEY': str(key)}), \
                 patch.object(runner, 'command', side_effect=command):
                with self.assertRaises(subprocess.CalledProcessError) as failure:
                    runner.prepare_lanes(root, sdk, output, 3)
            self.assertEqual(failure.exception.output, 'setup cause')
            self.assertEqual(started, stopped)
            self.assertTrue((output / 'partial-lanes.json').is_file())

    def test_owner_coverage_rejects_missing_event_classes(self):
        from tools import run_native_stm_campaign as runner
        self.assertEqual(runner.NAMES, tuple(EXPECTED_COVERAGE))
        for owner, (name, required) in enumerate(EXPECTED_COVERAGE.items()):
            with self.subTest(owner=name):
                complete = '{' + ', '.join(key + '=>1' for key in sorted(required)) + '}'
                self.assertIsNotNone(coverage_counts(complete, owner))
                for missing in required:
                    incomplete = '{' + ', '.join(key + '=>1' for key in sorted(required - {missing})) + '}'
                    self.assertIsNone(coverage_counts(incomplete, owner))
                self.assertIsNone(coverage_counts('{unrelated_positive=>1}', owner))

    def observed(self, *, host_seconds=1, first=1, next_seed=9, productive_ms=606000,
                 mounted_source=None, source_drift=False):
        from tools import run_native_stm_campaign as runner
        raw=("Executing test campaignPilot...\n"
             "DEBUG (00:00): PBT_CAMPAIGN_BEGIN worker=0 owner=0 first=1 version=0.2.9 native_id=12345678 budget_ms=606000\n"
             "DEBUG (00:00): PBT_CAMPAIGN_COVERAGE {show=>1, hide=>1, high=>1, low=>1, off=>1, hidden_no=>1, duplicate_no=>1, frame=>1, invalidate=>1} assertions=100 skipped=0\n"
             f"DEBUG (00:00): PBT_CAMPAIGN_END worker=0 owner=0 first={first} next={next_seed} batches=1 events=10 productive_ms={productive_ms} wall_ms=606000\n"
             "PASS\nRESULTS\nTest: Status:\ncampaignPilot PASS\nRan 1 test\nPASSED (passed=1, failed=0, errors=0)\n")
        process=SimpleNamespace(stdout=raw.splitlines(True),wait=lambda:1,kill=Mock())
        with TemporaryDirectory() as temporary:
            root=Path(temporary);(root/'watchface/stm-property-tests').mkdir(parents=True)
            (root/'isolated').mkdir();output=root/'output';output.mkdir()
            (root/'test.jungle').write_text(runner.jungle_text())
            (root/'watchface/manifest.xml').write_text('<iq:manifest xmlns:iq="http://www.garmin.com/xml/connectiq"><iq:application /></iq:manifest>')
            (root/'watchface/source/generated').mkdir(parents=True)
            (root/'watchface/source/generated/NativeVersion.mc').write_text('const BUILD = "0.2.9"; const ID = "12345678";')
            (root/'campaign-0.prg').write_bytes(b'control-only-not-native-proof')
            def command(*arguments, **kwargs):
                import json
                if arguments[:2] == ('docker', 'inspect'):
                    return SimpleNamespace(stdout=json.dumps([
                        {'Destination': '/source', 'Source': str(mounted_source or root), 'RW': False},
                        {'Destination': '/task', 'Source': str(root), 'RW': True}]))
                if any('/monkeyc' in str(value) for value in arguments):
                    self.assertNotIn('timeout',kwargs)
                if source_drift and any('/monkeyc' in str(value) for value in arguments):
                    (root/'watchface/source/generated/NativeVersion.mc').write_text('changed during compilation')
                return SimpleNamespace(stdout='BUILD SUCCESSFUL')
            with patch.object(runner,'ROOT',root), \
                 patch.object(runner,'command',side_effect=command), \
                 patch.object(runner.subprocess,'Popen',return_value=process), \
                 patch.object(runner.threading,'Timer') as watchdog, \
                 patch.object(runner.time,'monotonic',side_effect=[100,101,101+host_seconds]):
                result=runner.execute(0,0,600,output,('fake-owned',root))
                watchdog.assert_not_called()
                process.kill.assert_not_called()
                return result

    def test_campaign_observer_does_not_impose_an_execution_deadline(self):
        self.assertEqual(self.observed(host_seconds=900)['status'],'GREEN')

    def test_wrong_worktree_mount_is_refused_before_compilation(self):
        with self.assertRaisesRegex(RuntimeError, 'source mount'):
            self.observed(host_seconds=601, mounted_source='/another/worktree')

    def test_compile_source_drift_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, 'changed during compilation'):
            self.observed(host_seconds=601, source_drift=True)

    def test_short_host_observation_cannot_certify_600_seconds(self):
        self.assertEqual(self.observed(host_seconds=1)['status'],'RED')

    def test_duration_and_seed_ranges_have_independent_fences(self):
        self.assertEqual(self.observed(host_seconds=601)['status'],'GREEN')
        self.assertEqual(self.observed(host_seconds=601,productive_ms=600000)['status'],'RED')
        self.assertEqual(self.observed(host_seconds=601,first=2,next_seed=10)['status'],'RED')
        self.assertEqual(self.observed(host_seconds=601,next_seed=1)['status'],'RED')
        self.assertEqual(self.observed(host_seconds=601,next_seed=10)['status'],'RED')

    def test_six_worker_partial_final_wave_and_join(self):
        import threading
        from tools import run_native_stm_campaign as runner
        observed=[];lock=threading.Lock()
        def worker(owner,lane,seconds,output,binding,ready):
            ready.wait(timeout=3)
            with lock:observed.append((owner,ready.parties,threading.get_ident()))
            return dict(status='GREEN',owner=owner)
        with TemporaryDirectory() as temporary, patch.object(runner,'execute',side_effect=worker):
            results=runner.run_batches(list(range(16)),6,1,Path(temporary),[('fake',Path(temporary))]*6)
        self.assertEqual([r['owner'] for r in results],list(range(16)))
        for first,width in ((0,6),(6,6),(12,4)):
            batch=[row for row in observed if first<=row[0]<first+width]
            self.assertEqual(len(batch),width)
            self.assertEqual({row[1] for row in batch},{width})
            self.assertEqual(len({row[2] for row in batch}),width)

    def test_causal_setup_error_is_retained_instead_of_barrier_error(self):
        import threading
        import subprocess
        from tools import run_native_stm_campaign as runner
        def worker(owner,lane,seconds,output,binding,ready):
            if owner==2:raise subprocess.CalledProcessError(1,['fake-compiler'],output='primary compiler diagnostic')
            ready.wait(timeout=3)
            return dict(status='GREEN',owner=owner)
        with TemporaryDirectory() as temporary, patch.object(runner,'execute',side_effect=worker):
            output=Path(temporary)
            with self.assertRaises(subprocess.CalledProcessError):runner.run_batches([0,1,2],3,1,output,[('fake',Path(temporary))]*3)
            self.assertIn('primary compiler diagnostic',(output/'scene-error.txt').read_text())
            self.assertIn('causal_owner=scene',(output/'error.txt').read_text())

    def test_required_coverage_cannot_be_empty_zero_malformed_or_duplicated(self):
        self.assertEqual(coverage_counts('{start_applied=>2, callback_no=>3}'),
                         {'start_applied': 2, 'callback_no': 3})
        for text in ('{}', '{start=>0}', '{start=>1, start=>2}', '{start=1}', 'start=>2'):
            with self.subTest(text=text):
                self.assertIsNone(coverage_counts(text))


if __name__ == '__main__':
    unittest.main()
