"""Authority writes against bare Git, with directed transport outcomes."""
from contextlib import contextmanager
from pathlib import Path
from shlex import quote
from signal import SIGPIPE
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from tests.test_current_motion_publisher import NOW, ROOT, git
from tools.spacefox.catalog import build_catalog
from tools.spacefox.cloud import arm, journal, write_scheduling_witness
from tools.spacefox.native_motion import PROFILE, build_artifact
from tools.spacefox.publisher import ANCHOR_REF, STATE_REF, Conflict, GitDeadline, GitState, Publisher, StateError, _push_failure


@contextmanager
def authority(*, bootstrap=True):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        source, remote = root / 'source', root / 'remote'
        source.mkdir()
        remote.mkdir()
        git(remote, 'init', '--bare', '-q')
        git(source, 'init', '-q')
        git(source, 'config', 'user.name', 'Test')
        git(source, 'config', 'user.email', 'test@example.invalid')
        git(source, 'commit', '--allow-empty', '-qm', 'source')
        git(source, 'push', '-q', str(remote), 'HEAD:refs/heads/main')
        code = git(source, 'rev-parse', 'HEAD')
        store = GitState(str(remote))
        try:
            if bootstrap:
                store.bootstrap(code)
            yield store, source, remote, code
        finally:
            store.close()


def interrupted(args):
    return CompletedProcess(args, 1, b'', b'error: RPC failed; HTTP 503 curl 22 The requested URL returned error: 503\n')


def ready(store, code):
    pub = Publisher(store, code)
    pub.reconcile(None)
    return pub


class AuthorityGitPushRecoveryTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(ROOT)

    def pending(self, store, code):
        pub = ready(store, code)
        token = pub.reserve(pub.head, NOW)
        pub.accept_source(pub.head, token, (), NOW, selection_validated_utc=NOW)
        envelope = pub.publisher_envelope(NOW)
        files, digest = build_artifact(pub.schedule, self.catalog, NOW, publisher=envelope, root=ROOT)
        pub.prepare(pub.head, NOW, files, digest, feed_publisher=envelope, artifact_profile=PROFILE)
        return pub

    def test_reservation_retries_identical_push_after_remote_base_observation(self):
        with authority() as (store, _, _, code):
            pub = ready(store, code)
            original, pushes, observations = store._git, [], []

            def execute(*args, **kwargs):
                if args[0] == 'push':
                    pushes.append(args)
                    if len(pushes) == 1:
                        return interrupted(args)
                    self.assertTrue(observations)
                elif args[0] == 'ls-remote' and pushes:
                    observations.append(args)
                return original(*args, **kwargs)

            with patch.object(store, '_git', side_effect=execute):
                token = pub.reserve(pub.head, NOW)
            self.assertEqual(len(pushes), 2)
            self.assertEqual(pushes[0], pushes[1])
            self.assertEqual(set(observations[0][-3:]), {STATE_REF, ANCHOR_REF, store.source_ref})
            reopened = Publisher(store, code)
            self.assertEqual([r['id'] for r in reopened.ledger['requests']], [token])
            self.assertEqual(reopened.head, pub.head)

    def test_real_git_receive_process_disconnects_before_update_then_recovers(self):
        with authority() as (store, _, remote, code):
            pub = ready(store, code)
            script = remote.parent / 'receive-once'
            marker = quote(str(remote.parent / 'interrupt-observed'))
            script.write_text(f'#!/bin/sh\nif [ ! -f {marker} ]; then\n'
                              f'  touch {marker}\n  exec git-receive-pack --advertise-refs "$@"\nfi\nexec git-receive-pack "$@"\n')
            script.chmod(0o755)
            original, results = store._git, []

            def execute(*args, **kwargs):
                if args[0] != 'push':
                    return original(*args, **kwargs)
                answer = original(args[0], f'--receive-pack={script}', *args[1:], **kwargs)
                results.append(answer)
                return answer

            with patch.object(store, '_git', side_effect=execute):
                token = pub.reserve(pub.head, NOW)
            self.assertEqual(len(results), 2)
            self.assertNotEqual(results[0].returncode, 0)
            self.assertTrue(results[0].returncode == -SIGPIPE or
                            b'the remote end hung up unexpectedly' in results[0].stderr)
            self.assertEqual(results[1].returncode, 0)
            reopened = Publisher(store, code)
            self.assertEqual([r['id'] for r in reopened.ledger['requests']], [token])

    def test_late_first_commit_is_accepted_after_the_retry_reports_a_stale_lease(self):
        with authority() as (store, _, _, code):
            pub = ready(store, code)
            previous = pub.head
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                if args[0] != 'push':
                    return original(*args, **kwargs)
                pushes.append(args)
                if len(pushes) == 1:
                    return interrupted(args)
                # The delayed first attempt lands after the initial readback.
                self.assertEqual(store._refs(STATE_REF)[STATE_REF], previous)
                landed = original(*pushes[0], **kwargs)
                self.assertEqual(landed.returncode, 0)
                reply = f'!\t{args[-1]}\t[rejected] (stale info)\n'.encode()
                return CompletedProcess(args, 1, reply, b'')

            with patch.object(store, '_git', side_effect=execute):
                token = pub.reserve(previous, NOW)
            self.assertEqual(len(pushes), 2)
            self.assertEqual(pushes[0], pushes[1])
            reopened = Publisher(store, code)
            self.assertEqual(reopened.head, pub.head)
            self.assertEqual([r['id'] for r in reopened.ledger['requests']], [token])

    def test_witness_accepts_landed_commit_after_lost_ack_without_replaying(self):
        with authority() as (store, _, _, code):
            pub = self.pending(store, code)
            facts = pub.ledger
            digest = self.catalog_digest(pub)
            dated = '2026-11-13'
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                result = original(*args, **kwargs)
                if args[0] == 'push':
                    self.assertEqual(result.returncode, 0)
                    pushes.append(args)
                    return interrupted(args)
                return result

            with patch.object(store, '_git', side_effect=execute):
                reopened = write_scheduling_witness(pub, dated, digest)
            self.assertEqual(len(pushes), 1)
            self.assertEqual(reopened.ledger, facts)
            self.assertEqual(store._refs(STATE_REF)[STATE_REF], reopened.head)
            self.assertIs(write_scheduling_witness(reopened, dated, digest), reopened)

    def test_arm_observes_exact_landed_intent_after_worker_deadline(self):
        with authority() as (store, _, _, code):
            pub = self.pending(store, code)
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                result = original(*args, **kwargs)
                if args[0] == 'push':
                    self.assertEqual(result.returncode, 0)
                    pushes.append(args)
                    raise GitDeadline('Git push deadline exceeded')
                return result

            with patch.object(store, '_git', side_effect=execute):
                reopened, intent = arm(pub, expected=pub.head, repository='local/spacefox',
                                       run_id=41, run_attempt=1, artifact_id=91, now=NOW)
            self.assertEqual(len(pushes), 1)
            self.assertEqual(journal(reopened)['intent'], intent)
            self.assertEqual(journal(reopened)['status'], 'armed')
            self.assertEqual(reopened.ledger, pub.ledger)

    def test_bootstrap_requires_exact_atomic_pair_when_ack_is_lost(self):
        with authority(bootstrap=False) as (store, _, _, code):
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                result = original(*args, **kwargs)
                if args[0] == 'push':
                    self.assertEqual(result.returncode, 0)
                    self.assertIn('--atomic', args)
                    pushes.append(args)
                    return interrupted(args)
                return result

            with patch.object(store, '_git', side_effect=execute):
                commit = store.bootstrap(code)
            self.assertEqual(len(pushes), 1)
            self.assertEqual(store._refs(STATE_REF, ANCHOR_REF), {STATE_REF: commit, ANCHOR_REF: commit})
            self.assertEqual(Publisher(store, code).ledger['generation'], 0)

    def test_rejected_lease_cannot_overwrite_a_competing_writer(self):
        with authority() as (store, _, _, code):
            pub = ready(store, code)
            other = GitState(store.remote)
            original, pushes = store._git, []
            try:
                winner = ready(other, code)

                def execute(*args, **kwargs):
                    if args[0] == 'push':
                        pushes.append(args)
                        if len(pushes) == 1:
                            winner.reserve(winner.head, NOW)
                    return original(*args, **kwargs)

                with patch.object(store, '_git', side_effect=execute), self.assertRaises(Conflict):
                    pub.reserve(pub.head, NOW)
                self.assertEqual(len(pushes), 1)
                self.assertEqual(store.load(), (winner.head, winner.ledger))
            finally:
                other.close()

    def test_hook_refusal_reports_a_sanitized_reason_without_retry(self):
        with authority() as (store, _, remote, code):
            pub = ready(store, code)
            initial = pub.head
            hook = remote / 'hooks/pre-receive'
            hook.write_text('#!/bin/sh\necho PRIVATE_HOOK_DIAGNOSTIC >&2\nexit 1\n')
            hook.chmod(0o755)
            original, results = store._git, []

            def execute(*args, **kwargs):
                answer = original(*args, **kwargs)
                if args[0] == 'push':
                    results.append(answer)
                return answer

            with patch.object(store, '_git', side_effect=execute), self.assertRaisesRegex(StateError, 'remote rejected') as error:
                pub.reserve(initial, NOW)
            self.assertNotIn('PRIVATE_HOOK_DIAGNOSTIC', str(error.exception))
            self.assertEqual(len(results), 1)
            self.assertIn(b'PRIVATE_HOOK_DIAGNOSTIC', results[0].stderr)
            self.assertEqual(store.load()[0], initial)

    def test_source_change_after_interruption_prevents_retry(self):
        with authority() as (store, source, remote, code):
            pub = ready(store, code)
            initial = pub.head
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                if args[0] == 'push':
                    pushes.append(args)
                    if len(pushes) == 1:
                        git(source, 'commit', '--allow-empty', '-qm', 'new source')
                        git(source, 'push', '-q', str(remote), 'HEAD:refs/heads/main')
                        return interrupted(args)
                return original(*args, **kwargs)

            with patch.object(store, '_git', side_effect=execute), self.assertRaisesRegex(StateError, 'source'):
                pub.reserve(initial, NOW)
            self.assertEqual(len(pushes), 1)
            self.assertEqual(store.load()[0], initial)

    def test_changed_anchor_refuses_acknowledgement_even_with_exact_state(self):
        with authority() as (store, _, remote, code):
            pub = ready(store, code)
            initial = pub.head
            anchor = store._refs(ANCHOR_REF)[ANCHOR_REF]
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                result = original(*args, **kwargs)
                if args[0] == 'push':
                    self.assertEqual(result.returncode, 0)
                    pushes.append(args)
                    git(remote, 'update-ref', ANCHOR_REF, code, anchor)
                    return interrupted(args)
                return result

            with patch.object(store, '_git', side_effect=execute), self.assertRaisesRegex(Conflict, 'authority refs changed'):
                pub.reserve(initial, NOW)
            self.assertEqual(len(pushes), 1)
            self.assertEqual(pub.head, initial)
            refs = store._refs(STATE_REF, ANCHOR_REF)
            self.assertEqual(refs[STATE_REF], pushes[0][-1].split(':', 1)[0])
            self.assertEqual(refs[ANCHOR_REF], code)

    def test_unknown_failure_and_unavailable_readback_do_not_retry(self):
        for unavailable in (False, True):
            with self.subTest(unavailable=unavailable), authority() as (store, _, _, code):
                pub = ready(store, code)
                initial = pub.head
                original, pushes = store._git, []

                def execute(*args, **kwargs):
                    if args[0] == 'push':
                        pushes.append(args)
                        if unavailable:
                            raise GitDeadline('Git push deadline exceeded')
                        return CompletedProcess(args, 1, b'', b'fatal: Could not read from remote repository.\nPRIVATE_UNKNOWN_FAILURE')
                    if args[0] == 'ls-remote' and pushes and unavailable:
                        raise GitDeadline('Git ls-remote deadline exceeded')
                    return original(*args, **kwargs)

                with patch.object(store, '_git', side_effect=execute), self.assertRaisesRegex(
                        StateError, 'outcome unknown' if unavailable else 'exit 1') as error:
                    pub.reserve(initial, NOW)
                self.assertNotIn('PRIVATE_UNKNOWN_FAILURE', str(error.exception))
                self.assertEqual(len(pushes), 1)
                self.assertEqual(store.load()[0], initial)

    def test_explicit_permission_and_integrity_failures_take_precedence_over_disconnect(self):
        for phrase, reason in (
            (b'error: RPC failed; HTTP 403 curl 22 PRIVATE_REFUSAL', 'HTTP request refused'),
            (b'fatal: loose object PRIVATE_OBJECT is corrupt', 'integrity or protocol check refused'),
        ):
            with self.subTest(reason=reason), authority() as (store, _, _, code):
                pub = ready(store, code)
                initial = pub.head
                original, pushes = store._git, []

                def execute(*args, **kwargs):
                    if args[0] == 'push':
                        pushes.append(args)
                        errors = phrase + b'\nfatal: the remote end hung up unexpectedly\n'
                        return CompletedProcess(args, 1, b'', errors)
                    return original(*args, **kwargs)

                with patch.object(store, '_git', side_effect=execute), self.assertRaisesRegex(StateError, reason) as error:
                    pub.reserve(initial, NOW)
                self.assertNotIn('PRIVATE_', str(error.exception))
                self.assertEqual(len(pushes), 1)
                self.assertEqual(store.load()[0], initial)

    def test_fatal_http_status_form_preserves_retry_and_hard_refusal(self):
        for status, expected in ((408, 'transient'), (500, 'transient'), (502, 'transient'),
                                 (503, 'transient'), (504, 'transient'),
                                 (401, 'hard'), (403, 'hard'), (429, 'hard')):
            message = f"fatal: unable to access 'https://PRIVATE_REMOTE/': The requested URL returned error: {status}\n".encode()
            with self.subTest(status=status):
                self.assertEqual(_push_failure(CompletedProcess([], 128, b'', message))[0], expected)
                if expected == 'hard':
                    combined = message + b'fatal: the remote end hung up unexpectedly\n'
                    self.assertEqual(_push_failure(CompletedProcess([], -SIGPIPE, b'', combined))[0], 'hard')
        for denial in (b"fatal: unable to access 'https://PRIVATE_REMOTE/': SSL certificate problem",
                       b'fatal: protocol error: PRIVATE_PROTOCOL'):
            combined = b"fatal: unable to access 'https://PRIVATE_REMOTE/': The requested URL returned error: 503\n" + denial
            self.assertEqual(_push_failure(CompletedProcess([], -SIGPIPE, b'', combined))[0], 'hard')
        with authority() as (store, _, _, code):
            pub = ready(store, code)
            original, pushes = store._git, []
            def execute(*args, **kwargs):
                if args[0] == 'push':
                    pushes.append(args)
                    if len(pushes) == 1:
                        return CompletedProcess(args, 128, b'',
                            b"fatal: unable to access 'https://PRIVATE_REMOTE/': The requested URL returned error: 503\n")
                return original(*args, **kwargs)
            with patch.object(store, '_git', side_effect=execute):
                token = pub.reserve(pub.head, NOW)
            self.assertEqual(len(pushes), 2)
            self.assertEqual(pushes[0], pushes[1])
            self.assertEqual([r['id'] for r in Publisher(store, code).ledger['requests']], [token])

    def test_retry_exhaustion_stops_after_two_transient_pushes(self):
        with authority() as (store, _, _, code):
            pub = ready(store, code)
            initial = pub.head
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                if args[0] == 'push':
                    pushes.append(args)
                    return interrupted(args)
                return original(*args, **kwargs)

            with patch.object(store, '_git', side_effect=execute), self.assertRaisesRegex(
                    StateError, 'transport interrupted; authority remains at the expected base'):
                pub.reserve(initial, NOW)
            self.assertEqual(len(pushes), 2)
            self.assertEqual(pushes[0], pushes[1])
            self.assertEqual(store.load()[0], initial)

    def test_one_bootstrap_ref_is_neither_success_nor_a_retryable_base(self):
        with authority(bootstrap=False) as (store, _, remote, code):
            original, pushes = store._git, []

            def execute(*args, **kwargs):
                if args[0] == 'push':
                    pushes.append(args)
                    target = next(a for a in args if a.endswith(':' + STATE_REF) and not a.startswith('-'))
                    original('push', f'--force-with-lease={STATE_REF}:', str(remote), target)
                    return interrupted(args)
                return original(*args, **kwargs)

            with patch.object(store, '_git', side_effect=execute), self.assertRaises(Conflict):
                store.bootstrap(code)
            self.assertEqual(len(pushes), 1)
            self.assertEqual(set(store._refs(STATE_REF, ANCHOR_REF)), {STATE_REF})
            with self.assertRaisesRegex(StateError, 'bootstrap authority already exists'):
                store.bootstrap(code)

    @staticmethod
    def catalog_digest(pub):
        import json
        return json.loads(pub.pending_files()['feed.json'])['catalogSourceDigest']
