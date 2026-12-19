"""Serialized Pages delivery. Git is authority; HTTPS is an exact observation.

The workflow owns the whole writer/deployment lock. Pages has no conditional
write/idempotency contract. An armed intent is never automatically POSTed twice.
Unknown async finality blocks all later work, even if its feed is already visible.
"""
import ast
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FuturesTimeout
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
import os
import time
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .provider import bounded_json
from .publisher import (Conflict, LiveRevision, MAX_ARTIFACT_BYTES, STATE_REF,
                        MAX_ARTIFACT_FILES, Publisher, StateError, _canonical,
                        _digest, _path, _sha, validate_snapshot_artifact)

JOURNAL = 'cloud.json'
FINAL = {'succeed', 'deployment_failed', 'deployment_perms_error',
         'deployment_content_failed', 'deployment_cancelled'}
# A replacement contains at most two individually bounded closures.  This also
# covers old snapshots: retained_files validates any derived sidecars against
# the same per-artifact limit before excluding the previous mutable roots.
MAX_DELIVERY_FILES = 2 * MAX_ARTIFACT_FILES
MAX_DELIVERY_BYTES = 2 * MAX_ARTIFACT_BYTES
READBACK_DEADLINE_SECONDS = 120


class CloudError(StateError):
    """An exact observation or async finality could not be established."""


class HTTPUnavailable(CloudError):
    """Transport timed out or disconnected without a usable response."""


class PrePostFailure(CloudError):
    """The deploy owner failed before asking Pages to create a deployment."""


PREPOST_MESSAGE = 'deployment stopped before Pages POST'
# The old CLI/deploy pair did not mark that boundary. Recognize its exact
# reviewed source for the outstanding origin and its typed Site diagnostics.
PREPOST_UNMARKED_SOURCE = {
    'main': '900c7f7d1aa6dc41f733de469c98c756b02ccba63ed067bb3e11439228ec10be',
    'deploy': '8f5e739f1daebd851e3b2d268197599a4bd3ead3838a6ca84ce275887d209354',
}
# Either all of the current readback functions or one exact prior group must
# match. Publishing a new reader must not strand an already armed deployment.
PREPOST_PRIOR_READBACK = (
    {
        '_http_direct': '2cf2f7bba3fed447906c8fc52b5b24ca8899ca75b617cc5ce46e2e24c2901561',
        'request': '11f9c93650eef15131fa5498eda87147cb865af454707a8d51c0aff69474e372',
        'get': 'c336391c78ffa046e09c622a906447a53b76776068adc3362418a1c1dde23357',
        '_get_before': 'eb8256e783c2396f6b54f2a545d7b6b07bd83e9551e05c032d8aa83297bc71ed',
    },
    {
        '_http_direct': '5ee81f0c516adc0b51a0efd5bf2a6daeeb4f5af4b624fd5bfb14b39340fe5df7',
        'request': 'd68e89ff7085eb2e2ed1b8671558f64d4c92aef3871d6cdd08cb588edc87c9e0',
        'get': 'aa44b642b29eab851c7a966d839b974b1b50ba32924bcb70051b2998105d8156',
        '_get_before': '92748f3e5d83ce7455e6562671d8f0a895b6a59e49907c7987975b90374eaae2',
    },
)


class DeploymentNotFound(CloudError):
    """Missing Pages status is uncertain without a separate trusted witness."""


class DeploymentStatusEmpty(CloudError):
    """Every bounded Pages poll was empty; a separate trusted witness is needed."""


def _prepost_readback_witness(message):
    """Recognize the exact diagnostics emitted by the bound Site.observe."""
    reasons = {
        'live feed unavailable; retain active/pending': 'root',
        'live immutable file missing, mixed or corrupt': 'closure',
        'live feed changed during exact closure observation': 'after-closure',
    }
    reason, delimiter, raw = message.partition('; readback=')
    if not delimiter or reason not in reasons:
        return False
    data = bounded_json(raw.encode('utf-8'))
    if type(data) is not dict or set(data) != {'path', 'kind', 'phase', 'status', 'expected', 'actual'}:
        return False
    path, phase, status = data['path'], data['phase'], data['status']
    _path(path)
    if (phase != reasons[reason] or type(status) is not int or not 200 <= status <= 599
            or data['kind'] != ('mutable-root' if path in ('feed.json', 'feed.json.txt', 'watch.json')
                               else 'immutable-file')
            or (path == 'feed.json') != (phase != 'closure')):
        return False

    def file_metadata(value):
        return (type(value) is dict and set(value) == {'bytes', 'sha256'}
                and type(value['bytes']) is int and 0 <= value['bytes'] <= MAX_ARTIFACT_BYTES
                and type(value['sha256']) is str and re.fullmatch(r'[0-9a-f]{64}', value['sha256']))

    expected, actual = data['expected'], data['actual']
    if not file_metadata(actual):
        return False
    if phase == 'root':
        return expected is None and status != 200
    return bool(file_metadata(expected) and (status != 200 or actual != expected))


def endpoint(url, *, local_http=False, base=False):
    p = urlsplit(url)
    if (p.username is not None or p.password is not None or p.fragment
            or (base and p.query) or not p.hostname):
        raise CloudError('invalid credential-free endpoint')
    if local_http:
        valid = p.scheme == 'http' and p.hostname == '127.0.0.1' and p.port is not None
    else:
        valid = p.scheme == 'https' and p.port in (None, 443)
    if not valid:
        raise CloudError('HTTPS endpoint required (loopback needs explicit test switch)')
    return url.rstrip('/')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _http_direct(document):
    """Worker only: credentials enter on stdin, never argv/logs or error text."""
    url, method, headers, body, limit = document
    opener = build_opener(ProxyHandler({}), NoRedirect())
    req = Request(url, data=None if body is None else base64.b64decode(body),
                  headers=headers, method=method)
    try:
        try:
            response = opener.open(req, timeout=10)
        except HTTPError as error:
            response = error
        with response:
            # Error bodies are never accepted documents or authority.
            if response.status >= 400:
                delays = response.headers.get_all('Retry-After', [])
                retry_after = delays[0] if len(delays) == 1 and len(delays[0]) <= 128 else None
                return [response.status, '', retry_after]
            if response.status >= 300:
                raise CloudError('redirect response refused')
            if response.headers.get('Content-Encoding', 'identity') != 'identity':
                raise CloudError('encoded response refused')
            if url.endswith('.txt') and response.headers.get_content_type() != 'text/plain':
                raise CloudError('native text transport response must be text/plain')
            length = response.headers.get('Content-Length')
            if length is not None and (not length.isascii() or not length.isdigit() or int(length) > limit):
                raise CloudError('response length exceeds exact bound')
            data = response.read(limit + 1)
            if len(data) > limit or length is not None and len(data) != int(length):
                raise CloudError('response truncated or exceeds bound')
            return [response.status, base64.b64encode(data).decode('ascii'), None]
    except (TimeoutError, ConnectionError):
        return [None, '', None]
    except URLError as error:
        if isinstance(error.reason, (TimeoutError, ConnectionError)):
            return [None, '', None]
        raise


class HTTP:
    """One attempt; killable20s total DNS/TLS/body deadline,10s socket timeout."""
    def request(self, method, url, *, headers=None, document=None, limit=MAX_ARTIFACT_BYTES,
                timeout=20, include_retry_after=False):
        fields = {'Accept': 'application/json', 'Accept-Encoding': 'identity',
                  'Cache-Control': 'no-cache', 'User-Agent': 'SpaceFox/1'}
        fields.update(headers or {})
        body = None if document is None else _canonical(document)
        if body is not None:
            fields['Content-Type'] = 'application/json'
        code = ('import json,sys; from tools.spacefox.cloud import _http_direct; '
                'print(json.dumps(_http_direct(json.load(sys.stdin))))')
        try:
            result = subprocess.run([sys.executable, '-B', '-c', code],
                                    input=_canonical([url, method, fields, None if body is None
                                                      else base64.b64encode(body).decode('ascii'), limit]),
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    cwd=Path(__file__).resolve().parents[2], timeout=min(20, timeout))
            if result.returncode or len(result.stdout) > 2 * limit + 1024:
                raise CloudError('bounded HTTP worker failed; remote outcome may be unknown')
            status, encoded, retry_after = json.loads(result.stdout)
            if status is None and encoded == '' and retry_after is None:
                raise HTTPUnavailable('HTTP deadline/transport failed; remote outcome may be unknown')
            data = base64.b64decode(encoded, validate=True)
            if (type(status) is not int or len(data) > limit or
                    retry_after is not None and (type(retry_after) is not str or len(retry_after) > 128)):
                raise ValueError('worker envelope')
            return (status, data, retry_after) if include_retry_after else (status, data)
        except HTTPUnavailable:
            raise
        except subprocess.TimeoutExpired as error:
            raise HTTPUnavailable('HTTP deadline/transport failed; remote outcome may be unknown') from error
        except (OSError, subprocess.SubprocessError, ValueError, TypeError) as error:
            raise CloudError('HTTP deadline/transport failed; remote outcome may be unknown') from error


class Pages:
    def __init__(self, repository, token, *, api='https://api.github.com', local_http=False, http=None):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository):
            raise CloudError('explicit owner/repository required')
        self.api = endpoint(api, local_http=local_http, base=True)
        if not local_http and self.api != 'https://api.github.com':
            raise CloudError('only github.com API is qualified by this adapter')
        self.repository, self.token, self.http = repository, token, http or HTTP()

    def repo_call(self, method, suffix, document=None):
        status, raw = self.http.request(method, self.api + '/repos/' + self.repository + suffix,
                                       headers={'Authorization': 'Bearer ' + self.token,
                                                'X-GitHub-Api-Version': '2026-03-10'},
                                       document=document, limit=65536)
        if status == 404:
            return None
        if status not in (200, 201, 204):
            raise CloudError(f'Pages HTTP{status}; deployment intent retained')
        return {} if not raw else bounded_json(raw)

    def call(self, method, suffix, document=None):
        return self.repo_call(method, '/pages' + suffix, document)

    def status(self, version):
        _digest(version, git=True)
        result = self.call('GET', '/deployments/' + version)
        if result is None:
            raise DeploymentNotFound('Pages status404 is uncertain, never permission to rePOST')
        if type(result) is not dict or type(result.get('status')) is not str:
            raise CloudError('Pages status is unknown')
        return result['status']

    def wait(self, version, *, polls=6, delay=5):
        if type(polls) is not int or not 1 <= polls <= 60 or not 0 <= delay <= 10:
            raise CloudError('bounded deployment polling required')
        empty_only = True
        for n in range(polls):
            try:
                status = self.status(version)
            except DeploymentNotFound as error:
                if not empty_only:
                    raise CloudError('Pages status disappeared after a nonempty observation') from error
                raise
            if status in FINAL:
                return status
            if status:
                empty_only = False
            if n + 1 < polls:
                time.sleep(delay)
        if empty_only:
            raise DeploymentStatusEmpty('Pages status empty throughout bounded polling; intent retained')
        raise CloudError('deployment finality unknown after bounded polling')

    def create(self, intent, id_token):
        result = self.call('POST', '/deployments', {
            'artifact_id': intent['artifactId'], 'pages_build_version': intent['buildVersion'],
            'oidc_token': id_token})
        if result is None:
            raise CloudError('Pages POST404; intent remains uncertain')
        # The persisted unique version, rather than a response-only ID, is the
        # recovery discriminator. Its remote acceptance still needs qualification.
        return result

    def cancel(self, version):
        _digest(version, git=True)
        self.call('POST', '/deployments/' + version + '/cancel')
        # A successful cancel response is only a request, not finality.
        return self.wait(version)

    def _source_text(self, name, revision):
        _digest(revision, git=True)
        status, raw = self.http.request('GET', self.api + '/repos/' + self.repository + '/contents/' + quote(name, safe='/') + '?ref=' + revision,
                                        headers={'Authorization': 'Bearer ' + self.token,
                                                 'X-GitHub-Api-Version': '2026-03-10'}, limit=196608)
        if status != 200:
            return None
        item = bounded_json(raw)
        if type(item) is not dict or item.get('encoding') != 'base64' or type(item.get('content')) is not str:
            return None
        data = base64.b64decode(''.join(item['content'].split()), validate=True)
        if type(item.get('size')) is not int or item['size'] != len(data) or len(data) > 131072:
            return None
        return data.decode('utf-8')

    def _job_log(self, intent, job):
        # gh follows GitHub's signed log redirect without exposing it in output.
        # Files plus a deadline bound collection even if a child retains stdout.
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            def limit_output():
                resource.setrlimit(resource.RLIMIT_FSIZE, (1048577, 1048577))
            result = subprocess.run(['gh', 'run', 'view', str(intent['runId']), '-R', self.repository,
                                     '--job', str(job['id']), '--log'], stdout=out, stderr=err,
                                    timeout=30, preexec_fn=limit_output)
            if result.returncode:
                return None
            out.seek(0);raw = out.read(1048577)
            return None if len(raw) > 1048576 else raw.decode('utf-8')

    def _stale_prepost(self, intent, job):
        # A failed step alone proves nothing. Accept this exact error only if
        # the originating source has the same pre-POST control-flow functions
        # as the current implementation; all uncertainty remains armed.
        if type(job.get('id')) is not int or job.get('conclusion') != 'failure':
            return False
        try:
            log = self._job_log(intent, job)
            message = 'cloud-feed: queued source code is stale before work permission'
            if type(log) is not str:
                return False
            step = next(step for step in job['steps'] if step.get('name') ==
                        'POST once, then bound async polling and cancellation finality')
            start = datetime.fromisoformat(step['started_at'].replace('Z', '+00:00'))
            end = datetime.fromisoformat(step['completed_at'].replace('Z', '+00:00'))
            def in_step(line, suffix):
                if not line.endswith(suffix):
                    return False
                match = re.search(r'\b(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z) ', line)
                if match is None:
                    return False
                when = datetime.fromisoformat(match.group(1).replace('Z', '+00:00'))
                return start <= when < end + timedelta(seconds=1)
            lines = log.splitlines()
            # Only the bound pre-POST call can produce these Site diagnostics.
            # HTTP errors shared with the Pages POST/poll path are ambiguous.
            site_messages = {'complete closure observation deadline exceeded',
                             'live feed is neither exact durable active nor pending',
                             'prePOST live is not exact active'}
            marker = 'cloud-feed: '
            candidates = [(i, line.partition(marker)[2]) for i, line in enumerate(lines)
                          if marker in line and in_step(line, line[line.index(marker):])]
            matches = [(i, candidate) for i, candidate in candidates
                       if candidate == PREPOST_MESSAGE or marker + candidate == message
                       or candidate in site_messages or _prepost_readback_witness(candidate)]
            exits = [i for i, line in enumerate(lines)
                     if in_step(line, '##[error]Process completed with exit code 2.')]
            if len(matches) != 1 or len(exits) != 1 or matches[0][0] >= exits[0]:
                return False
            root = Path(__file__).resolve().parents[2]
            # The same Python error can follow an earlier successful invocation
            # in a changed step script. Bind the originating workflow too: the
            # reviewed deploy step invokes this CLI exactly once with deploy.
            workflow = '.github/workflows/update-feed.yml'
            if self._source_text(workflow, intent['source']) != (root / workflow).read_text():
                return False
            functions = {
                'tools/cloud_feed.py': ((None, 'main'),),
                'tools/spacefox/cloud.py': ((None, 'deploy'), (None, '_http_direct'),
                    (None, '_readback_error'), ('Site', '__init__'), ('Site', 'observe'),
                    ('Site', 'get'), ('Site', '_get_before'),
                    ('Pages', 'create'), ('Pages', 'wait'), ('Pages', 'cancel'),
                    ('Pages', 'status'), ('Pages', 'call'), ('Pages', 'repo_call'), ('HTTP', 'request')),
                'tools/spacefox/publisher.py': (('Publisher', '_context'),),
            }
            pinned_source = set()
            current_source = set()
            readback = PREPOST_PRIOR_READBACK[0].keys()
            prior_readback = [set() for _ in PREPOST_PRIOR_READBACK]
            current_readback = set()
            for name, entries in functions.items():
                historical = self._source_text(name, intent['source'])
                if type(historical) is not str:
                    return False
                old, current = ast.parse(historical), ast.parse((root / name).read_text())
                for owner, function in entries:
                    def function_node(tree):
                        scope = tree if owner is None else next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == owner)
                        return next(node for node in scope.body if isinstance(node, ast.FunctionDef) and node.name == function)
                    original = function_node(old)
                    exact = ast.dump(original, include_attributes=False) == ast.dump(function_node(current), include_attributes=False)
                    if owner is None and function in PREPOST_UNMARKED_SOURCE:
                        if exact:
                            current_source.add(function)
                        elif _sha(ast.get_source_segment(historical, original).encode('utf-8')) == PREPOST_UNMARKED_SOURCE[function]:
                            pinned_source.add(function)
                    elif function in readback:
                        if exact:
                            current_readback.add(function)
                        digest = _sha(ast.get_source_segment(historical, original).encode('utf-8'))
                        for group, matched in zip(PREPOST_PRIOR_READBACK, prior_readback):
                            if digest == group[function]:
                                matched.add(function)
                    elif not exact:
                        return False
            required = PREPOST_UNMARKED_SOURCE.keys()
            return ((current_readback == readback or readback in prior_readback) and
                    (current_source == required or
                     (pinned_source == required and matches[0][1] != PREPOST_MESSAGE)))
        except (OSError, ValueError, TypeError, KeyError, UnicodeError, SyntaxError, StopIteration,
                subprocess.SubprocessError, CloudError):
            return False

    def never_started(self, intent):
        """Positive skipped-job/step evidence from the completed run attempt.

        Missing jobs/steps, cancellation, uncorroborated logs or a404 alone prove nothing. A
        re-run receives another attempt identity and cannot execute this intent.
        Actual GitHub record behavior still requires remote qualification.
        """
        prefix = f'/actions/runs/{intent["runId"]}/attempts/{intent["runAttempt"]}'
        run = self.repo_call('GET', prefix)
        if (type(run) is not dict or type(run.get('id')) is not int
                or run['id'] != intent['runId'] or type(run.get('run_attempt')) is not int
                or run['run_attempt'] != intent['runAttempt']
                or run.get('head_sha') != intent['source'] or run.get('head_branch') != 'main'
                or run.get('status') != 'completed'
                or run.get('event') not in ('push', 'schedule', 'workflow_dispatch')
                or run.get('path') not in ('.github/workflows/update-feed.yml',
                                          '.github/workflows/update-feed.yml@main',
                                          '.github/workflows/update-feed.yml@refs/heads/main')
                or type(run.get('repository')) is not dict
                or run['repository'].get('full_name') != intent['repository']):
            return False
        result = self.repo_call('GET', prefix + '/jobs?per_page=100')
        if (type(result) is not dict or type(result.get('jobs')) is not list
                or type(result.get('total_count')) is not int
                or not 1 <= result['total_count'] <= 100
                or len(result['jobs']) != result['total_count']
                or any(type(job) is not dict for job in result['jobs'])):
            return False
        jobs = [job for job in result['jobs'] if job.get('name') == 'deploy']
        if len(jobs) != 1:
            return False
        job = jobs[0]
        if (type(job.get('run_id')) is not int or job['run_id'] != intent['runId']
                or job.get('head_sha') != intent['source'] or job.get('status') != 'completed'
                or type(job.get('steps')) is not list
                or any(type(step) is not dict for step in job['steps'])):
            return False
        if job.get('conclusion') == 'skipped' and not job['steps']:
            return True
        steps = [step for step in job['steps'] if step.get('name') ==
                 'POST once, then bound async polling and cancellation finality']
        if len(steps) != 1 or steps[0].get('status') != 'completed':
            return False
        if steps[0].get('conclusion') == 'skipped':
            return True
        return steps[0].get('conclusion') == 'failure' and self._stale_prepost(intent, job)


def snapshot_files(store, state, generation):
    doc = store._ledger_at(state)
    snapshot = next((s for s in (doc['active'], doc['pending'])
                     if s is not None and s['generation'] == generation), None)
    if snapshot is None:
        raise CloudError('delivery origin is not a durable snapshot')
    files = {path: store._blob(state, f'artifacts/{generation}/{path}', MAX_ARTIFACT_BYTES)
             for path in snapshot['files']}
    for path, raw in files.items():
        if snapshot['files'][path] != {'sha256': _sha(raw), 'bytes': len(raw)}:
            raise CloudError('durable snapshot file is corrupt')
    validate_snapshot(snapshot, files, refresh_policy=doc['refresh_policy'], instance=doc['instance_id'],
                      selection_validated_utc=doc.get('selection_validated_utc'),
                      require_selection_epoch=snapshot is doc['pending'])
    return snapshot, files


def validate_snapshot(snapshot, files, *, refresh_policy, instance=None, selection_validated_utc=None, require_selection_epoch=False):
    """Validate the durable current-format snapshot."""
    try:
        if validate_snapshot_artifact(snapshot, files, refresh_policy=refresh_policy, instance=instance, selection_validated_utc=selection_validated_utc,
                                      require_selection_epoch=require_selection_epoch) is None:
            raise StateError('cloud delivery requires a supported product feed')
    except (ValueError, KeyError, TypeError) as error:
        raise CloudError('invalid complete durable product closure') from error


def journal(pub):
    head, doc = pub.store.load()
    if head != pub.head:
        raise Conflict('cloud journal read has stale state')
    exists = pub.store._git('cat-file', '-e', f'{head}:{JOURNAL}', check=False).returncode == 0
    if not exists:
        return None
    value = bounded_json(pub.store._blob(head, JOURNAL, MAX_ARTIFACT_BYTES))
    if (type(value) is not dict or set(value) != {'schemaVersion', 'intent', 'status', 'files'}
            or type(value['schemaVersion']) is not int or value['schemaVersion'] != 1
            or value['status'] not in FINAL | {'armed', 'not_started'}):
        raise CloudError('unsupported durable deployment journal')
    i = value['intent']
    if type(i) is not dict or set(i) != {'buildVersion', 'state', 'generation', 'artifactRevision',
                                       'source', 'sourceRef', 'repository', 'runId', 'runAttempt', 'artifactId'}:
        raise CloudError('malformed deployment identity')
    for key in ('buildVersion', 'state', 'source'):
        _digest(i[key], git=True)
    _digest(i['artifactRevision'])
    for key in ('generation', 'runId', 'runAttempt', 'artifactId'):
        if type(i[key]) is not int or i[key] <= 0:
            raise CloudError('positive exact intent identity required')
    if i['sourceRef'] != pub.store.source_ref:
        raise CloudError('journal source namespace mismatch')
    origin, _ = snapshot_files(pub.store, i['state'], i['generation'])
    if origin['artifact_revision'] != i['artifactRevision']:
        raise CloudError('journal candidate binding mismatch')
    if not any(s is not None and s['artifact_revision'] == i['artifactRevision']
               for s in (doc['active'], doc['pending'])):
        raise CloudError('journal attempt is neither active nor pending')
    delivery_files(pub, value['files'])
    return value


SCHEDULING_WITNESS = 'scheduling-witness.json'


def write_scheduling_witness(pub, day, catalog_source_digest):
    """Bind a scheduling-only date after pending or reconciled active admission."""
    from datetime import date
    from .native_motion import validate_feed
    doc = pub._context(pub.head)
    snap = doc['pending'] if doc['pending'] is not None else doc['active']
    if (snap is None or snap['code_revision'] != pub.running_code
            or doc['pending'] is None and not pub._reconciled):
        raise CloudError('projection witness requires admitted pending or reconciled active')
    if type(day) is not str or date.fromisoformat(day).isoformat() != day:
        raise CloudError('projection witness requires an exact UTC date')
    _digest(catalog_source_digest)
    raw = pub.store._blob(pub.head, f'artifacts/{snap["generation"]}/feed.json', 8192)
    feed = validate_feed(raw)
    if feed['catalogSourceDigest'] != catalog_source_digest:
        raise CloudError('projection witness catalog identity mismatch')
    value = {'schemaVersion': 1, 'date': day, 'source': pub.running_code,
             'instance': doc['instance_id'], 'generation': snap['generation'],
             'artifactRevision': snap['artifact_revision'], 'catalogSourceDigest': catalog_source_digest}
    head = pub.head
    encoded = _canonical(value)
    if pub.store._git('cat-file', '-e', f'{head}:{SCHEDULING_WITNESS}', check=False).returncode == 0:
        try:
            if pub.store._blob(head, SCHEDULING_WITNESS, 4096) == encoded:
                return pub
        except StateError:
            pass  # A malformed old scheduling hint is replaced after full admission.
    files = pub.store._files(head, doc)
    files[SCHEDULING_WITNESS] = encoded
    commit = pub.store._commit(doc, head, files)
    result = pub.store._git('push', f'--force-with-lease={STATE_REF}:{head}',
                            pub.store.remote, f'{commit}:{STATE_REF}', check=False)
    if result.returncode:
        raise Conflict('projection witness CAS failed')
    return Publisher(pub.store, pub.running_code, token_source=pub._token_source)


def retained_files(snapshot, files, *, text_transport):
    """Protected same-format closure only; derive missing copies from pinned bytes.

    A pre-sidecar accepted snapshot remains immutable. The delivery journal pins
    each extra HTTP name to the same authenticated raw content hash and size.
    Old in-flight journals keep their original exact manifest unchanged.
    """
    if text_transport:
        from .native_motion import with_text_transport
        files = with_text_transport(files)
    return {path: {'sha256': _sha(raw), 'bytes': len(raw)}
            for path, raw in files.items() if path not in ('feed.json', 'feed.json.txt', 'watch.json')}


def preflight_delivery(pub, current_files):
    """Reject an impossible complete replacement before saving a candidate."""
    if not 1 <= len(current_files) <= MAX_ARTIFACT_FILES or sum(map(len, current_files.values())) > MAX_ARTIFACT_BYTES:
        raise CloudError('current delivery snapshot exceeds file or byte bound')
    manifest = {}
    active = pub.ledger['active']
    if active is not None:
        _, prior = snapshot_files(pub.store, pub.head, active['generation'])
        manifest.update(retained_files(active, prior, text_transport='feed.json.txt' in current_files))
    manifest.update({path: {'sha256': _sha(raw), 'bytes': len(raw)}
                     for path, raw in current_files.items()})
    if not 1 <= len(manifest) <= MAX_DELIVERY_FILES:
        raise CloudError('complete delivery exceeds file bound')
    if sum(meta['bytes'] for meta in manifest.values()) > MAX_DELIVERY_BYTES:
        raise CloudError(f'complete current and retained delivery exceeds {MAX_DELIVERY_BYTES} bytes')


def delivery_files(pub, manifest):
    if type(manifest) is not dict or not 1 <= len(manifest) <= MAX_DELIVERY_FILES:
        raise CloudError('complete delivery exceeds file bound')
    for path, meta in manifest.items():
        _path(path)
        if (type(meta) is not dict or set(meta) != {'state', 'generation', 'sha256', 'bytes', 'role'}
                or type(meta['bytes']) is not int or not 0 <= meta['bytes'] <= MAX_ARTIFACT_BYTES
                or type(meta['generation']) is not int or meta['generation'] <= 0
                or meta['role'] not in ('current', 'previous')):
            raise CloudError('invalid durable delivery entry')
        _digest(meta['state'], git=True)
        _digest(meta['sha256'])
    if sum(meta['bytes'] for meta in manifest.values()) > MAX_DELIVERY_BYTES:
        raise CloudError(f'complete current and retained delivery exceeds {MAX_DELIVERY_BYTES} bytes')

    result, cache = {}, {}
    for path, meta in manifest.items():
        key = (meta['state'], meta['generation'])
        if key not in cache:
            cache[key] = snapshot_files(pub.store, *key)[1]
        raw = cache[key].get(path)
        if raw is None and meta['role'] == 'previous' and path.endswith('.txt'):
            from .native_motion import native_transport_paths
            logical = path[:-4]
            if logical != 'feed.json' and logical in native_transport_paths(cache[key]):
                raw = cache[key][logical]
        if raw is None or {'sha256': _sha(raw), 'bytes': len(raw)} != {k: meta[k] for k in ('sha256', 'bytes')}:
            raise CloudError('delivery bytes disagree with authenticated Git')
        result[path] = raw
    # Derive completeness from the authenticated origin ledger, not a caller's
    # expected-file list. The origin survives promotion/code adoption in Git.
    current_origins={(m['state'],m['generation']) for m in manifest.values() if m['role']=='current'}
    if len(current_origins)!=1:
        raise CloudError('one exact current delivery origin required')
    state,generation=next(iter(current_origins))
    origin=pub.store._ledger_at(state)
    current=next((s for s in (origin['active'],origin['pending']) if s is not None and s['generation']==generation),None)
    if current is None or not any(s is not None and s['artifact_revision']==current['artifact_revision']
                                  for s in (pub.ledger['active'],pub.ledger['pending'])):
        raise CloudError('current delivery is neither active nor pending')
    required={}
    if current is origin['pending'] and origin['active'] is not None:
        prior=origin['active']
        _, prior_files = snapshot_files(pub.store, state, prior['generation'])
        for path,meta in retained_files(prior, prior_files, text_transport='feed.json.txt' in current['files']).items():
            required[path]=dict(meta,state=state,generation=prior['generation'],role='previous')
    for path,meta in current['files'].items():
        required[path]=dict(meta,state=state,generation=generation,role='current')
    if manifest!=required:
        raise CloudError('delivery index is not the exact current/prior immutable union')
    return result


def delivery(pub):
    snap = pub.ledger['pending']
    if snap is None:
        raise CloudError('pending candidate required')
    manifest = {}
    # Carry all current active immutable files in the complete replacement. This
    # preserves one same-format generation for readers during replacement.
    active = pub.ledger['active']
    if active is not None:
        _, prior_files = snapshot_files(pub.store, pub.head, active['generation'])
        for path, meta in retained_files(active, prior_files, text_transport='feed.json.txt' in snap['files']).items():
            manifest[path] = dict(meta, state=pub.head, generation=active['generation'], role='previous')
    for path, meta in snap['files'].items():
        manifest[path] = dict(meta, state=pub.head, generation=snap['generation'], role='current')
    delivery_files(pub, manifest)
    return manifest


def _readback_error(message, path, expected, status, actual, *, phase='closure'):
    # Paths have already passed the durable 240-byte path bound. Emit only
    # fixed metadata and digests, never URLs, credentials or response bodies.
    context = {
        'path': path,
        'kind': 'mutable-root' if path in ('feed.json', 'feed.json.txt', 'watch.json') else 'immutable-file',
        'phase': phase, 'status': status,
        'expected': None if expected is None else {'bytes': len(expected), 'sha256': _sha(expected)},
        'actual': {'bytes': len(actual), 'sha256': _sha(actual)},
    }
    return CloudError(message + '; readback=' + _canonical(context).decode('utf-8').strip())


class Site:
    def __init__(self, base, *, local_http=False, http=None):
        self.base = endpoint(base, local_http=local_http, base=True)
        self.http = http or HTTP()

    def get(self, path, limit):
        return self._get_before(path, limit, time.monotonic() + 20)

    def _get_before(self, path, limit, deadline):
        def delay_for(value, default):
            if value is not None:
                value = value.strip()
                if value.isascii() and value.isdigit():
                    return int(value)
                try:
                    date = parsedate_to_datetime(value)
                    if date.tzinfo is None:
                        date = date.replace(tzinfo=timezone.utc)
                    return max(0, date.timestamp() - time.time())
                except (ValueError, TypeError, OverflowError, OSError):
                    pass
            return default

        def empty_retries():
            yield canonical_url
            # Pages caches have served empty HTTP 200 entities for the same
            # file that another cache key serves intact. Escape one unreserved
            # character at a time while keeping the file and origin identical.
            # Preserve the literal .txt suffix used by the worker's MIME gate.
            start = path.rfind('/') + 1
            for index, char in enumerate(path[start:].removesuffix('.txt'), start):
                if char.isascii() and char.isalnum():
                    yield (self.base + '/' + quote(path[:index], safe='/') +
                           f'%{ord(char):02X}' + quote(path[index + 1:], safe='/'))

        _path(path)
        canonical_url = self.base + '/' + quote(path, safe='/')
        url = canonical_url
        alternatives = empty_retries()
        saw_empty = False
        attempt = 0
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise CloudError('complete closure observation deadline exceeded')
            failure = None
            retry_after = None
            try:
                if isinstance(self.http, HTTP):
                    status, raw, retry_after = self.http.request('GET', url, limit=limit,
                                                                 timeout=remaining, include_retry_after=True)
                else:
                    status, raw = self.http.request('GET', url, limit=limit)
            except HTTPUnavailable as error:
                failure = error
            except CloudError as error:
                if time.monotonic() >= deadline:
                    raise CloudError('complete closure observation deadline exceeded') from error
                raise
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise CloudError('complete closure observation deadline exceeded') from failure
            if failure is None and status not in (429, 502, 503, 504):
                if status == 200 and not raw and limit > 0:
                    saw_empty = True
                    alternate = next(alternatives, None)
                    if alternate is not None:
                        url = alternate
                        continue
                if saw_empty and status == 404:
                    # An empty success cannot become proof of an empty site.
                    return 200, b''
                return status, raw
            delay = delay_for(retry_after, 1 << attempt)
            if attempt == 2 or delay >= remaining:
                if failure is not None:
                    raise failure
                return status, raw
            time.sleep(delay)
            attempt += 1

    def observe(self, pub, full_manifest=None):
        deadline = time.monotonic() + READBACK_DEADLINE_SECONDS
        status, feed = self._get_before('feed.json', 8192, deadline)
        if status == 404 and pub.ledger['active'] is None:
            return None
        if status != 200:
            raise _readback_error('live feed unavailable; retain active/pending',
                                  'feed.json', None, status, feed, phase='root')
        for role in ('pending', 'active'):
            snap = pub.ledger[role]
            if snap is None:
                continue
            _, files = snapshot_files(pub.store, pub.head, snap['generation'])
            if feed != files['feed.json']:
                continue
            expected = files if full_manifest is None else delivery_files(pub, full_manifest)
            if expected['feed.json'] != feed:
                # A terminal failed attempt may leave the exact active root
                # visible. Choose that fallback using THIS observed feed, never
                # a preliminary HTTP read that can race a CDN root switch.
                if role != 'active':
                    raise CloudError('live feed disagrees with intended complete delivery')
                expected = files
            # Each HTTP child already has a 20-second total deadline. Bound
            # both concurrency and the complete closure, and wait for every
            # in-flight child to be reaped even when a result fails.
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures = {pool.submit(self._get_before, path, len(raw), deadline): (path, raw)
                           for path, raw in expected.items() if path != 'feed.json'}
                try:
                    for future in as_completed(futures, timeout=max(0, deadline - time.monotonic())):
                        path, raw = futures[future]
                        code, actual = future.result()
                        if code != 200 or actual != raw:
                            raise _readback_error('live immutable file missing, mixed or corrupt',
                                                  path, raw, code, actual)
                except FuturesTimeout as error:
                    raise CloudError('complete closure observation deadline exceeded') from error
                finally:
                    for future in futures:
                        future.cancel()
            code, actual = self._get_before('feed.json', 8192, deadline)
            if (code, actual) != (200, feed):
                raise _readback_error('live feed changed during exact closure observation',
                                      'feed.json', feed, code, actual, phase='after-closure')
            return LiveRevision(snap['generation'], snap['artifact_revision'])
        raise CloudError('live feed is neither exact durable active nor pending')


def recover(pub, site, pages):
    pub._context(pub.head)
    value = journal(pub)
    if value is not None and value['intent']['repository'] != pages.repository:
        raise CloudError('deployment repository namespace mismatch')
    if value is not None and value['status'] == 'armed':
        try:
            status = pages.wait(value['intent']['buildVersion'])
        except (DeploymentNotFound, DeploymentStatusEmpty):
            if not pages.never_started(value['intent']):
                raise
            status = 'not_started'
        pub, _ = pub.deployment_event('observed', intent=value['intent'], status=status)
        value = journal(pub)
    # Finality precedes promotion, including when HTTPS already shows pending.
    live = site.observe(pub, None if value is None else value['files'])
    pub.reconcile(live)
    return pub


def arm(pub, *, expected, repository, run_id, run_attempt, artifact_id, now):
    return pub.deployment_event('arm', expected=expected, repository=repository,
                                run_id=run_id, run_attempt=run_attempt,
                                artifact_id=artifact_id, now=now)


def deploy(pub, pages, site, *, expected, repository, run_id, run_attempt, id_token, polls=60):
    try:
        pub._context(expected)
        value = journal(pub)
        if value is None or value['status'] != 'armed':
            raise CloudError('exact persisted intent required before POST')
        intent = value['intent']
        if (intent['repository'], intent['source'], intent['runId'], intent['runAttempt']) != (
                repository, pub.running_code, run_id, run_attempt):
            raise CloudError('deployment belongs to a different source/run/attempt')
        live = site.observe(pub)
        active = pub.ledger['active']
        if live != (None if active is None else LiveRevision(active['generation'], active['artifact_revision'])):
            raise CloudError('prePOST live is not exact active')
        pub._context(expected)
    except Exception as error:
        message = str(error) if isinstance(error, StateError) else type(error).__name__
        raise PrePostFailure(message) from error
    pages.create(intent, id_token)  # Exactly one POST; no transport retry.
    try:
        return pages.wait(intent['buildVersion'], polls=polls)
    except CloudError:
        # If cancel/status cannot establish finality, keep the durable intent.
        pages.cancel(intent['buildVersion'])
        raise


def oidc_token(http=None):
    url = endpoint(os.environ.get('ACTIONS_ID_TOKEN_REQUEST_URL', ''))
    host = urlsplit(url).hostname
    if not host.endswith('.actions.githubusercontent.com'):
        raise CloudError('unrecognized Actions OIDC endpoint')
    status, raw = (http or HTTP()).request('GET', url, headers={
        'Authorization': 'Bearer ' + os.environ.get('ACTIONS_ID_TOKEN_REQUEST_TOKEN', '')}, limit=32768)
    value = bounded_json(raw)
    if status != 200 or type(value) is not dict or type(value.get('value')) is not str:
        raise CloudError('Actions OIDC unavailable')
    return value['value']


def git_credentials(token):
    """Git subprocess environment only, no credential-bearing URL/config on disk."""
    if token:
        os.environ['GIT_CONFIG_COUNT'] = '1'
        os.environ['GIT_CONFIG_KEY_0'] = 'http.https://github.com/.extraheader'
        os.environ['GIT_CONFIG_VALUE_0'] = 'AUTHORIZATION: basic ' + base64.b64encode(
            ('x-access-token:' + token).encode()).decode('ascii')
