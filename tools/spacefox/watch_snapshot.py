"""Project validated current feed facts once for a compact watch snapshot.

The upstream publisher owns source acquisition and schema validation; the
consumer receives this fixed positional projection. No digest is used here.
"""
from datetime import date
from decimal import Decimal, InvalidOperation
import json
import re

# Order is shared with the native decoder. New values are appended only when
# the publisher and watch are released together.
MAX_SNAPSHOT_BYTES = 8192
FIELDS=('id','rocket','operator','operatorShort','purpose','site','modelId',
        'operatorId','siteId','point','target','precision','date',
        'retentionDeadline','orderingUtc','sourceValidated','freshnessPolicy',
        'rescheduled','stale','sourceHold','displayTarget','reminderEligible')

def _point(position):
    if not isinstance(position, dict): return None
    try:
        lat, lon = (Decimal(str(position[k])) for k in ('latitude', 'longitude'))
        if not lat.is_finite() or not lon.is_finite() or abs(lat)>90 or abs(lon)>180 or (lat==0 and lon==0): return None
        return [str(lon), str(lat)]
    except (KeyError, InvalidOperation, TypeError, ValueError):
        return None

def _mission_text(launch):
    # These provider placeholders are not mission information. Retain real
    # mission names when no meaningful source category was supplied.
    for candidate in (launch.get('mission_purpose'), launch.get('mission_name')):
        if isinstance(candidate, str):
            candidate = candidate.strip()
            if candidate and not re.fullmatch(r'(?:\d+\s+)?unknown(?:\s+payloads?)?', candidate, re.IGNORECASE):
                return candidate
    return None

def _row(launch, catalog, policy, selected):
    if launch is None:
        return None
    entries=catalog['entries'];timing=launch['timing']
    def name(key, fallback):
        value=launch.get(key)
        return value if value is not None or not selected else entries.get(launch.get(fallback),{}).get('name')
    rocket=name('configuration_name','configuration_id')
    operator=name('operator_name','operator_id')
    site=launch.get('site_location_name') or launch.get('site_name')
    if site is None and selected: site=entries.get(launch.get('site_id'),{}).get('name')
    if site:
        site=site.split(',',1)[0]
        prefix=(launch.get('operator_name') or '')+' '
        if prefix!=' ' and site.startswith(prefix):site=site[len(prefix):]
    country=launch.get('country_code') or launch.get('country_name')
    if country:site=country+' · '+site if site else country
    short=launch.get('operator_abbrev')
    if selected and short is None:short=entries.get(launch.get('operator_id'),{}).get('abbrev')
    site_data=entries.get(launch.get('site_id'),{}) if selected else None
    # Fixed catalog pads take their recorded pad coordinate; mobile/unknown
    # pads use only the position in this launch response.
    pos=(site_data.get('position') if site_data.get('positionMode')=='fixed-source' else None) if selected else launch.get('sitePosition')
    point=_point(pos)
    if point is None: point=_point(launch.get('site_position'))
    precision=timing['precision'];target=timing['exact_utc'];display=timing.get('nominal_utc') if target is None else None
    if precision=='source-coarse' and timing.get('source_precision_id')==1 and timing.get('nominal_utc') is not None:
        precision='minute';target=timing['nominal_utc']
    elif precision=='source-coarse' and (timing['window_start_utc'] is not None or timing['window_end_utc'] is not None):precision='window'
    ordering=timing['exact_utc']
    if ordering is None:
        ordering=timing['window_start_utc']
        if timing['date_utc'] is not None:
            day=(date.fromisoformat(timing['date_utc'])-date(1970,1,1)).days*86400
            if ordering is None or day>ordering:ordering=day
        if ordering is None:ordering=timing['window_end_utc'] if timing['window_end_utc'] is not None else timing.get('nominal_utc')
    from .schedule import retention_deadline
    deadline=retention_deadline(target if target is not None else display, launch.get('ascent_end'))
    reminder=(launch['status']=='pending' and target is not None and deadline is not None and
              (timing['window_start_utc'] is None or target>=timing['window_start_utc']) and
              (timing['window_end_utc'] is None or target<=timing['window_end_utc']))
    values=(launch['launch_id'],rocket,operator,short,_mission_text(launch),site,
            launch['configuration_id'],launch['operator_id'],launch['site_id'],point,target,
            precision,timing['date_utc'],deadline,ordering,launch['source_validated_utc'],policy,
            launch['rescheduled'],launch['stale'],launch.get('source_status_id')==5,display,reminder)
    return list(values)

def snapshot(feed,catalog):
    policy={k:(None if v is None else min(v,315537897600)) for k,v in feed['refreshPolicy'].items()};launch=feed['launch'];upcoming=feed.get('upcoming',[])
    rows=[_row(r,catalog,policy,False) for r in upcoming if 'terminal' not in r]
    terminal=[r for r in upcoming if 'terminal' in r]
    site=catalog['entries'].get(launch['site_id']) if launch and launch['site_id'] else None
    bridge={'version':3,'catalogDigest':feed['catalogDigest'],'selection':feed['visualSelection'],
            'transfer':feed['nativeTransfer'],'site':None if site is None else {'sourcePosition':site['sourcePosition'],'position':site['position'],'positionMode':site['positionMode']},
            'ids':None if launch is None else [launch.get(x) for x in ('launch_id','configuration_id','operator_id','site_id','country_id')],
            'artRevision':1}
    return [1,feed['publisher'],policy,_row(launch,catalog,policy,True),rows,terminal,bridge]

def encode_snapshot(feed,catalog):
    encoded=json.dumps({'data':snapshot(feed,catalog)},ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
    if len(encoded) > MAX_SNAPSHOT_BYTES:
        raise ValueError(f'watch snapshot exceeds {MAX_SNAPSHOT_BYTES} bytes')
    return encoded

def matches_accepted_projection(raw, feed, catalog):
    """Validate an accepted projection across the mission-label presentation change."""
    try:
        actual = json.loads(raw)
        if json.dumps(actual, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8') != raw:
            return False
        rows = actual['data']
        pairs = [(rows[3], feed['launch'])]
        pairs += list(zip(rows[4], (r for r in feed.get('upcoming', []) if 'terminal' not in r)))
        for row, launch in pairs:
            if row is not None and launch is not None:
                if row[4] == launch.get('mission_purpose'):
                    row[4] = _mission_text(launch)
                # Immutable schema-1 snapshots emitted before coarse-NET expiry
                # have null deadline; compare only, never alter stored bytes.
                if row[13] is None and row[10] is None and row[20] is not None:
                    from .schedule import retention_deadline
                    row[13] = retention_deadline(row[20], launch.get('ascent_end'))
        # Older immutable current-format snapshots predate the artwork epoch.
        # Normalize only the comparison; the stored bytes remain untouched and
        # the watch still sees the old snapshot as having no art revision.
        if isinstance(rows[6], dict) and 'artRevision' not in rows[6]:
            rows[6]['artRevision'] = 1
        return (set(actual) == {'data'} and
                json.dumps(actual, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
                == encode_snapshot(feed, catalog))
    except (ValueError, TypeError, KeyError, IndexError):
        return False
