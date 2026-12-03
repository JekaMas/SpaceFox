"""MIT. File integrity, transparent PNG decoding and actual browser rocket-fit audit."""
import hashlib
import json
import xml.etree.ElementTree as ET

from tools.build_rocket_pack import PACK, manifest, validate_registry
from tools.spacefox.native_profile import png_pixels
from tools.focus_audit import ROOT, qualify_recorded_sources, geography, layout, require

EVIDENCE = ROOT / 'openspec/changes/prepare-model-rocket-assets/evidence/browser.json'


def png_alpha(raw, require_transparency=True):
    width, height, pixels = png_pixels(raw, maximum_size=160, rgba_only=True)
    alpha = pixels[3::4]
    require(any(value > 0 for value in alpha), 'empty asset')
    require(not require_transparency or any(value == 0 for value in alpha), 'nontransparent model/mark')
    return width, height


def audit_pack():
    source = json.loads((PACK / 'registry.source.json').read_text())
    validate_registry(source)
    c = json.loads((PACK / 'catalog.json').read_text())
    require(c == manifest(source), 'manifest drift')
    for group in ('models', 'companies', 'countries'):
        for item in c[group]:
            require(list(png_alpha((PACK / item['png']['path']).read_bytes(), group != 'countries')) == item['exportSize'], 'PNG size')
            if group == 'models':
                require(list(png_alpha((PACK / item['decoratedPreview']['png']['path']).read_bytes())) == item['exportSize'],
                        'decorated PNG size')
    return c


def load_bound():
    data = json.loads(EVIDENCE.read_text())
    qualify_recorded_sources(data)
    require(len(data['rows']) == 56, 'incomplete observation count')
    scenes = [s['id'] for s in data['sourceScenes']]
    source_scenes = [*json.loads((ROOT / 'prototype/composition/scenes.json').read_text()),
                     *json.loads((ROOT / 'prototype/composition/additional-scenes.json').read_text())]
    require(data['sourceScenes'] == source_scenes and len(scenes) == len(set(scenes)) == 14, 'scene source drift')
    expected = {(v, s, 'rocket') for v in ('medium', 'large', 'oversize') for s in scenes}
    expected |= {('large', s, 'operator') for s in scenes}
    require({(r['variant'], r['scene'], r['originMode']) for r in data['rows']} == expected, 'missing/duplicate observation')
    for row in data['rows']:
        source = next(s for s in source_scenes if s['id'] == row['scene'])
        for key in ('fixture', 'fields', 'clock', 'countdown', 'flags'):
            require(row['fixture'][key] == source[key], 'source fixture changed: ' + key)
        require(row['fixture']['originMode'] == row['originMode'], 'origin input mismatch')
    source = data['sourceApplicability']['sources']['assets/rocket-pack/catalog.json']['container']
    data['recordedCatalog'] = json.loads((ROOT / source).read_text())
    data['recordedAssetRoot'] = ROOT / 'openspec/changes/audit-all-code-state-memory/evidence/browser-resources/historical-rocket-pack'
    control = data['retainedControl']
    require(hashlib.sha256((ROOT / control['file']).read_bytes()).hexdigest() == control['sha256'], 'control drift')
    return data


def accept(row, catalog=None, svg_root=PACK):
    layout(row)
    geography(row)
    identity = row['rocket']['identity']
    names = {'Falcon 9': 'falcon-9', 'Falcon 9 Block 5': 'falcon-9', 'Electron': 'electron', 'Ariane 62': 'ariane-62'}
    companies = {'SpaceX': 'company-spacex', 'Rocket Lab': 'company-rocket-lab', 'Arianespace': 'company-arianespace'}
    model = names.get(row['fixture']['fixture']['rocket']['full'], 'generic')
    company = companies.get(row['fixture']['fixture']['operator']['full'])
    origin = ({'falcon-9': 'flag-us', 'electron': 'flag-nz', 'ariane-62': 'flag-europe'}.get(model)
              if row['originMode'] == 'rocket' else
              {'company-spacex': 'flag-us', 'company-rocket-lab': 'flag-us', 'company-arianespace': 'flag-fr'}.get(company))
    require(identity['modelId'] == model and identity['companyId'] == company and identity['countryId'] == origin,
            'wrong visible identity')
    expected = {('company', company)} if company else set()
    if origin:
        expected.add(('country', origin))
    require({(m['role'], m['asset']) for m in row['rocket']['marks']} == expected
            and len(row['rocket']['marks']) == len(expected), 'missing/false body mark')
    art = row['rocket']['box']
    if catalog is None:
        catalog = json.loads((PACK / 'catalog.json').read_text())
    model_entry = next(m for m in catalog['models'] if m['id'] == model)
    svg_bytes = (svg_root / model_entry['svg']['path']).read_bytes()
    require(hashlib.sha256(svg_bytes).hexdigest() == model_entry['svg']['sha256'], 'rocket geometry source drift')
    svg = ET.fromstring(svg_bytes)
    vx, vy, vw, vh = map(float, svg.get('viewBox').split())
    scale = min(art['w'] / vw, art['h'] / vh)
    bx, by, bw, bh = model_entry['bodyArea']
    body = {'x': art['x'] + (art['w'] - vw * scale) / 2 + (bx - vx) * scale,
            'y': art['y'] + (art['h'] - vh * scale) / 2 + (by - vy) * scale,
            'w': bw * scale, 'h': bh * scale}
    for mark in row['rocket']['marks']:
        b = mark['box']
        require(b['x'] >= art['x'] and b['y'] >= art['y'] and b['x'] + b['w'] <= art['x'] + art['w']
                and b['y'] + b['h'] <= art['y'] + art['h'], 'mark outside rocket')
        require(b['x'] >= body['x'] - .05 and b['y'] >= body['y'] - .05
                and b['x'] + b['w'] <= body['x'] + body['w'] + .05
                and b['y'] + b['h'] <= body['y'] + body['h'] + .05, 'mark outside registered body')
    return True
