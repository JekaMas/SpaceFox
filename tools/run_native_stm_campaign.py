#!/usr/bin/env python3
"""Run isolated native STM campaigns; no Python business model or live services."""
from __future__ import annotations
import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
import traceback
from xml.etree import ElementTree as ET

try:
    from tools.run_native_tests import parse_output
    from tools.build_watchface import RUNTIME_TEST_DIRECTORIES, RUNTIME_RESOURCE_DIRECTORIES
except ModuleNotFoundError:
    from run_native_tests import parse_output
    from build_watchface import RUNTIME_TEST_DIRECTORIES, RUNTIME_RESOURCE_DIRECTORIES

ROOT = Path(__file__).resolve().parents[1]
SDK = '/sdk/Sdks/connectiq-sdk-lin-9.3.0-2026-10-20-95888f262/bin'
IMAGE = 'spacefox-refresh-cache-sdk9:local'
COMPILES = threading.BoundedSemaphore(2)
NAMES = ('display', 'request', 'scene', 'storage', 'temporal', 'cache-map', 'view',
         'foreground', 'fields', 'fitness', 'reminder', 'source', 'art-lease', 'wake', 'service-failure',
         'lifecycle-effects', 'field-lease', 'cache-retention', 'asset-batch')

# Required domain observations are explicit runner contracts. A positive subset
# or an unrelated label cannot certify an owner. Each native trace separately
# checks these dispositions before its counts enter a campaign total.
REQUIRED_COVERAGE = {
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


def coverage_counts(value, owner=None):
    if not value.startswith('{') or not value.endswith('}'):
        return None
    result = {}
    for item in value[1:-1].split(', '):
        match = re.fullmatch(r'([A-Za-z0-9_]+)=>(\d+)', item)
        if match is None or match[1] in result or int(match[2]) <= 0:
            return None
        result[match[1]] = int(match[2])
    if owner is not None and not REQUIRED_COVERAGE[NAMES[owner]].issubset(result):
        return None
    return result or None


def command(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, **kwargs)


def jungle_text():
    sources = ['/source/watchface/source', '/task/isolated']
    sources.extend('/source/watchface/' + name for name in RUNTIME_TEST_DIRECTORIES if name != 'stm-property-tests')
    resources = ['/source/watchface/resources']
    resources.extend('/source/watchface/' + name + '/resources' for name in RUNTIME_RESOURCE_DIRECTORIES)
    return ('project.manifest = /task/pbt-manifest.xml\nbase.sourcePath = ' + ';'.join(sources) +
            '\nbase.resourcePath = ' + ';'.join(resources) + '\nbase.lang.rus = /source/watchface/resources-rus\n')


def source_inputs(root):
    source_dirs = [root / 'watchface/source']
    source_dirs.extend(root / 'watchface' / name for name in RUNTIME_TEST_DIRECTORIES)
    resource_dirs = [root / 'watchface/resources', root / 'watchface/resources-rus']
    resource_dirs.extend(root / 'watchface' / name / 'resources' for name in RUNTIME_RESOURCE_DIRECTORIES)
    paths = {root / 'watchface/manifest.xml'}
    for folder in source_dirs:
        paths.update(folder.rglob('*.mc'))
    for folder in resource_dirs:
        paths.update(path for path in folder.rglob('*') if path.is_file())
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}


def validate_lane_binding(container, root, task):
    mounts = json.loads(command('docker', 'inspect', '--format', '{{json .Mounts}}', container, timeout=20).stdout)
    for destination, source, writable in (('/source', root, False), ('/task', task, True)):
        matches = [mount for mount in mounts if mount['Destination'] == destination]
        if (len(matches) != 1 or Path(matches[0]['Source']).resolve() != source.resolve()
                or matches[0]['RW'] != writable):
            raise RuntimeError(destination.lstrip('/') + ' mount does not match the selected campaign inputs')
    return mounts


def prepare_lanes(root, sdk_home, output, workers, image=IMAGE):
    sdk_home = sdk_home.resolve()
    required = sdk_home / 'Sdks' / Path(SDK).parent.name / 'bin/monkeyc'
    if not required.is_file() or not (sdk_home / 'Devices/fr165m/compiler.json').is_file():
        raise RuntimeError('existing Linux SDK9.3.0 and FR165 Music profile required under --sdk-home')
    key = Path(os.environ.get('SPACEFOX_TEST_KEY', '')).expanduser()
    if not key.is_file():
        raise RuntimeError('existing external SPACEFOX_TEST_KEY required')
    image_id = command('docker', 'image', 'inspect', '--format', '{{.Id}}', image, timeout=20).stdout.strip()
    prefix = 'spacefox-stm-' + hashlib.sha256(str(output.resolve()).encode()).hexdigest()[:12]
    lanes = []
    try:
        for worker in range(workers):
            task = output / 'workers' / str(worker)
            (task / 'isolated').mkdir(parents=True)
            (task / 'test.jungle').write_text(jungle_text())
            shutil.copyfile(key, task / 'test.der')
            container = prefix + '-' + str(worker)
            lanes.append((container, task))
            command('docker', 'run', '-d', '--platform', 'linux/amd64', '--name', container,
                    '--mount', 'type=bind,source=' + str(root.resolve()) + ',target=/source,readonly',
                    '--mount', 'type=bind,source=' + str(sdk_home) + ',target=/sdk,readonly',
                    '--mount', 'type=bind,source=' + str(task.resolve()) + ',target=/task',
                    image_id, 'sh', '-c',
                    'set -eu; mkdir -p /root/.Garmin/ConnectIQ; '
                    'ln -s /sdk/Devices /root/.Garmin/ConnectIQ/Devices; '
                    'ln -s /sdk/Fonts /root/.Garmin/ConnectIQ/Fonts; '
                    'ln -s /sdk/Sdks /root/.Garmin/ConnectIQ/Sdks; '
                    'cp /sdk/current-sdk.cfg /root/.Garmin/ConnectIQ/current-sdk.cfg; '
                    'Xvfb :99 -screen 0 1280x1024x24 > /task/xvfb.log 2>&1 & wait', timeout=30)
    except BaseException:
        (output / 'partial-lanes.json').write_text(json.dumps(
            [(name, str(path)) for name, path in lanes], indent=2) + '\n')
        for container, task in lanes:
            try:
                command('docker', 'stop', container, timeout=30)
            except Exception as cleanup:
                (task / 'setup-cleanup-error.txt').write_text(repr(cleanup) + '\n')
        raise
    (output / 'lanes.json').write_text(json.dumps({'image': image_id, 'sdk_home': str(sdk_home),
        'source': str(root.resolve()), 'lanes': [(name, str(path)) for name, path in lanes]}, indent=2) + '\n')
    return lanes


def execute(owner, worker, seconds, output, lane, ready=None):
    container, task = lane
    mounts = validate_lane_binding(container, ROOT, task)
    before = source_inputs(ROOT)
    isolated = task / 'isolated'
    sources=list((ROOT / 'watchface/stm-property-tests').glob('*.mc'))
    expected={p.name for p in sources}
    unexpected={p.relative_to(isolated).as_posix() for p in isolated.rglob('*.mc')}-expected
    if unexpected:
        raise RuntimeError('unreviewed private native inputs: '+', '.join(sorted(unexpected)))
    for src in sources:
        shutil.copyfile(src, isolated / src.name)
    if (task/'test.jungle').read_text() != jungle_text():
        raise RuntimeError('private SDK jungle differs from reviewed source closure')
    tree=ET.parse(ROOT/'watchface/manifest.xml')
    app=tree.getroot().find('{http://www.garmin.com/xml/connectiq}application')
    app.set('entry','PbtApp');app.set('id',format(int('c0d8e48b8f1445a3b9b93b9f700cf505',16)+worker,'032x'))
    tree.write(task/'pbt-manifest.xml',encoding='utf-8',xml_declaration=True)
    native=(ROOT/'watchface/source/generated/NativeVersion.mc').read_text()
    identity=re.search(r'const BUILD = "([0-9.]+)"; const ID = "([0-9a-f]{8})";',native)
    if identity is None:
        raise RuntimeError('invalid native source identity')
    execution_ms=seconds*1000+max(1000,seconds*10) # margin; real requested wall fence stays strict
    (isolated / 'PbtConfig.mc').write_text(
        f'(:test) module PbtConfig {{ const WORKER={worker}; const OWNER={owner}; const FIRST_SEED={1+worker*400000}; const DURATION_MS={execution_ms}; }}\n')
    generated_paths = [task / 'test.jungle', task / 'pbt-manifest.xml', *sorted(isolated.glob('*.mc'))]
    generated = {str(path.relative_to(task)): hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in generated_paths}
    (output / f'{NAMES[owner]}-PbtConfig.mc').write_bytes((isolated / 'PbtConfig.mc').read_bytes())
    compile_cmd = ('docker', 'exec', container, f'{SDK}/monkeyc', '-f', '/task/test.jungle',
                   '-o', f'/task/campaign-{owner}.prg', '-d', 'fr165m', '-y', '/task/test.der', '-t', '-l', '3', '-O', '2')
    try:
        with COMPILES:
            if ready is not None and ready.broken:
                raise threading.BrokenBarrierError()
            compiled = command(*compile_cmd)
        (output / f'{NAMES[owner]}-compile.log').write_text(compiled.stdout)
        after_generated = {str(path.relative_to(task)): hashlib.sha256(path.read_bytes()).hexdigest()
                           for path in generated_paths}
        if source_inputs(ROOT) != before or after_generated != generated:
            raise RuntimeError('campaign source changed during compilation')
        program=task/f'campaign-{owner}.prg'
        program_sha=hashlib.sha256(program.read_bytes()).hexdigest()
        (output / f'{NAMES[owner]}-inputs.json').write_text(json.dumps({
            'source_sha256': before, 'generated_sha256': generated, 'mounts': mounts,
            'program_sha256': program_sha, 'compile_command': compile_cmd}, indent=2) + '\n')
        # Dedicated task containers only; each VM/config/port namespace is private.
        command('docker', 'exec', container, 'sh', '-c',
                f'pkill -f "[/]bin/simulator" || true; DISPLAY=:99 {SDK}/connectiq > /task/campaign-simulator.log 2>&1 &')
        if ready is not None:
            ready.wait()
    except BaseException:
        if ready is not None:
            ready.abort()
        try:
            command('docker','exec',container,'sh','-c','pkill -f "[/]bin/simulator" || true',timeout=20)
        except Exception as cleanup:
            (output/f'{NAMES[owner]}-cleanup-error.txt').write_text(repr(cleanup)+'\n')
        raise
    cmd = ('docker', 'exec', container, 'env', 'DISPLAY=:99', f'{SDK}/monkeydo',
           f'/task/campaign-{owner}.prg', 'fr165m', '-t', 'campaignPilot')
    started = time.monotonic()
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, bufsize=1)
    lines, begin, end = [], None, None
    try:
        with (output / f'{NAMES[owner]}.log').open('w') as log:
            for line in process.stdout:
                log.write(line); log.flush(); lines.append(line)
                if 'PBT_CAMPAIGN_BEGIN ' in line:
                    begin = time.monotonic()
                if 'PBT_CAMPAIGN_END ' in line:
                    end = time.monotonic()
        rc = process.wait()
    finally:
        try:
            command('docker','exec',container,'sh','-c','pkill -f "[/]bin/simulator" || true',timeout=20)
            cleanup_ok=True
        except Exception as error:
            (output/f'{NAMES[owner]}-cleanup-error.txt').write_text(repr(error)+'\n')
            cleanup_ok=False
    raw = ''.join(lines)
    begin_markers=re.findall(r'PBT_CAMPAIGN_BEGIN worker=(\d+) owner=(\d+) first=(\d+) version=([0-9.]+) native_id=([0-9a-f]{8}) budget_ms=(\d+)',raw)
    marker = re.search(r'PBT_CAMPAIGN_END worker=(\d+) owner=(\d+) first=(\d+) next=(\d+) batches=(\d+) events=(\d+) productive_ms=(\d+) wall_ms=(\d+)', raw)
    cov = re.search(r'PBT_CAMPAIGN_COVERAGE (.+) assertions=(\d+) skipped=(\d+)', raw)
    parsed = parse_output(raw, rc, ('campaignPilot',))
    counts = None if cov is None else coverage_counts(cov[1], owner)
    good = (cleanup_ok and parsed['status'] == 'passed' and len(begin_markers)==1 and
            begin_markers[0]==(str(worker),str(owner),str(1+worker*400000),identity[1],identity[2],str(execution_ms)) and
            raw.count('PBT_CAMPAIGN_END ')==1 and raw.count('PBT_CAMPAIGN_COVERAGE ')==1 and marker is not None and cov is not None and counts is not None and
            int(marker[1]) == worker and int(marker[2]) == owner and int(marker[3]) == 1+worker*400000 and
            int(marker[4])-int(marker[3]) == int(marker[5])*8 and
            int(marker[5]) > 0 and int(marker[6]) > 0 and int(marker[7]) >= execution_ms and
            int(cov[2]) > int(marker[6]) and int(marker[8]) >= int(marker[7]) and
            begin is not None and end is not None and end-begin >= seconds)
    return {'owner': NAMES[owner], 'worker': worker, 'status': 'GREEN' if good else 'RED',
            'configured_budget_ms': execution_ms, 'requested_seconds': seconds,
            'thread_id': threading.get_ident(), 'container': container, 'cleanup_ok': cleanup_ok,
            'program': str(program), 'program_sha256': program_sha,
            'test_uuid': app.get('id'), 'entry': 'PbtApp', 'version': identity[1], 'native_id': identity[2],
            'raw_exit': rc, 'launcher': parsed, 'host_start': started, 'productive_begin': begin,
            'productive_end': end, 'coverage': counts,
            'assertions': None if cov is None else int(cov[2]), 'skipped': None if cov is None else int(cov[3]),
            'first_seed': None if marker is None else int(marker[3]),
            'next_seed': None if marker is None else int(marker[4]),
            'traces': None if marker is None else int(marker[4])-int(marker[3]),
            'events': None if marker is None else int(marker[6]),
            'productive_ms': None if marker is None else int(marker[7]),
            'native_wall_ms': None if marker is None else int(marker[8]),
            'observed_wall_seconds': None if begin is None or end is None else end-begin}


def run_batches(owners, workers, seconds, output, lanes):
    results=[]
    def invoke(owner,worker,ready):
        try:
            return execute(owner,worker,seconds,output,lanes[worker],ready)
        except BaseException as error:
            ready.abort()
            details=traceback.format_exc()
            captured=getattr(error,'stdout',None) or getattr(error,'output',None)
            if captured:
                details+='\nCAPTURED COMMAND OUTPUT\n'+(captured.decode(errors='replace') if isinstance(captured,bytes) else captured)
            (output/f'{NAMES[owner]}-error.txt').write_text(details)
            raise
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for pos in range(0,len(owners),workers):
            batch=owners[pos:pos+workers];ready=threading.Barrier(len(batch));rows={};errors=[]
            futures={pool.submit(invoke,owner,worker,ready):owner for worker,owner in enumerate(batch)}
            for future in as_completed(futures):
                try:rows[futures[future]]=future.result()
                except BaseException as error:errors.append((futures[future],error))
            if errors:
                # A peer waiting on the aborted barrier must not hide the
                # original preparation/compiler failure in another worker.
                owner,error=next(((owner,e) for owner,e in errors if not isinstance(e,threading.BrokenBarrierError)),errors[0])
                (output/'error.txt').write_text('causal_owner='+NAMES[owner]+'\n'+repr(error)+'\n'+
                    '\n'.join(NAMES[n]+': '+repr(e) for n,e in errors)+'\n')
                raise error
            pair=[rows[owner] for owner in batch];results.extend(pair)
            (output/'progress.json').write_text(json.dumps(results,indent=2)+'\n')
            if any(item['status']!='GREEN' for item in pair):break
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seconds', type=int, default=600)
    ap.add_argument('--owners', default=','.join(str(x) for x in range(len(NAMES))))
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--sdk-home', type=Path, required=True,
                    help='existing Linux Connect IQ home containing Sdks, Devices and Fonts')
    args = ap.parse_args()
    owners = [int(value) for value in args.owners.split(',')]
    if args.workers < 1 or args.seconds <= 0 or len(owners) != len(set(owners)) or any(i not in range(len(NAMES)) for i in owners):
        ap.error('positive duration and unique valid owner indices required')
    revision = command('git', '-C', str(ROOT), 'rev-parse', 'HEAD').stdout.strip()
    relevant = ('watchface', 'tools/run_native_stm_campaign.py', 'tools/build_watchface.py')
    dirty = command('git', '-C', str(ROOT), 'status', '--porcelain', '--', *relevant).stdout
    before = source_inputs(ROOT)
    tool_paths = [ROOT / 'tools/run_native_stm_campaign.py', ROOT / 'tools/build_watchface.py']
    tool_hashes = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in tool_paths}
    native = (ROOT / 'watchface/source/generated/NativeVersion.mc').read_text()
    identity = re.search(r'const BUILD = "([0-9.]+)"; const ID = "([0-9a-f]{8})";', native)
    if identity is None:
        raise SystemExit('invalid generated native identity')
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'source-start.json').write_text(json.dumps({
        'revision': revision, 'working_tree_status': dirty, 'source_sha256': before,
        'tool_sha256': tool_hashes}, indent=2) + '\n')
    lanes = []
    try:
        lanes = prepare_lanes(ROOT, args.sdk_home, args.output, args.workers)
        results = run_batches(owners, args.workers, args.seconds, args.output, lanes)
    finally:
        # Stop only this run's dedicated workers. Their filesystem state and
        # mounted evidence directories remain available after failures.
        if lanes:
            command('docker', 'stop', *(container for container, task in lanes), timeout=30)
    final_tools = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in tool_paths}
    if source_inputs(ROOT) != before or final_tools != tool_hashes:
        raise SystemExit('native campaign source changed during execution; receipts retained')
    overlaps = []
    distinct_threads = True
    for pos in range(0, len(results), args.workers):
        batch=results[pos:pos+args.workers]
        distinct_threads = distinct_threads and len({r['thread_id'] for r in batch})==len(batch)
        if len(batch)>1 and all(r['productive_begin'] is not None and r['productive_end'] is not None for r in batch):
            overlaps.append(max(0,min(r['productive_end'] for r in batch)-max(r['productive_begin'] for r in batch)))
    complete = (len(results) == len(owners) and all(item['status']=='GREEN' for item in results)
                and distinct_threads and all(overlap > 0 for overlap in overlaps))
    report = {'status': 'GREEN' if complete else 'RED', 'source_revision': revision,
              'version': identity[1], 'native_id': identity[2], 'required_seconds': args.seconds,
              'workers_per_batch': args.workers, 'compile_concurrency_limit': 2,
              'full_duration': args.seconds >= 600, 'overlap_seconds': overlaps, 'results': results}
    (args.output / 'summary.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))
    if not complete:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
