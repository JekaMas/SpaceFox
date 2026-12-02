#!/usr/bin/env python3
"""Check a current redraw receipt's source applicability without running the SDK."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.native_test_cohort import current_probe_inputs


def verify(public_root, receipt):
    root = Path(public_root).resolve()
    record = json.loads(Path(receipt).read_text())
    if (record.get('status') != 'passed' or record.get('tests', {}).get('status') != 'passed'
            or record['tests'].get('expected_tests') != ['displayDrawDefersResume']):
        raise ValueError('Receipt does not identify the passed current redraw assertion')
    inputs = current_probe_inputs(
        root, root / 'watchface/current-scene-tests/RedrawTests.mc',
        root / 'tests/native_scene_diagnostics/current-508/current_redraw_probe.py',
    )
    if record.get('inputHashes') != inputs:
        raise ValueError('Current native source/resource and directed-test input closure differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-root', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    verify(args.public_root, args.receipt)
    print('PASS current native source/resource and directed-test inputs match supplied receipt; no SDK execution or runtime comparison')


if __name__ == '__main__':
    main()
