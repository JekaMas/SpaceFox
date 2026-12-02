"""Own Python test children, their temporary files and recorded worker groups."""
from contextlib import contextmanager
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time


def run_child():
    """Record real subprocess groups without replacing their behavior."""
    script = sys.argv[1]
    sys.argv = ['-c', *sys.argv[2:]]
    tempfile.tempdir = os.environ['TMPDIR']
    original_popen = subprocess.Popen

    def recorded_popen(*args, **kwargs):
        child = original_popen(*args, **kwargs)
        try:
            try:
                group = os.getpgid(child.pid)
            except ProcessLookupError:
                group = child.pid if kwargs.get('start_new_session') else os.getpgrp()
            registry = Path(os.environ['SPACEFOX_TEST_CHILD_REGISTRY'])
            (registry / f'{child.pid}-{group}').touch()
        except BaseException:
            if kwargs.get('start_new_session'):
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            elif child.poll() is None:
                child.kill()
            child.wait()
            raise
        return child

    subprocess.Popen = recorded_popen
    exec(compile(script, '<owned-test-child>', 'exec'), {'__name__': '__main__'})


def _kill_groups(process, registry):
    groups = {process.pid}
    if registry.exists():
        groups.update(int(path.name.split('-')[1]) for path in registry.iterdir())
    for group in groups:
        try:
            os.killpg(group, signal.SIGKILL)
        except ProcessLookupError:
            pass


@contextmanager
def owned_python(script, arguments=(), *, directory, cwd=None, cleanup_timeout=5):
    """Keep abrupt exits and failed assertions inside a parent-owned namespace."""
    with tempfile.TemporaryDirectory(prefix='owned-child-', dir=directory) as folder:
        namespace = Path(folder)
        registry = namespace / 'worker-groups'
        registry.mkdir()
        environment = dict(os.environ, TMPDIR=folder, TMP=folder, TEMP=folder,
                           SPACEFOX_TEST_CHILD_REGISTRY=str(registry))
        command = [sys.executable, '-B', '-c',
                   'from tests.child_process_support import run_child; run_child()',
                   script, *map(str, arguments)]
        process = subprocess.Popen(command, cwd=cwd, env=environment,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, start_new_session=True)
        process.owned_directory = namespace
        failed = None
        try:
            yield process
        except BaseException as error:
            failed = error
            raise
        finally:
            try:
                if process.poll() is None:
                    process.send_signal(signal.SIGINT)
                    try:
                        process.communicate(timeout=cleanup_timeout)
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                # A child can exit before its workers. The saved groups still
                # belong to this invocation after the main PID has been reaped.
                _kill_groups(process, registry)
                if process.poll() is None:
                    process.kill()
                process.owned_stdout, process.owned_stderr = process.communicate(timeout=cleanup_timeout)
                if failed is not None and hasattr(failed, 'add_note'):
                    failed.add_note('Owned child stdout\n' + process.owned_stdout +
                                    '\nOwned child stderr\n' + process.owned_stderr)


def wait_for_file(process, path, *, timeout, expected=None):
    """Wait for nonempty expected readiness bytes or a bounded, observable failure."""
    deadline = time.monotonic() + timeout
    while True:
        code = process.poll()
        if code is not None:
            raise RuntimeError(f'child exited before readiness with status {code}')
        if path.is_file():
            observed = path.read_text()
            if observed and (expected is None or observed == expected):
                return observed
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('child readiness deadline exceeded')
        time.sleep(min(.01, remaining))
