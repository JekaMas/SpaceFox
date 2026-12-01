"""The Pages status ambiguity must not strand a proven pre-POST failure."""

from pathlib import Path
from contextlib import redirect_stderr
from io import StringIO
import json
import unittest
from unittest.mock import Mock, patch

from tools import cloud_feed
from tools.spacefox.cloud import CloudError, Pages, _readback_error


ROOT = Path(__file__).resolve().parents[1]
STEP = 'POST once, then bound async polling and cancellation finality'
HISTORICAL_LINE = (
    '2026-11-28T22:58:34.1694674Z cloud-feed: live immutable file missing, mixed or corrupt; '
    'readback={"actual":{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},'
    '"expected":{"bytes":6193,"sha256":"b6663c95c5db14150e7843d8802c8320cfb19bba93f21b517e81eae12c89abcd"},'
    '"kind":"mutable-root","path":"feed.json.txt","phase":"closure","status":503}'
)
STEP_EXIT = '2026-11-28T22:58:34.1898609Z ##[error]Process completed with exit code 2.'
PREPOST = 'cloud-feed: deployment stopped before Pages POST'


class CompletedAttempt:
    def __init__(self):
        self.intent = dict(runId=46198774409, runAttempt=1, repository='JekaMas/SpaceFox',
                           source='ed703dec8fd76b4c0df6fcaddf49f0b3b9da6bed')
        self.run = dict(id=self.intent['runId'], run_attempt=1, head_sha=self.intent['source'],
                        head_branch='main', status='completed', event='workflow_dispatch',
                        path='.github/workflows/update-feed.yml', repository={'full_name': self.intent['repository']})
        self.job = dict(id=141147479092, name='deploy', run_id=self.intent['runId'],
                        head_sha=self.intent['source'], status='completed', conclusion='failure',
                        steps=[dict(name=STEP, status='completed', conclusion='failure',
                                    started_at='2026-11-28T22:58:17Z', completed_at='2026-11-28T22:58:34Z')])

    def request(self, method, url, **kwargs):
        if method != 'GET':
            raise AssertionError('pre-POST witness must never write to Pages')
        value = {'total_count': 1, 'jobs': [self.job]} if '/jobs?' in url else self.run
        return (200, json.dumps(value).encode())


class SchedulePrePostRecoveryTest(unittest.TestCase):
    def setUp(self):
        self.attempt = CompletedAttempt()
        self.pages = Pages(self.attempt.intent['repository'], 'local', http=self.attempt)

    def witness(self, *log_lines, source=None):
        if source is None:
            source = lambda name, revision: (ROOT / name).read_text()
        with patch.object(self.pages, '_job_log', return_value='\n'.join(log_lines)), \
             patch.object(self.pages, '_source_text', side_effect=source):
            return self.pages.never_started(self.attempt.intent)

    def test_exact_recorded_feed_sidecar_unavailable(self):
        self.assertTrue(self.witness(HISTORICAL_LINE, STEP_EXIT))

    def test_exact_readback_failures_and_unrelated_ambiguity(self):
        for path, expected, status, actual, phase, message in (
            ('feed.json', None, 503, b'', 'root', 'live feed unavailable; retain active/pending'),
            ('watch.json', b'previous watch', 404, b'', 'closure', 'live immutable file missing, mixed or corrupt'),
            ('feed.json', b'first version', 200, b'second version', 'after-closure',
             'live feed changed during exact closure observation'),
        ):
            with self.subTest(path=path, phase=phase):
                diagnostic = _readback_error(message, path, expected, status, actual, phase=phase)
                self.assertTrue(self.witness(f'2026-11-28T22:58:34Z cloud-feed: {diagnostic}', STEP_EXIT))

        for line in (
            HISTORICAL_LINE.replace('2026-11-28T22:58:34.', '2026-11-28T22:59:34.'),
            HISTORICAL_LINE.replace('mutable-root', 'immutable-file'),
            HISTORICAL_LINE.replace('"closure"', '"after-closure"'),
            '2026-11-28T22:58:33Z cloud-feed: HTTP deadline/transport failed; remote outcome may be unknown',
            '2026-11-28T22:58:33Z cloud-feed: Pages status empty throughout bounded polling; intent retained',
        ):
            with self.subTest(line=line):
                self.assertFalse(self.witness(line, STEP_EXIT))
        self.assertFalse(self.witness(HISTORICAL_LINE, HISTORICAL_LINE, STEP_EXIT))
        self.assertFalse(self.witness(HISTORICAL_LINE))

    def test_changed_origin_does_not_authorize_repost(self):
        def unexpected_origin(name, revision):
            raw = (ROOT / name).read_text()
            if name == 'tools/spacefox/cloud.py':
                return raw.replace('live = site.observe(pub)', 'pages.create(intent, id_token)\n        live = site.observe(pub)')
            return raw

        self.assertFalse(self.witness(HISTORICAL_LINE, STEP_EXIT, source=unexpected_origin))

    def test_preflight_faults_emit_owned_signal_but_post_fault_remains_ambiguous(self):
        stored = dict(repository='JekaMas/SpaceFox', source='a'*40, runId=42, runAttempt=1)
        pub, site, pages = Mock(), Mock(), Mock()
        pub.head=pub.running_code='a'*40
        pub.ledger={'active': None, 'code_revision': pub.running_code}
        site.observe.return_value=None
        config = ['--repository', stored['repository'], '--site', 'https://example.invalid',
                  '--local-qualification', 'deploy', '--expected-base', pub.head]
        cases = ((pub._context, 0), (site.observe, 0), (pages.create, 1))
        with patch.object(cloud_feed, 'source_revision', return_value=pub.running_code), \
             patch.object(cloud_feed, 'GitState'), patch.object(cloud_feed, 'Publisher', return_value=pub), \
             patch.object(cloud_feed, 'Site', return_value=site), patch.object(cloud_feed, 'Pages', return_value=pages), \
             patch.object(cloud_feed, 'oidc_token', return_value='test-only') as oidc, \
             patch.dict(cloud_feed.os.environ, {'GITHUB_RUN_ID':'42', 'GITHUB_RUN_ATTEMPT':'1'}), \
             patch('tools.spacefox.cloud.journal', return_value={'status':'armed','intent':stored}):
            for owner, posts in (*cases, (oidc, 0)):
                with self.subTest(owner=str(owner)):
                    owner.side_effect=CloudError('HTTP deadline/transport failed; remote outcome may be unknown')
                    stderr=StringIO()
                    with redirect_stderr(stderr):
                        self.assertEqual(cloud_feed.main(config), 2)
                    lines=stderr.getvalue().splitlines()
                    self.assertEqual(pages.create.call_count, posts)
                    self.assertEqual(PREPOST in lines, posts == 0)
                    self.assertEqual(self.witness(*(f'2026-11-28T22:58:34Z {line}' for line in lines), STEP_EXIT),
                                     posts == 0)
                    owner.side_effect=None
                    pages.create.reset_mock()
