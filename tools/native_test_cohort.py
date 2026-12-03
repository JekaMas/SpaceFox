"""Bind maintained diagnostic source, generated inputs and compiled programs."""

import hashlib
import subprocess
import tempfile
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def current_probe_inputs(root, test_source, runner):
    root = Path(root)
    files = [path for path in (root / 'watchface/source').rglob('*.mc') if path.is_file()]
    files.extend(path for path in (root / 'watchface/resources').rglob('*') if path.is_file())
    for folder in root.glob('watchface/resources-*'):
        files.extend(path for path in folder.rglob('*') if path.is_file())
    files.extend(path for path in Path(test_source).parent.rglob('*.mc') if path.is_file())
    files.extend(root / name for name in (
        'watchface/manifest.xml', 'watchface/toolchain-lock.json', 'locales/catalog.json',
        'tests/fixtures/watch_refresh_cache/packets.json', 'tools/build_watchface.py',
        'tools/run_native_tests.py', 'tools/native_test_cohort.py',
    ))
    files.append(Path(runner).resolve())
    return {str(path.relative_to(root)): sha(path) for path in sorted(set(files))}


def generated_hashes(output):
    output = Path(output)
    files = [output / 'manifest.xml', output / 'probe.jungle']
    for folder in ('tests', 'resources'):
        files.extend(path for path in (output / folder).rglob('*') if path.is_file())
    return {str(path.relative_to(output)): sha(path) for path in sorted(files)}


def validate_cohort(output, record, current_inputs, current_generated=None):
    if not record.get('package') or not record.get('packageSha256'):
        raise RuntimeError('Native cohort lacks compiled program bindings')
    if not record.get('inputHashes') or not record.get('generatedInputs'):
        raise RuntimeError('Native cohort lacks source or generated input bindings')
    if record['inputHashes'] != current_inputs:
        raise RuntimeError('Native cohort source inputs or inventory changed')
    observed_generated = generated_hashes(output) if current_generated is None else current_generated
    if record['generatedInputs'] != observed_generated:
        raise RuntimeError('Native cohort generated inputs or inventory changed')
    package = Path(output) / record['package']
    if not package.is_file() or sha(package) != record['packageSha256']:
        raise RuntimeError('Native cohort compiled program changed')


def compile_program(command, output):
    output = Path(output)
    package = Path(command[command.index('-o') + 1])
    previous = [path for path in (package, package.with_suffix('.prg.debug.xml'))
                if path.exists() or path.is_symlink()]
    if previous:
        history = output / 'previous-compilations'
        history.mkdir(exist_ok=True)
        saved = Path(tempfile.mkdtemp(prefix='attempt-', dir=history))
        for path in previous:
            path.rename(saved / path.name)
    log = output / 'compile.log'
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=None)
    except subprocess.TimeoutExpired as error:
        log.write_bytes(error.output or b'')
        raise
    log.write_bytes(result.stdout)
    if result.returncode == 0 and (not package.is_file() or package.stat().st_size == 0):
        raise RuntimeError('Compiler succeeded without a fresh compiled program')
    return result
