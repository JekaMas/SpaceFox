"""Current source-bound SFR1M motion artifact with a launch-site country flag.

SFR1 is the finite pixel codec; source records retain producer provenance.
"""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from collections import OrderedDict
import hashlib
import shutil

from .catalog import canonical_bytes, loads_json, validate_catalog, dependency_closure, validate_catalog_selection, catalog_validation_scope, _read_snapshot, _cache_safe
from .graphics import build_pack, canonical_visual, export_svg, fit_model_visual, validate_visual, _source_path
from .visual_bridge import asset_descriptor, put, read_ref, sha
from . import native_profile as static

PROFILE = 'native-motion-v3'
FEED_PATH = 'feed.json'
RENDERER = 'SFR1M'
LAYOUT = 'native-04-motion-v1'
ROLES = ('map', 'rocket', 'siteCountry')


def require(ok, reason):
    if not ok:
        raise ValueError('native motion: ' + reason)


def closure(files, roots):
    """Follow published immutable references with depth-first iterative ownership."""
    seen = set()

    def children(value):
        if isinstance(value, dict):
            if 'catalogPath' in value:
                yield 'path', value['catalogPath']
            value = value.values()
        for child in value:
            yield 'value', child

    stack = [iter(('path', name) for name in roots)]
    while stack:
        try:
            kind, value = next(stack[-1])
        except StopIteration:
            stack.pop()
            continue
        if kind == 'path':
            if value in seen:
                continue
            require(value in files, 'missing closure file ' + value)
            seen.add(value)
            if value.endswith('.json'):
                stack.append(iter((('value', loads_json(files[value])),)))
        elif isinstance(value, dict) and set(value) == {'path', 'sha256', 'decodedBytes'}:
            require(type(value['decodedBytes']) is int and value['decodedBytes'] > 0
                    and value['path'] in files and len(files[value['path']]) == value['decodedBytes']
                    and sha(files[value['path']]) == value['sha256'], 'closure raw pin')
            stack.append(iter((('path', value['path']),)))
        elif isinstance(value, (dict, list)):
            stack.append(children(value))
    return seen


def native_transport_paths(files):
    """Only the exact NativeBatch download set; logical content refs stay unchanged."""
    feed = loads_json(files[FEED_PATH])
    index_ref = feed['nativeTransfer']
    index = loads_json(files[index_ref['path']])
    paths = {FEED_PATH, feed['catalogPath'], index_ref['path']}
    for kind, digest, size in index['objects']:
        path = f'rasters/{digest}.sfr' if kind == 1 else f'descriptors/{digest}.json'
        require(path in files and len(files[path]) == size and sha(files[path]) == digest,
                'native transport object pin')
        paths.add(path)
    require(len(paths) <= 43 and sum(len(files[p]) for p in paths) <= 131072,
            'native transport closure bound')
    return paths


def with_text_transport(files):
    """Copy final raw bytes, after metadata stamping; never parse/reserialize them."""
    logical = {p: raw for p, raw in files.items() if not p.endswith('.txt') and p != 'watch.json'}
    paths = native_transport_paths(logical)
    result = dict(logical)
    from .watch_snapshot import encode_snapshot
    feed = loads_json(logical[FEED_PATH])
    result['watch.json'] = encode_snapshot(feed, loads_json(logical[feed['catalogPath']]))
    result.update({p + '.txt': logical[p] for p in paths})
    require(len(result) <= 256 and sum(map(len, result.values())) <= 1048576,
            'complete artifact including text transport bound')
    return result


def source_put(files, value):
    raw = canonical_bytes(value)
    require(len(raw) <= 1048576, 'source record bound')
    digest = sha(raw)
    ref = dict(path=f'sources/{digest}.json', sha256=digest, decodedBytes=len(raw))
    files[ref['path']] = raw
    return ref


def source_read(files, ref):
    raw = read_ref(ref, files, prefix='sources', maximum=1048576)
    value = loads_json(raw)
    require(canonical_bytes(value) == raw, 'canonical source record')
    return value


def _asset_source(root, catalog, asset_id, descriptor):
    row = catalog['dictionaries']['assets'][asset_id]
    content = row['content']
    raw = _read_snapshot(_source_path(Path(root).resolve(), content['path']), 65536)
    require(len(raw) == content['bytes'] and sha(raw) == content['sha256']
            and catalog['inputDigests'].get(content['path']) == content['sha256'], 'original asset source pin')
    return dict(assetId=asset_id, asset=deepcopy(row), svg=raw.decode('utf-8'), sourceDescriptor=descriptor)


def _asset(files, root, catalog, asset_id):
    pack = build_pack(root, catalog, roots=[asset_id], _include_catalog=False)
    row = pack['manifest']['assets'][asset_id]
    for digest, raw in pack['objects'].items():
        files[f'objects/{digest}.json'] = raw
    return asset_descriptor(files, asset_id, row)


def _assert_asset(files, value):
    require(set(value) == {'assetId', 'asset', 'svg', 'sourceDescriptor'}, 'asset source grammar')
    row = value['asset']; facts = row['facts']; content = row['content']
    from .catalog import _check_seed_asset, _check_identity_constraints
    _check_seed_asset(facts, row.get('seedCollection'))
    tables = {k: {} for k in ('countries', 'organizations', 'configurations', 'sites', 'assets')}
    tables['assets'][value['assetId']] = row
    _check_identity_constraints(tables)
    require(row['kind'] == 'asset' and value['assetId'] == 'spacefox:asset:' + facts['id'], 'asset source identity')
    require(facts.get('license') == 'MIT' and isinstance(facts.get('creator'), str) and facts['creator'].strip()
            and isinstance(facts.get('sources'), list) and facts['sources']
            and all(isinstance(s, str) and s for s in facts['sources'])
            and isinstance(facts.get('credit', facts['creator']), str)
            and facts.get('credit', facts['creator']).strip(), 'asset source redistribution rights')
    require(set(content) == {'path', 'sha256', 'bytes', 'format'} and content['format'] == 'source-svg'
            and isinstance(value['svg'], str), 'asset content grammar')
    raw = value['svg'].encode('utf-8')
    require(type(content['bytes']) is int and len(raw) == content['bytes'] and sha(raw) == content['sha256'], 'asset original bytes')
    visual = export_svg(raw, facts.get('exportSize'), facts.get('visualAnimation'))
    if facts.get('visualFit') == 'fit54x124-v1':
        visual = fit_model_visual(visual)
    require(visual[7] == [0, []], 'separate motion requires a real static source asset')
    from .visual_bridge import _validate_descriptor
    _validate_descriptor(value['sourceDescriptor'], files, set())
    descriptor = loads_json(read_ref(value['sourceDescriptor'], files))
    assembled, _ = static._asset(files, value['sourceDescriptor'])
    require(descriptor['assetId'] == value['assetId'] and assembled == visual
            and descriptor['sha256'] == sha(canonical_visual(visual)), 'source art canonical equality')
    return visual


def _origin(files, root, catalog, digest, owner_id, kind):
    collection = 'configurations' if kind == 'model' else 'organizations'
    owner = catalog['dictionaries'][collection].get(owner_id)
    country_id = None if owner is None else owner['references']['origin']
    country = catalog['dictionaries']['countries'].get(country_id)
    # Preserve origin provenance without materializing a discarded hull mark.
    asset = None
    selection = None
    if owner is not None:
        selected = dependency_closure(catalog, [owner_id], expected_revision=catalog['catalogVersion'])
        selection = {k: deepcopy(selected[k]) for k in ('schemaVersion', 'catalogVersion', 'roots', 'dictionaries')}
    record = dict(type='origin-source', schemaVersion=1, catalogSourceDigest=digest, catalogSelection=selection,
                  ownerId=owner_id, owner=deepcopy(owner), countryId=country_id,
                  country=deepcopy(country), asset=asset)
    return dict(ownerId=owner_id, countryId=country_id, sourceRecord=source_put(files, record))


def _assert_origin(files, binding, owner_id, kind, digest, version):
    require(type(binding) is dict and set(binding) == {'ownerId', 'countryId', 'sourceRecord'}
            and binding['ownerId'] == owner_id, 'independent origin owner')
    value = source_read(files, binding['sourceRecord'])
    require(set(value) == {'type', 'schemaVersion', 'catalogSourceDigest', 'ownerId', 'owner', 'countryId', 'country', 'asset', 'catalogSelection'}
            and value['type'] == 'origin-source' and type(value['schemaVersion']) is int and value['schemaVersion'] == 1
            and value['catalogSourceDigest'] == digest and value['ownerId'] == owner_id
            and value['countryId'] == binding['countryId'], 'origin source assertion')
    owner = value['owner']; country_id = value['countryId']; country = value['country']
    selected = value['catalogSelection']
    require((selected is None) == (owner is None), 'origin selected source presence')
    if selected is not None:
        selected = deepcopy(selected); assets = selected['dictionaries'].pop('assets')
        validate_catalog_selection(selected, assets, expected_version=version)
        collection = 'configurations' if kind == 'model' else 'organizations'
        require(selected['roots'] == [owner_id] and selected['dictionaries'][collection].get(owner_id) == owner
                and selected['dictionaries']['countries'].get(country_id) == country, 'original selected owner/country records')
        if value['asset'] is not None:
            require(assets.get(value['asset']['assetId']) == value['asset']['asset'], 'original selected mark asset')
    require(owner is None or owner['kind'] == ('configuration' if kind == 'model' else 'organization'), 'origin owner kind')
    require(owner is None or owner_id == owner_id.split(':')[0] + ':' + owner['kind'] + ':' + str(owner['facts']['sourceId']), 'origin canonical owner identity')
    require(country_id == (None if owner is None else owner['references']['origin']), 'canonical owner origin relation')
    if country_id is not None:
        require(isinstance(country_id, str) and ':country:' in country_id and country is not None
                and country['kind'] == 'country' and owner.get('originSources'), 'verified country provenance')
    else:
        require(country is None and value['asset'] is None, 'missing origin cannot borrow a mark')
    require(value['asset'] is None, 'origin source must not materialize a hull mark')
    return value


def _site_country_source(files, catalog, digest, site_id):
    site = catalog['dictionaries']['sites'].get(site_id)
    selection = None
    if site is not None:
        chosen = dependency_closure(catalog, [site_id], expected_revision=catalog['catalogVersion'])
        selection = {key: deepcopy(chosen[key]) for key in ('schemaVersion', 'catalogVersion', 'roots', 'dictionaries')}
    return source_put(files, dict(type='site-country-source', schemaVersion=1,
        catalogSourceDigest=digest, siteId=site_id, catalogSelection=selection))


def _assert_site_country(files, ref, site_id, country_id, digest, version):
    record = source_read(files, ref)
    require(set(record) == {'type','schemaVersion','catalogSourceDigest','siteId','catalogSelection'}
            and record['type'] == 'site-country-source' and type(record['schemaVersion']) is int
            and record['schemaVersion'] == 1 and record['catalogSourceDigest'] == digest
            and record['siteId'] == site_id, 'site country source grammar')
    selection = record['catalogSelection']
    if selection is None:
        require(country_id is None, 'unresolved site has no country')
        return None
    selection = deepcopy(selection)
    assets = selection['dictionaries'].pop('assets')
    validate_catalog_selection(selection, assets, expected_version=version)
    site = selection['dictionaries']['sites'].get(site_id)
    require(selection['roots'] == [site_id] and site is not None
            and site['references']['country'] == country_id, 'site country source relation')
    return selection['dictionaries']['countries'].get(country_id)


def _raster(files, source, *, _cached=None, _pending=None):
    visual, descriptor = static._asset(files, source)
    require(visual[7] == [0, []], 'origin mark must be static')
    key = ('country-check', 20, 12, hashlib.sha256(canonical_bytes([visual])).digest())
    rgba = None if _cached is None else _cached.get(key)
    if rgba is None:
        rgba, _, _ = static.rasterize([visual], 20, 12)
        if _pending is not None: _pending[key] = rgba
    shards = []
    for raw in static.encode_raster(rgba, 20, 12):
        digest = sha(raw); path = f'rasters/{digest}.sfr'; files[path] = raw
        shards.append(dict(path=path, sha256=digest, decodedBytes=len(raw)))
    return put(files, dict(type='raster', schemaVersion=1, rendererProfile='SFR1', canvas=[20, 12], channels=4,
        pixelSha256=sha(rgba), sourceDescriptor=source, sourceSemanticSha256=descriptor['sha256'], animation=[0, []], shards=shards))


def _index(files, scene_ref):
    refs = [scene_ref] if scene_ref is not None else []
    if scene_ref is not None:
        scene = loads_json(read_ref(scene_ref, files))
        for role in ROLES:
            binding = scene['roles'][role]
            if binding is not None:
                refs.append(binding['descriptor'])
                refs.extend(loads_json(read_ref(binding['descriptor'], files))['shards'])
    refs = list({ref['path']: ref for ref in refs}.values())
    raster = [ref for ref in refs if ref['path'].startswith('rasters/')]
    require(len(refs) <= 40 and sum(r['decodedBytes'] for r in refs) <= 114688, 'transfer bound')
    require(len(raster) <= 32 and sum(r['decodedBytes'] for r in raster) <= 98304, 'raster bound')
    return dict(type='native-transfer', schemaVersion=1, rendererProfile=RENDERER, scene=scene_ref,
                objects=[[1 if r['path'].startswith('rasters/') else 0, r['sha256'], r['decodedBytes']] for r in refs])


class _RepositoryCatalogOperation:
    """One private operation owns a freshly admitted repository catalog."""
    def __init__(self, root):
        from .catalog import build_catalog
        from .current_catalog import load_registry
        self.__root = Path(root).resolve()
        admission = datetime.now(timezone.utc).date()
        self.__catalog = build_catalog(self.__root, _admission_date=admission)
        self.__eligibility = load_registry(self.__root, self.__catalog, _admission_date=admission)
        self.scheduling_date = admission.isoformat() if datetime.now(timezone.utc).date() == admission else None
        self.review = {}

    def source_digest(self):
        return sha(canonical_bytes(self.__catalog))

    def build(self, state, _unused, now, *, publisher, policy, traversal):
        from .current_catalog import schedule_catalog_review
        review = schedule_catalog_review(self.__catalog, self.__eligibility, state, now, policy)
        with catalog_validation_scope():
            files, digest = _build_artifact_owned(state, self.__catalog, now, publisher=publisher,
                policy=policy, traversal=traversal, root=self.__root, eligibility=self.__eligibility)
        self.review.clear()
        self.review.update(review)
        if self.scheduling_date != datetime.now(timezone.utc).date().isoformat():
            self.scheduling_date = None
        return files, digest


def build_artifact(state, catalog, now, *, publisher, policy=None, traversal=None,
                   root=None, origin_mode='model', eligibility=None):
    # Snapshot ordinary JSON values first, preserving their Python/Decimal
    # types; the owned copy is admitted once before use. For unusual caller
    # subclasses, retain admission of the original before copying as well.
    if not _cache_safe(catalog):
        validate_catalog(catalog)
    owned = deepcopy(catalog)
    with catalog_validation_scope():
        return _build_artifact_owned(state, owned, now, publisher=publisher, policy=policy, traversal=traversal, root=root, origin_mode=origin_mode, eligibility=eligibility)


def _build_artifact_owned(state, catalog, now, *, publisher, policy=None, traversal=None,
                          root=None, origin_mode='model', eligibility=None):
    root = Path(root or Path(__file__).resolve().parents[2]).resolve()
    validate_catalog(catalog)
    require(origin_mode == 'model', 'model origin required')
    files, old, cat = static.build_artifact(state, catalog, now, publisher=publisher,
        policy=policy, traversal=traversal, root=root, origin_mode=origin_mode, eligibility=eligibility)
    full_catalog = catalog
    if eligibility is not None:
        from .current_catalog import view_for_schedule
        from .schedule import DEFAULT_POLICY
        catalog = view_for_schedule(catalog, eligibility, state, now, policy or DEFAULT_POLICY)['catalog']
    feed = deepcopy(old)
    feed.update(schemaVersion=3, rendererProfile=RENDERER)
    from .wire import upcoming_entries, terminal_updates, project_launch, _source_position
    from .schedule import DEFAULT_POLICY
    upcoming = []
    for entry in upcoming_entries(state, now, policy or DEFAULT_POLICY):
        launch = project_launch(entry)
        site_id = launch['site_id']
        site = full_catalog['dictionaries']['sites'].get(site_id)
        position = (None if site is None or site['facts'].get('positionMode', 'fixed-source') != 'fixed-source'
                    else _source_position(site['position']))
        source = None if site is None else _site_country_source(files, full_catalog, old['catalogSourceDigest'], site_id)
        upcoming.append(dict(launch, sitePosition=position, siteSource=source))
    feed['upcoming'] = upcoming + terminal_updates(state, now)
    origins = None; rocket = None
    if old['visualSelection'] is not None:
        original = loads_json(read_ref(old['visualSelection'], files))
        origins = {kind: _origin(files, root, catalog, old['catalogSourceDigest'], original[key], kind)
                   for kind, key in (('model', 'modelId'), ('operator', 'operatorId'))}
        original_rocket = original['roles']['rocket']
        if original_rocket is not None:
            descriptor = loads_json(read_ref(original_rocket['descriptor'], files))
            image = loads_json(read_ref(descriptor['sourceDescriptor'], files))
            source = _asset_source(root, full_catalog, image['assetId'], descriptor['sourceDescriptor'])
            visual = _assert_asset(files, source)
            animation = deepcopy(source['asset']['facts'].get('nativeMotion', [0, []]))
            moved = deepcopy(visual); moved[7] = animation; validate_visual(moved)
            motion = source_put(files, dict(type='motion-source', schemaVersion=1,
                catalogSourceDigest=old['catalogSourceDigest'], image=source))
            descriptor.update(schemaVersion=2, rendererProfile=RENDERER,
                              sourceCanvas=visual[3], motionSource=motion, animation=animation)
            rocket = dict(entityId=original_rocket['entityId'], descriptor=put(files, descriptor))
        # Presentation metadata is catalog-qualified and never changes launch facts.
        operator_id = feed['launch']['operator_id']
        owner = catalog['dictionaries']['organizations'].get(operator_id)
        abbrev = None if owner is None else owner['facts'].get('abbrev')
        if feed['launch'].get('operator_abbrev') is None and isinstance(abbrev, str) and abbrev:
            cat['entries'][operator_id]['abbrev'] = abbrev
        selected_source = loads_json(read_ref(original['sourceSelection'], files))
        site_source = _site_country_source(files, catalog, old['catalogSourceDigest'], selected_source['siteId'])
        site_record = catalog['dictionaries']['sites'].get(selected_source['siteId'])
        country_record = None if site_record is None else catalog['dictionaries']['countries'].get(site_record['references']['country'])
        country_codes = () if country_record is None else (country_record['facts'].get('alpha2'), country_record['facts'].get('alpha3'))
        site_country = selected_source['roles']['siteCountry']
        # Both sources must identify the same country before displaying its mark.
        # A stale or unknown site jurisdiction remains an honest missing flag.
        if site_country is not None and loads_json(read_ref(site_country['descriptor'], files))['assetId'].startswith('spacefox:asset:country-code-'):
            site_country = None  # Letter badges are not national flags.
        if site_country is not None and feed['launch']['country_code'] is not None and feed['launch']['country_code'] in country_codes and selected_source['siteCountryId'] == selected_source['countryId']:
            site_country = dict(entityId=site_country['entityId'],
                                descriptor=_raster(files, site_country['descriptor']))
        else:
            site_country = None
        for selection_key, transfer_key, layout in (('visualSelection', 'nativeTransfer', LAYOUT),):
            if selection_key not in old:
                continue
            scene = loads_json(read_ref(old[selection_key], files))
            scene.pop('originMode'); scene.pop('originId')
            scene.update(rendererProfile=RENDERER, layoutRevision=layout, origins=origins, siteCountrySource=site_source)
            scene['roles'] = dict(map=scene['roles']['map'], rocket=rocket, siteCountry=site_country)
            feed[selection_key] = put(files, scene)
            feed[transfer_key] = put(files, _index(files, feed[selection_key]))
    else:
        feed['nativeTransfer'] = put(files, _index(files, None))
    cat['visualSelection'] = feed['visualSelection']
    raw = canonical_bytes(cat); feed['catalogDigest'] = sha(raw); feed['catalogPath'] = f'wire3/catalogs/{sha(raw)}.json'
    files[feed['catalogPath']] = raw; files[FEED_PATH] = canonical_bytes(feed)
    files = {path: files[path] for path in closure(files, [FEED_PATH])}
    files = with_text_transport(files)
    validate_artifact(files)
    return files, feed['catalogDigest']


def validate_feed(raw, *, now=None):
    from .wire import validate_current_feed
    return validate_current_feed(raw, now=now)


def _assert_raster(files, binding, expected, *, motion=False):
    require(type(binding) is dict and set(binding) == {'entityId', 'descriptor'}, 'closed role binding')
    descriptor = loads_json(read_ref(binding['descriptor'], files))
    if motion:
        require(set(descriptor) == set(expected) | {'sourceCanvas', 'motionSource'}, 'motion raster grammar')
        require(type(descriptor['schemaVersion']) is int and descriptor['schemaVersion'] == 2
                and descriptor['rendererProfile'] == RENDERER, 'motion raster revision')
    else:
        require(descriptor == expected, 'static role pixels/source unchanged')
    return descriptor


# Successful pixel derivations are process-local, bounded, and never replace
# complete structural/source admission or the publisher's fresh authority checks.
_pixel_validations = OrderedDict()


def _validation_identity(files):
    if type(files) is not dict or not all(type(k) is str and type(v) is bytes for k,v in files.items()):
        return None
    if not 1 <= len(files) <= 256 or sum(map(len,files.values())) > 1048576:
        return None
    executable = shutil.which('rsvg-convert')
    if executable is None:
        return None
    digest = hashlib.sha256()
    def add(raw):
        digest.update(len(raw).to_bytes(8, 'big')); digest.update(raw)
    for name,raw in sorted(files.items()):
        add(name.encode('utf-8')); add(raw)
    try:
        renderer = Path(executable).resolve()
        add(str(renderer).encode())
        with renderer.open('rb') as stream:
            while chunk := stream.read(131072): digest.update(chunk)
        # The loaded producer code is process-local; include current source so
        # any source change in a long-running process invalidates reuse too.
        for path in sorted(Path(__file__).parent.glob('*.py')):
            add(path.name.encode()); add(_read_snapshot(path))
    except (OSError, UnicodeError):
        return None
    return digest.digest()


def validate_artifact(files):
    """Freshly validate the complete artifact; reuse only successful pixels."""
    identity = _validation_identity(files)
    cached = _pixel_validations.get(identity, {}) if identity is not None else {}
    pending = {}
    result = _validate_artifact(files, cached, pending)
    # A changed executable/source while validation ran cannot seed reuse.
    if identity is not None and _validation_identity(files) == identity:
        _pixel_validations[identity] = {**cached, **pending}
        _pixel_validations.move_to_end(identity)
        while len(_pixel_validations) > 4: _pixel_validations.popitem(last=False)
    return result


def _validate_artifact(files, cached, pending):
    """Validate one complete current artifact and its source-derived pixels."""
    require(type(files) is dict and 1 <= len(files) <= 256 and all(type(v) is bytes for v in files.values())
            and sum(map(len, files.values())) <= 1048576, 'complete artifact bound')
    feed = validate_feed(files.get(FEED_PATH))
    catraw = files.get(feed['catalogPath'])
    require(type(catraw) is bytes and len(catraw) <= 4096 and sha(catraw) == feed['catalogDigest'], 'catalog pin')
    cat = loads_json(catraw)
    require(canonical_bytes(cat) == catraw and set(cat) == {'schemaVersion', 'catalogVersion', 'projection', 'entries', 'unresolved', 'visualSelection'}
            and type(cat['schemaVersion']) is int and cat['schemaVersion'] == 3 and cat['catalogVersion'] == feed['catalogRevision']
            and cat['projection'] == 'selected-display-motion-v3' and cat['visualSelection'] == feed['visualSelection']
            and cat['unresolved'] == feed['unresolvedCatalogIds'], 'catalog envelope')
    entries=cat['entries']
    require(type(entries) is dict and not (set(entries) & set(cat['unresolved'])), 'catalog entries')
    from .schedule import StableId, IdKind
    from .wire import _validate_source_position
    from .visual_bridge import validate_ref
    for identity,row in entries.items():
        namespace,kind,token=identity.split(':',2)
        require(kind in ('configuration','organization','site','country'), 'catalog kind')
        StableId(IdKind(kind),namespace,token)
        fields={'kind','name','visual'} | ({'position','sourcePosition','positionMode'} if kind=='site' else set())
        if kind == 'organization' and 'abbrev' in row:
            fields.add('abbrev')
            require(feed['launch'] is not None and identity == feed['launch']['operator_id']
                    and feed['launch'].get('operator_abbrev') is None
                    and type(row['abbrev']) is str and bool(row['abbrev']), 'catalog abbreviation')
        require(type(row) is dict and set(row)==fields and row['kind']==kind
                and (row['name'] is None or type(row['name']) is str), 'catalog row')
        if row['visual'] is not None: validate_ref(row['visual'])
        if kind=='site':
            _validate_source_position(row['sourcePosition'])
            require(row['positionMode'] in ('fixed-source','mobile-reference-no-event')
                    and row['position']==(row['sourcePosition'] if row['positionMode']=='fixed-source' else None), 'catalog site position')
    if feed['launch'] is None:
        require(not entries and not cat['unresolved'] and feed['visualSelection'] is None, 'empty selection catalog')
    for item in feed.get('upcoming', []):
        if 'terminal' in item:
            continue
        site_id = item['site_id']
        ref = item['siteSource']
        if ref is None:
            require(item['sitePosition'] is None, 'upcoming unqualified point')
        else:
            record = source_read(files, ref)
            require(record['type'] == 'site-country-source' and record['siteId'] == site_id
                    and record['catalogSourceDigest'] == feed['catalogSourceDigest'], 'upcoming site source identity')
            selected = deepcopy(record['catalogSelection'])
            assets = selected['dictionaries'].pop('assets')
            validate_catalog_selection(selected, assets, expected_version=feed['catalogRevision'])
            site = selected['dictionaries']['sites'].get(site_id)
            require(selected['roots'] == [site_id] and site is not None, 'upcoming source site')
            from .wire import _source_position
            expected = (None if site['facts'].get('positionMode', 'fixed-source') != 'fixed-source'
                        else _source_position(site['position']))
            require(item['sitePosition'] == expected, 'upcoming point differs from source site')
    first = None
    for selection_key, transfer_key, layout in (('visualSelection', 'nativeTransfer', LAYOUT),):
        if selection_key not in feed:
            continue
        ref = feed[selection_key]
        if ref is None:
            require(feed['launch'] is None, 'missing scene for launch')
        else:
            scene = loads_json(read_ref(ref, files))
            require(scene.get('type') == 'native-scene' and type(scene.get('schemaVersion')) is int and scene['schemaVersion'] == 3
                    and scene.get('rendererProfile') == RENDERER and scene.get('layoutRevision') == layout
                    and set(scene) == {'type','schemaVersion','rendererProfile','layoutRevision','sourceSelection','launchId','modelId','operatorId','siteId','countryId','sourcePosition','position','positionMode','mapDefinitionSha256','mapSource','marker','roles','origins','siteCountrySource'}, 'scene grammar')
            source_raw=read_ref(scene['sourceSelection'], files)
            original = loads_json(source_raw)
            require(canonical_bytes(original)==source_raw, 'canonical source selection')
            require(set(original)=={'type','schemaVersion','rendererVersion','launchId','modelId','operatorId','siteId','countryId','originMode','originId','siteCountryId','roles','gaps'}
                    and original['type']=='native-source-selection'
                    and type(original['schemaVersion']) is int and original['schemaVersion']==3
                    and type(original['rendererVersion']) is int and original['rendererVersion']==1
                    and set(original['roles'])=={'rocket','operator','origin','siteCountry','geography'}
                    and original['gaps']==sorted(k for k,v in original['roles'].items() if v is None), 'source selection grammar')
            launch = feed['launch']
            require(launch is not None, 'scene requires launch')
            for a,b in (('launchId','launch_id'),('modelId','configuration_id'),('operatorId','operator_id'),('siteId','site_id'),('countryId','country_id')):
                require(scene[a] == original[a] == launch[b], 'selected identity')
            require(type(scene['origins']) is dict and set(scene['origins']) == {'model', 'operator'}
                    and type(scene['roles']) is dict and set(scene['roles']) == set(ROLES), 'role grammar')
            from .visual_bridge import _validate_descriptor
            require(set(entries) | set(cat['unresolved']) == {
                original[k] for k in ('modelId','operatorId','siteId','countryId','originId','siteCountryId') if original[k] is not None}, 'selected catalog identities')
            role_ids={'rocket':original['modelId'],'operator':original['operatorId'],'origin':original['originId'],
                      'siteCountry':original['siteCountryId'],'geography':original['siteId']}
            for role,source in original['roles'].items():
                if source is not None:
                    require(set(source)=={'entityId','descriptor'} and source['entityId']==role_ids[role]
                            and source['entityId'] in entries, 'source role identity')
                    desc = _validate_descriptor(source['descriptor'], files, set())
                    if role == 'geography':
                        require(desc['type']=='map' and desc['siteId']==original['siteId']
                                and all(desc[k]==entries[original['siteId']][k] for k in ('position','sourcePosition','positionMode')), 'map selected site')
                    else:
                        require(desc['type']=='sfv' and entries[source['entityId']]['visual']==source['descriptor'], 'catalog asset binding')
            selected_visuals={v['entityId']:v['descriptor'] for role,v in original['roles'].items()
                              if role!='geography' and v is not None}
            require(all(row['visual']==selected_visuals.get(identity) for identity,row in entries.items()), 'unbound catalog visual')
            for kind, key in (('model','modelId'), ('operator','operatorId')):
                source = _assert_origin(files, scene['origins'][kind], scene[key], kind, feed['catalogSourceDigest'], feed['catalogRevision'])
                owner=source['owner']
                if owner is not None:
                    name=owner['facts'].get('fullName') or owner['facts'].get('name')
                    require(scene[key] in entries and entries[scene[key]]['name']==name, 'catalog owner name')
                if kind == 'operator':
                    expected = None if owner is None or launch.get('operator_abbrev') is not None else owner['facts'].get('abbrev')
                    expected = expected if isinstance(expected, str) and expected else None
                    actual = entries.get(scene[key], {}).get('abbrev')
                    require(actual is None or actual == expected, 'catalog operator presentation binding')
            country_record = _assert_site_country(files, scene['siteCountrySource'], original['siteId'], original['siteCountryId'], feed['catalogSourceDigest'], feed['catalogRevision'])
            country_codes = () if country_record is None else (country_record['facts'].get('alpha2'), country_record['facts'].get('alpha3'))
            country_source = original['roles']['siteCountry']
            country_binding = scene['roles']['siteCountry']
            badge = country_source is not None and loads_json(read_ref(country_source['descriptor'], files))['assetId'].startswith('spacefox:asset:country-code-')
            if country_source is None or badge or launch['country_code'] is None or launch['country_code'] not in country_codes or original['siteCountryId'] != original['countryId']:
                require(country_binding is None, 'unmatched site country flag')
            else:
                require(country_binding == dict(entityId=original['siteCountryId'],
                        descriptor=_raster(dict(files), country_source['descriptor'], _cached=cached, _pending=pending)), 'site country raster equality')
            map_source=original['roles']['geography']
            md=None if map_source is None else loads_json(read_ref(map_source['descriptor'],files))
            for a,b in (('sourcePosition','sourcePosition'),('position','position'),('positionMode','positionMode'),
                        ('mapDefinitionSha256','definitionSha256'),('mapSource','source'),('marker','marker')):
                require(scene[a] == (None if md is None else md[b]), 'map provenance')
            for role in ('map','rocket'):
                binding = scene['roles'][role]
                source = original['roles']['geography' if role == 'map' else role]
                if binding is None:
                    require(source is None or role == 'map' and loads_json(read_ref(source['descriptor'],files))['position'] is None, 'missing role')
                    continue
                require(type(binding) is dict and set(binding)=={'entityId','descriptor'}
                        and source is not None and binding['entityId'] == source['entityId'], 'role identity')
                rd = loads_json(read_ref(binding['descriptor'],files))
                source_desc = loads_json(read_ref(source['descriptor'],files))
                require(rd['sourceDescriptor'] == source['descriptor'], 'raster source reference')
                width,height = static.ROLE_CANVAS[role]; channels = 3 if role == 'map' else 4
                base_fields={'type','schemaVersion','rendererProfile','canvas','channels','pixelSha256','sourceDescriptor','sourceSemanticSha256','animation','shards'}
                require(set(rd)==base_fields | ({'sourceCanvas','motionSource'} if role=='rocket' else set())
                        and rd['type']=='raster' and type(rd['schemaVersion']) is int and rd['schemaVersion']==(2 if role=='rocket' else 1)
                        and rd['rendererProfile']==(RENDERER if role=='rocket' else 'SFR1')
                        and canonical_bytes(rd['canvas'])==canonical_bytes([width,height])
                        and type(rd['channels']) is int and rd['channels']==channels
                        and type(rd['shards']) is list and 1 <= len(rd['shards']) <= 32, 'raster shape')
                if role == 'map':
                    require(rd['sourceSemanticSha256'] is None, 'map semantic digest')
                    visuals = static._map_visuals(files,source_desc)
                else:
                    visual,_ = static._asset(files,source['descriptor']); visuals=[visual]
                    require(rd['sourceSemanticSha256'] == source_desc['sha256'], 'visual source digest')
                pixel_key = (role, width, height, hashlib.sha256(canonical_bytes(visuals)).digest())
                pixels = cached.get(pixel_key)
                if pixels is None:
                    pixels,_,_ = static.rasterize(visuals,width,height,opaque=role=='map')
                    pending[pixel_key] = pixels
                if channels == 3:
                    pixels=bytes(c for i,c in enumerate(pixels) if i%4 != 3)
                    pixels,_ = static.map_raster(pixels, source['descriptor'])
                chunks = []
                for pin in rd['shards']:
                    require(type(pin) is dict and set(pin)=={'path','sha256','decodedBytes'}
                            and pin['path']==f'rasters/{pin["sha256"]}.sfr'
                            and type(pin['decodedBytes']) is int and 1 <= pin['decodedBytes'] <= 4096, 'raster shard pin')
                    raw=files.get(pin['path'])
                    require(type(raw) is bytes and len(raw)==pin['decodedBytes'] and sha(raw)==pin['sha256'], 'raster shard bytes')
                    chunks.append(raw)
                require(static.decode_raster(chunks,width,height,channels) == pixels and sha(pixels) == rd['pixelSha256'], 'source pixel equality')
                if role == 'rocket':
                    motion = source_read(files,rd['motionSource'])
                    require(motion['type']=='motion-source' and motion['catalogSourceDigest']==feed['catalogSourceDigest'], 'motion source')
                    require(set(motion)=={'type','schemaVersion','catalogSourceDigest','image'} and type(motion['schemaVersion']) is int and motion['schemaVersion']==1, 'motion grammar')
                    visual = _assert_asset(files,motion['image'])
                    owner = source_read(files,scene['origins']['model']['sourceRecord'])
                    require(owner['owner'] is not None and owner['owner']['references']['visual']==motion['image']['assetId']
                            and owner['catalogSelection']['dictionaries']['assets'][motion['image']['assetId']]==motion['image']['asset'], 'model source binding')
                    require(motion['image']['sourceDescriptor']==source['descriptor'] and canonical_bytes(rd['sourceCanvas'])==canonical_bytes(visual[3])
                            and rd['animation']==motion['image']['asset']['facts'].get('nativeMotion',[0,[]]), 'motion timeline')
                    moved=deepcopy(visual);moved[7]=rd['animation'];validate_visual(moved)
                else:
                    require(canonical_bytes(rd['animation'])==b'[0,[]]', 'static raster')
                    if role == 'operator':
                        owner = source_read(files,scene['origins']['operator']['sourceRecord'])
                        require(owner['owner'] is not None and owner['owner']['references']['badge']==source_desc['assetId'], 'operator source binding')
            if first is None: first=scene
            else:
                require(all(scene[k]==first[k] for k in scene if k not in ('layoutRevision','roles'))
                        and all(scene['roles'][r]==first['roles'][r] for r in ROLES if r!='map'), 'view agreement')
        require(read_ref(feed[transfer_key],files)==canonical_bytes(_index(files,ref)), 'transfer closure')
    logical = {p: raw for p, raw in files.items() if not p.endswith('.txt') and p != 'watch.json'}
    require(set(logical) == closure(logical,[FEED_PATH]), 'complete immutable closure')
    if 'watch.json' in files:
        from .watch_snapshot import matches_accepted_projection
        require(matches_accepted_projection(files['watch.json'], feed, cat), 'watch projection matches feed')
    # Already accepted same-format snapshots may predate HTTP sidecars. If any
    # sidecar is present, require the complete exact set and byte identity. New
    # preparation always adds the complete set, including the final mutable root.
    sidecars = {p: raw for p, raw in files.items() if p.endswith('.txt')}
    if sidecars:
        require(sidecars == {p + '.txt': logical[p] for p in native_transport_paths(logical)}, 'complete byte-identical text transport')
    return feed
