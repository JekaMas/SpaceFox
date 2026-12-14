"""Bounded Pages GET recovery and actionable observation of the public watch feed."""

from contextlib import redirect_stdout
from email.utils import formatdate
from io import StringIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import unquote

from tests.test_basic_publisher_clock import http_site
from tools import check_feed_freshness
from tools.spacefox import cloud
from tools.spacefox.schedule import RefreshPolicy
from tools.spacefox.watch_snapshot import encode_snapshot


NOW = 1796100000


class Clock:
    def __init__(self):
        self.elapsed = 0
        self.delays = []

    def monotonic(self):
        return self.elapsed

    def time(self):
        return NOW + self.elapsed

    def sleep(self, seconds):
        self.delays.append(seconds)
        self.elapsed += seconds


class ReplayHTTP(cloud.HTTP):
    def __init__(self, replies):
        self.replies = iter(replies)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return reply


class ReadbackRetries(unittest.TestCase):
    def observe(self, responses, *, deadline=20):
        transport = ReplayHTTP(responses)
        clock = Clock()
        reader = cloud.Site('https://example.invalid/SpaceFox', http=transport)
        with patch.object(cloud, 'time', clock):
            result = reader._get_before('feed.json.txt', 8192, deadline)
        return result, clock.delays, transport.calls

    def test_real_http_adapter_recovers_sidecar_and_honors_retry_after(self):
        replies = [
            (503, b'not schedule content', {'Retry-After': '2'}),
            (502, b'', {}),
            (200, b'accepted bytes', {'Content-Type': 'text/plain'}),
        ]
        clock = Clock()
        with http_site(lambda path, i: replies[i - 1]) as (site, calls), patch.object(cloud, 'time', clock):
            self.assertEqual(cloud.Site(site, local_http=True).get('feed.json.txt', 8192), (200, b'accepted bytes'))
        self.assertEqual(calls, [('GET', '/feed.json.txt')] * 3)
        self.assertEqual(clock.delays, [2, 2])

    def test_retry_after_date_and_timeout_share_one_deadline(self):
        hint = formatdate(NOW + 7, usegmt=True)
        result, pauses, calls = self.observe([
            (503, b'', hint), cloud.HTTPUnavailable('connection dropped'), (200, b'valid', None),
        ])
        self.assertEqual(result, (200, b'valid'))
        self.assertEqual(pauses, [7, 2])
        self.assertEqual([call[2]['timeout'] for call in calls], [20, 13, 11])
        self.assertEqual([call[0] for call in calls], ['GET'] * 3)

    def test_exhaustion_and_retry_after_outside_deadline(self):
        status = (503, b'', None)
        result, pauses, calls = self.observe([status] * 3)
        self.assertEqual(result, status[:2])
        self.assertEqual(pauses, [1, 2])
        self.assertEqual(len(calls), 3)
        result, pauses, calls = self.observe([(503, b'', '20')], deadline=20)
        self.assertEqual(result, status[:2])
        self.assertEqual(pauses, [])
        self.assertEqual(len(calls), 1)

    def test_invalid_retry_after_uses_default_and_permanent_errors_do_not_retry(self):
        result, pauses, calls = self.observe([(504, b'', 'not a delay'), (404, b'', None)])
        self.assertEqual(result, (404, b''))
        self.assertEqual(pauses, [1])
        self.assertEqual(len(calls), 2)
        clock = Clock()
        response = (200, b'wrong MIME', {'Content-Type': 'text/html'})
        with http_site(lambda path, i: response) as (site, calls), patch.object(cloud, 'time', clock):
            with self.assertRaises(cloud.CloudError):
                cloud.Site(site, local_http=True).get('feed.json.txt', 8192)
        self.assertEqual(clock.delays, [])
        self.assertEqual(calls, [('GET', '/feed.json.txt')])

    def test_nonempty_read_budget_keeps_empty_from_authorizing_bootstrap(self):
        paths = []

        def respond(raw_path, _):
            paths.append(raw_path)
            return (200, b'', {'Content-Length': '0'}) if raw_path == '/feed.json' else (404, b'', {})

        with http_site(respond) as (base, _):
            site = cloud.Site(base, local_http=True)
            pub = SimpleNamespace(ledger={'active': None, 'pending': None})
            with self.assertRaisesRegex(cloud.CloudError, 'neither exact durable'):
                site.observe(pub)
            self.assertTrue(any(path != unquote(path) for path in paths))
            paths.clear()
            self.assertEqual(site.get('feed.json', 0), (200, b''))
            self.assertEqual(paths, ['/feed.json'])

    def test_persistent_empty_responses_respect_one_deadline(self):
        class EmptyHTTP(cloud.HTTP):
            def __init__(self):
                self.calls = []

            def request(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs['timeout']))
                clock.elapsed += 1
                return 200, b'', None

        clock = Clock()
        transport = EmptyHTTP()
        site = cloud.Site('https://example.invalid', http=transport)
        with patch.object(cloud, 'time', clock), self.assertRaisesRegex(cloud.CloudError, 'deadline exceeded'):
            site._get_before('watch.json', 8192, 4)
        self.assertEqual([timeout for _, _, timeout in transport.calls], [4, 3, 2, 1])
        self.assertEqual({unquote(url) for _, url, _ in transport.calls}, {'https://example.invalid/watch.json'})
        self.assertGreater(len({url for _, url, _ in transport.calls}), 1)
        self.assertEqual(clock.delays, [])

    def test_worker_disconnect_propagates_as_typed_failure_without_generic_retries(self):
        reply = SimpleNamespace(returncode=0, stdout=b'[null,"",null]')
        with patch.object(cloud.subprocess, 'run', return_value=reply) as worker:
            with self.assertRaises(cloud.HTTPUnavailable):
                cloud.HTTP().request('POST', 'https://example.invalid/deploy')
        worker.assert_called_once()


class FreshnessAlert(unittest.TestCase):
    def snapshot(self, epoch, *, generation=310):
        publisher = {'instance': 'a' * 64, 'generation': generation, 'selectionValidatedUtc': epoch}
        return encode_snapshot({'publisher': publisher, 'refreshPolicy': vars(RefreshPolicy()), 'launch': None,
                                'catalogDigest': 'b' * 64, 'visualSelection': None, 'nativeTransfer': None}, {})

    def check(self, response):
        requests = []

        def get(name, limit):
            requests.append((name, limit))
            return response

        result = check_feed_freshness.check(SimpleNamespace(get=get), clock=lambda: NOW)
        self.assertEqual(requests, [('watch.json', 8192)])
        return result

    def test_two_hour_threshold_and_no_generation_shortcut(self):
        self.assertTrue(self.check((200, self.snapshot(NOW - 7199)))[0])
        for generation in (309, 310):
            with self.subTest(generation=generation):
                ok, message = self.check((200, self.snapshot(NOW - 7200, generation=generation)))
                self.assertFalse(ok)
                self.assertIn(f'generation {generation}', message)
                self.assertIn('age 7200s, limit 7200s', message)

    def test_healthy_timestamp_recovers_and_malformed_or_unavailable_fail(self):
        for response, description in (
            ((503, b''), 'unavailable (HTTP 503)'),
            ((200, b'{}'), 'malformed'),
            ((200, self.snapshot(NOW + 1)), 'malformed'),
            ((200, self.snapshot(True)), 'malformed'),
            ((200, self.snapshot(None)), 'no confirmed provider validation'),
        ):
            with self.subTest(description=description):
                ok, message = self.check(response)
                self.assertFalse(ok)
                self.assertIn(description, message)
        self.assertTrue(self.check((200, self.snapshot(NOW)))[0])

    def test_fresh_timestamp_cannot_hide_a_missing_bridge_version(self):
        broken = json.loads(self.snapshot(NOW))
        del broken['data'][6]['version']
        ok, message = self.check((200, json.dumps(broken).encode()))
        self.assertFalse(ok)
        self.assertIn('malformed', message)

    def test_cli_returns_one_and_an_actionable_annotation_for_failed_health(self):
        output = StringIO()
        with patch.object(check_feed_freshness, 'check', return_value=(False, 'watch.json unavailable (HTTP 503)')), redirect_stdout(output):
            self.assertEqual(check_feed_freshness.main(['--site', 'https://example.invalid/SpaceFox']), 1)
        self.assertIn('::error title=SpaceFox schedule freshness::watch.json unavailable (HTTP 503)', output.getvalue())
        self.assertIn('Inspect the SpaceFox serialized feed run and Pages availability', output.getvalue())
