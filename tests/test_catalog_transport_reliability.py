"""Metadata HTTP and retry tests with a real child worker and local Git."""
from contextlib import contextmanager, redirect_stderr
from copy import deepcopy
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from subprocess import CompletedProcess
from ssl import SSLCertVerificationError, SSLEOFError, SSLError
from urllib.error import URLError
import threading
import unittest
from unittest.mock import Mock, patch

from tests import test_current_metadata_publisher as metadata_fixture
from tests.test_current_motion_publisher import NOW, captured_starship
from tools.refresh_catalog import scheduled
from tools.spacefox import catalog_refresh
from tools.spacefox.catalog_refresh import CatalogRefresh, RefreshError
from tools.spacefox.provider import ProviderError, normalize_launch
from tools.spacefox.publisher import Publisher


@contextmanager
def metadata_site(respond):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            reply = respond(self.path)
            if reply is not None:
                status, headers, body = reply
                self.send_response_only(status)
                for name, value in headers.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)
            self.close_connection = True

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


class CatalogTransportReliabilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        candidate, objects = metadata_fixture.captured()
        cls.country_pages = {
            page['url'].removeprefix('https://ll.thespacedevs.com'):
                objects['objects/' + page['body']['sha256'] + '.json']
            for page in candidate['coverage']['pages'] if page['collection'] == 'countries'
        }
        cls.first, cls.second = list(cls.country_pages)[:2]
        cls.right_now = NOW + 1

    @contextmanager
    def authority(self):
        with metadata_fixture.CurrentMetadataPublisherTest().authority() as (pub, store, code):
            token = pub.reserve(pub.head, NOW, trigger='manual')
            pub.accept_source(pub.head, token, (normalize_launch(captured_starship(), NOW),),
                              NOW, selection_validated_utc=NOW)
            yield pub, store, code

    def page(self, path, base, *, content_type='application/json', body=None):
        if body is None:
            body = self.country_pages[path].replace(b'https://ll.thespacedevs.com', base.encode())
        return 200, {'Date': formatdate(NOW, usegmt=True), 'Content-Type': content_type,
                     'Content-Length': str(len(body))}, body

    def test_disconnect_retries_exact_page_with_a_fresh_reserved_slot(self):
        calls = []
        diagnostics = StringIO()

        def respond(path):
            # Inspect durable authority at each observed attempt, in the server.
            doc = store.load()[1]
            calls.append((path, deepcopy(doc['requests'][-1]), doc['backoff_until_utc']))
            return None if len(calls) == 1 else self.page(path, base)

        with self.authority() as (pub, store, code), metadata_site(respond) as base:
            settings = dict(origin=base, local_http=True)
            with redirect_stderr(diagnostics):
                result = scheduled(pub, self.right_now, max_requests=3, **settings)
            self.assertEqual((result['status'], result['requests']), ('partial', 3))
            self.assertEqual([url for url, _, _ in calls], [self.first, self.first, self.second])
            permits = [slot for _, slot, _ in calls]
            self.assertEqual(len({slot['id'] for slot in permits}), 3)
            self.assertTrue(all(slot['purpose'] == 'catalog' and slot['outcome'] == 'reserved' for slot in permits))
            self.assertTrue(all(backoff is None for _, _, backoff in calls))
            reopened = Publisher(store, code)
            self.assertEqual([r['outcome'] for r in reopened.ledger['requests']],
                             ['success', 'failed', 'success', 'success'])
            self.assertEqual(reopened.ledger['selection_validated_utc'], NOW)
            self.assertEqual(reopened.ledger['generation'], 0)
            pages = CatalogRefresh(reopened, **settings).journal['staging']['pages']
            self.assertEqual([p['url'] for p in pages], [base + self.first, base + self.second])
            self.assertEqual([p['validatedUtc'] for p in pages], [NOW, NOW])
        self.assertIn('catalog HTTP connection interrupted', diagnostics.getvalue())
        self.assertNotIn(base, diagnostics.getvalue())

    def test_repeated_disconnect_stops_after_one_retry_and_honors_backoff_after_restart(self):
        calls = []

        def respond(path):
            calls.append(path)
            return None if len(calls) <= 2 else self.page(path, base)

        with self.authority() as (pub, store, code), metadata_site(respond) as base:
            settings = dict(origin=base, local_http=True)
            with redirect_stderr(StringIO()), self.assertRaisesRegex(RefreshError, 'catalog HTTP connection interrupted'):
                scheduled(pub, self.right_now, max_requests=4, **settings)
            self.assertEqual(calls, [self.first, self.first])
            reopened = Publisher(store, code)
            reopened.reconcile(None)
            backoff = self.right_now + 300
            self.assertEqual(reopened.ledger['backoff_until_utc'], backoff)
            self.assertEqual([r['outcome'] for r in reopened.ledger['requests']], ['success', 'failed', 'failed'])
            self.assertEqual(CatalogRefresh(reopened, **settings).journal['staging']['pages'], [])
            yielded = scheduled(reopened, backoff - 1, **settings)
            self.assertEqual((yielded['status'], yielded['requests']), ('yielded', 0))
            resumed = scheduled(reopened, backoff, max_requests=1, **settings)
            self.assertEqual((resumed['status'], resumed['requests']), ('partial', 1))
            self.assertEqual(calls, [self.first] * 3)

    def test_exhausted_request_budget_leaves_a_charged_failure_and_backoff(self):
        calls = []

        def respond(path):
            calls.append(path)
            return None

        with self.authority() as (pub, _, _), metadata_site(respond) as base:
            with self.assertRaisesRegex(RefreshError, 'catalog HTTP connection interrupted'):
                scheduled(pub, self.right_now, max_requests=1, origin=base, local_http=True)
            self.assertEqual(calls, [self.first])
            self.assertEqual(pub.ledger['backoff_until_utc'], self.right_now + 300)
            self.assertEqual(pub.ledger['requests'][-1]['outcome'], 'failed')

    def test_bad_content_and_retry_after_stay_visible_without_a_retry(self):
        for defect in ('malformed', 'mime', 'truncated', '429'):
            calls = []

            def respond(path):
                calls.append(path)
                if defect == '429':
                    return 429, {'Retry-After': '600', 'Content-Length': '0'}, b''
                body = b'{"private-http-marker":' if defect == 'malformed' else None
                reply = self.page(path, base, content_type='text/html' if defect == 'mime' else 'application/json',
                                  body=body)
                if defect == 'truncated':
                    reply[1]['Content-Length'] = str(int(reply[1]['Content-Length']) + 20)
                return reply

            with self.subTest(defect=defect), self.authority() as (pub, _, _), metadata_site(respond) as base:
                with self.assertRaises((RefreshError, ProviderError)) as error:
                    scheduled(pub, self.right_now, max_requests=4, origin=base, local_http=True)
                self.assertNotIn('private-http-marker', str(error.exception))
                self.assertEqual(calls, [self.first])
                self.assertEqual(pub.ledger['requests'][-1]['outcome'], 'throttled' if defect == '429' else 'failed')
                self.assertEqual(pub.ledger['backoff_until_utc'], self.right_now + (600 if defect == '429' else 300))

    def test_worker_deadline_is_classified_separately_from_failure_to_start_the_worker(self):
        requested = threading.Event()
        release = threading.Event()

        def respond(_):
            requested.set()
            release.wait()
            return None

        transport = catalog_refresh.CatalogHTTPTransport()
        with metadata_site(respond) as base:
            try:
                # Shorten only this test's parent process deadline; the actual
                # child still runs its normal transport and is reaped on expiry.
                with patch.object(catalog_refresh, 'HTTP_DEADLINE_SECONDS', 2), \
                        self.assertRaisesRegex(RefreshError, 'catalog HTTP worker deadline exceeded'):
                    transport.get(base + self.first)
                self.assertTrue(requested.is_set())
            finally:
                release.set()
            with patch.object(catalog_refresh.subprocess, 'run', side_effect=OSError('private worker path')), \
                    self.assertRaisesRegex(RefreshError, 'catalog HTTP worker could not start') as error:
                transport.get(base + self.first)
            self.assertNotIn('private worker path', str(error.exception))
            malformed = CompletedProcess([], 0, b'["unavailable","private worker text"]', b'')
            with patch.object(catalog_refresh.subprocess, 'run', return_value=malformed), \
                    self.assertRaisesRegex(RefreshError, 'invalid catalog HTTP worker response') as error:
                transport.get(base + self.first)
            self.assertNotIsInstance(error.exception, catalog_refresh.CatalogHTTPUnavailable)
            self.assertNotIn('private worker text', str(error.exception))

    def test_tls_eof_is_retryable_while_certificate_and_protocol_errors_are_hard(self):
        for failure, expected_kind, expected_error in (
            (SSLEOFError('private TLS EOF'), 'unavailable', catalog_refresh.CatalogHTTPUnavailable),
            (SSLCertVerificationError('private certificate'), 'refused', RefreshError),
            (SSLError('private TLS protocol'), 'refused', RefreshError),
        ):
            for wrapped in (False, True):
                with self.subTest(failure=type(failure).__name__, wrapped=wrapped):
                    opener = Mock()
                    opener.open.side_effect = URLError(failure) if wrapped else failure
                    with patch.object(catalog_refresh, 'build_opener', return_value=opener):
                        message = catalog_refresh._catalog_http_worker('https://example.invalid/catalog', None)
                    self.assertEqual(message[0], expected_kind)
                    self.assertNotIn('private', message[1])
                    worker = CompletedProcess([], 0, catalog_refresh.json.dumps(message).encode(), b'')
                    with patch.object(catalog_refresh.subprocess, 'run', return_value=worker), \
                            self.assertRaises(expected_error) as error:
                        catalog_refresh.CatalogHTTPTransport().get('https://example.invalid/catalog')
                    self.assertEqual(isinstance(error.exception, catalog_refresh.CatalogHTTPUnavailable),
                                     expected_kind == 'unavailable')

    def test_retry_cannot_spend_space_reserved_for_the_primary_schedule(self):
        calls = []

        def respond(path):
            calls.append(path)
            return None

        with self.authority() as (pub, _, _), metadata_site(respond) as base:
            # Current allowance is 15; the default primary traversal keeps
            # two slots. The failed catalog GET uses the last optional slot.
            for _ in range(11):
                token = pub.reserve(pub.head, NOW, purpose='version', trigger='extra')
                pub.finish_request(pub.head, token, NOW, 'success')
            with self.assertRaisesRegex(RefreshError, 'catalog HTTP connection interrupted'):
                scheduled(pub, self.right_now, max_requests=4, origin=base, local_http=True)
            self.assertEqual(calls, [self.first])
            self.assertEqual(len(pub.ledger['requests']), 13)
            self.assertEqual(pub.ledger['requests'][-1]['outcome'], 'failed')
            self.assertEqual(pub.ledger['backoff_until_utc'], self.right_now + 300)
