#!/usr/bin/env python3
"""Run the current primary-language SDK assertion in the caller-owned lane."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.build_watchface import discover
from tools.native_other_batch import run

SOURCE = ROOT/'watchface/current-language-tests/CurrentUi.mc'
NAMES = ('currentFivePrimaryAndBitmapFonts',)


def main(output):
    row = {'source': str(SOURCE.relative_to(ROOT)), 'tests': list(NAMES)}
    run(row, Path(output).resolve(), discover(), False, device='fr165')
    print('PASS current primary-language assertion with source-bound SDK result.json')


if __name__ == '__main__':
    main(sys.argv[1])
