#!/usr/bin/env python3
"""Read-only health check of the public watch schedule's source epoch."""

import argparse
from datetime import datetime, timezone
import time

from tools.spacefox.cloud import CloudError, Site
from tools.spacefox.provider import bounded_json
from tools.spacefox.schedule import HEALTHY_REQUEST_INTERVAL_SECONDS
from tools.spacefox.watch_snapshot import FIELDS, MAX_SNAPSHOT_BYTES
from tools.spacefox.wire import _validate_publisher


MAX_AGE_SECONDS = 2 * HEALTHY_REQUEST_INTERVAL_SECONDS


def watch_publisher(raw, now):
    document = bounded_json(raw)
    if type(document) is not dict or set(document) != {'data'}:
        raise ValueError('invalid watch snapshot envelope')
    rows = document['data']
    if (type(rows) is not list or len(rows) != 7 or type(rows[0]) is not int or rows[0] != 1
            or type(rows[2]) is not dict or type(rows[4]) is not list or type(rows[5]) is not list
            or type(rows[6]) is not dict
            or any(type(row) is not list or len(row) != len(FIELDS)
                   for row in ([rows[3]] if rows[3] is not None else []) + rows[4])):
        raise ValueError('invalid compact watch snapshot shape')
    # NativeTrustedStore normalizes the bridge version before accepting a snapshot.
    version = rows[6].get('version')
    if type(version) is not int or version != 3:
        raise ValueError('invalid compact watch bridge version')
    publisher = rows[1]
    _validate_publisher(publisher, now)
    return publisher


def check(site, clock=time.time):
    try:
        status, raw = site.get('watch.json', MAX_SNAPSHOT_BYTES)
    except CloudError as error:
        return False, f'watch.json unavailable: {error}'
    if status != 200:
        return False, f'watch.json unavailable (HTTP {status})'
    now = int(clock())
    try:
        publisher = watch_publisher(raw, now)
    except (ValueError, RecursionError):
        return False, 'watch.json malformed: expected compact snapshot with a valid publisher revision and UTC epoch'
    epoch = publisher['selectionValidatedUtc']
    generation = publisher['generation']
    if epoch is None:
        return False, f'watch.json generation {generation} has no confirmed provider validation'
    age = now - epoch
    utc = datetime.fromtimestamp(epoch, timezone.utc).isoformat()
    return (age < MAX_AGE_SECONDS,
            f'watch.json generation {generation}, provider validation {utc}, age {age}s, limit {MAX_AGE_SECONDS}s')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', required=True, help='public GitHub Pages base URL')
    args = parser.parse_args(argv)
    try:
        healthy, message = check(Site(args.site))
    except CloudError:
        healthy, message = False, 'invalid public Pages base URL'
    if healthy:
        print(message)
        return 0
    print(f'::error title=SpaceFox schedule freshness::{message}. Inspect the SpaceFox serialized feed run and Pages availability.')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
