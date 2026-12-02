"""MIT. Real pack/identity boundary and source-bound browser size acceptance."""
import copy
import binascii
import json
import subprocess
import tempfile
import shutil
import struct
from pathlib import Path
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zlib

from tools.build_rocket_pack import PACK, manifest, validate_registry
from tools.rocket_pack_audit import accept, audit_pack, load_bound, png_alpha
from tools.spacefox.native_profile import png_pixels


class PngResourceBoundary(unittest.TestCase):
    maxDiff = None

    @staticmethod
    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data
                + struct.pack('>I', binascii.crc32(kind + data) & 0xffffffff))

    def image(self, *, compression=0, duplicate_header=False, end=True, trailing_stream=False, extra_pixel=False):
        header = self.chunk(b'IHDR', struct.pack('>IIBBBBB', 2, 1, 8, 6, compression, 0, 0))
        scan = b'\x00\xff\xff\xff\xff\x00\x00\x00\x00' + (b'\x00' if extra_pixel else b'')
        compressed = zlib.compress(scan)
        if trailing_stream:
            compressed += zlib.compress(b'unchecked stream')
        return (b'\x89PNG\r\n\x1a\n' + header + (header if duplicate_header else b'')
                + self.chunk(b'IDAT', compressed) + (self.chunk(b'IEND', b'') if end else b''))

    def test_exact_png_grammar_refuses_missing_end_duplicate_header_and_trailing_stream(self):
        self.assertEqual(png_alpha(self.image()), (2, 1))
        defects = [dict(end=False), dict(duplicate_header=True), dict(compression=1), dict(trailing_stream=True)]
        for defect in defects:
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                png_alpha(self.image(**defect))

    def test_inflate_uses_the_declared_canvas_bound(self):
        with patch('zlib.decompress', side_effect=AssertionError('unbounded PNG inflate')):
            self.assertEqual(png_alpha(self.image()), (2, 1))
            with self.assertRaisesRegex(ValueError, 'inflate|scanline'):
                png_alpha(self.image(extra_pixel=True))

    def test_native_decoder_refuses_incomplete_or_contradictory_chunks(self):
        self.assertEqual(png_pixels(self.image())[:2], (2, 1))
        header_end = 8 + 12 + 13
        original = self.image()
        crc = bytearray(original)
        crc[-1] ^= 1
        data = zlib.compress(b'\x00\xff\xff\xff\xff\x00\x00\x00\x00')
        interrupted = (original[:header_end] + self.chunk(b'IDAT', data[:2])
                       + self.chunk(b'tEXt', b'key\x00value') + self.chunk(b'IDAT', data[2:])
                       + self.chunk(b'IEND', b''))
        defects = [self.image(end=False), self.image(duplicate_header=True), self.image(trailing_stream=True),
                   self.image(extra_pixel=True), original[:-1], bytes(crc), original + b'trailing', interrupted,
                   original[:header_end] + self.chunk(b'tRNS', b'\x00' * 6) + original[header_end:],
                   original[:header_end] + self.chunk(b'text', b'') + original[header_end:],
                   original[:header_end] + self.chunk(b'\xffEXt', b'') + original[header_end:]]
        for index, invalid in enumerate(defects):
            with self.subTest(case=index), self.assertRaises(ValueError):
                png_pixels(invalid)

    def test_single_byte_deletion_and_bit_flip_refuse_at_every_source_position(self):
        original = self.image()
        for index in range(len(original)):
            flipped = bytearray(original)
            flipped[index] ^= 0x80
            mutations = (original[:index] + original[index + 1:], bytes(flipped))
            for operation, invalid in zip(('delete', 'flip'), mutations):
                with self.subTest(position=index, operation=operation), self.assertRaises(ValueError):
                    png_pixels(invalid)


def identity(inputs, catalog=None):
    code = "const fs=require('fs'),a=require('./prototype/rocket-models/core.js');const d=JSON.parse(fs.readFileSync(0,'utf8'));a.validate(d.catalog);process.stdout.write(JSON.stringify(d.inputs.map(x=>a.resolve(d.catalog,x))));"
    c = catalog or json.loads((PACK / 'catalog.json').read_text())
    r = subprocess.run(['node', '-e', code], input=json.dumps({'catalog': c, 'inputs': inputs}),
                       text=True, capture_output=True, check=True)
    return json.loads(r.stdout)


class RocketPackTest(unittest.TestCase):
    maxDiff = None

    def test_pack_positive(self):
        c = audit_pack()
        self.assertEqual(len(c['models']), 6)
        self.assertEqual(len({m['svg']['sha256'] for m in c['models']}), 6)
        self.assertEqual(len({m['png']['sha256'] for m in c['models']}), 6)
        for mid, part, count in [('falcon-heavy', 'side-core', 2), ('ariane-62', 'booster', 2), ('ariane-64', 'booster', 4)]:
            entry = next(m for m in c['models'] if m['id'] == mid)
            root = ET.parse(PACK / entry['svg']['path']).getroot()
            self.assertEqual(len(root.findall(".//*[@data-part='" + part + "']")), count)

    def test_pack_negative(self):
        source = json.loads((PACK / 'registry.source.json').read_text())
        for fault in ('rights', 'reference', 'alias', 'origin', 'anchor'):
            data = copy.deepcopy(source)
            if fault == 'rights': data['models'][0]['license'] = 'unknown'
            elif fault == 'reference': data['models'][0]['file'] = '../outside.svg'
            elif fault == 'alias': data['models'][1]['aliases'].append('Falcon 9')
            elif fault == 'origin': data['models'][0]['originCode'] = 'XX'
            else: data['models'][0]['anchors']['company'][0] = 100
            with self.subTest(fault=fault), self.assertRaises(ValueError): validate_registry(data)
        raw = bytearray((PACK / 'png/falcon-9.png').read_bytes()); raw[-5] ^= 1
        with self.assertRaises(ValueError): png_alpha(raw)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'pack'
            shutil.copytree(PACK, target)
            path = target / 'svg/falcon-9.svg'; path.write_text(path.read_text() + '\n')
            with self.assertRaises(ValueError): manifest(source, target)

    def test_identity_positive(self):
        fixtures = [
            ({'rocketName': 'Falcon 9 Block 5', 'operatorName': 'SpaceX', 'launchCountryCode': 'NZ'}, ('falcon-9', 'company-spacex', 'flag-us')),
            ({'rocketName': 'Falcon Heavy', 'operatorName': 'SpaceX'}, ('falcon-heavy', 'company-spacex', 'flag-us')),
            ({'rocketName': 'Electron', 'operatorName': 'Rocket Lab', 'launchCountryCode': 'US'}, ('electron', 'company-rocket-lab', 'flag-nz')),
            ({'rocketName': 'Electron', 'operatorName': 'Rocket Lab', 'originMode': 'operator'}, ('electron', 'company-rocket-lab', 'flag-us')),
            ({'rocketName': 'Ariane 64', 'operatorName': 'Arianespace'}, ('ariane-64', 'company-arianespace', 'flag-europe')),
            ({'rocketName': 'Ariane 62', 'operatorName': 'Arianespace', 'originMode': 'operator'}, ('ariane-62', 'company-arianespace', 'flag-fr'))]
        results = identity([f[0] for f in fixtures])
        self.assertEqual([(r['modelId'], r['companyId'], r['countryId']) for r in results], [f[1] for f in fixtures])
        c = audit_pack(); extra = copy.deepcopy(c['models'][0]); extra.update(id='new-explicit-model', aliases=['New Explicit Model']); c['models'].append(extra)
        self.assertEqual(identity([{'rocketName': 'New Explicit Model'}], c)[0]['modelId'], 'new-explicit-model')

    def test_identity_refuses_cross_category_resource_aliases(self):
        catalog = json.loads((PACK / 'catalog.json').read_text())
        self.assertEqual(identity([{'rocketName': 'Falcon 9'}], catalog)[0]['modelId'], 'falcon-9')
        for left, right in [('models', 'companies'), ('models', 'countries'), ('companies', 'countries')]:
            mutated = copy.deepcopy(catalog)
            mutated[right][0]['id'] = mutated[left][0]['id']
            with self.subTest(left=left, right=right), self.assertRaises(subprocess.CalledProcessError):
                identity([], mutated)

    def test_identity_refuses_non_string_ids_and_property_key_coercion(self):
        catalog = json.loads((PACK / 'catalog.json').read_text())
        self.assertEqual(identity([{'rocketName': 'Falcon 9'}], catalog)[0]['modelId'], 'falcon-9')
        for group in ('models', 'companies', 'countries'):
            for value in (True, 1, 1.5, {}, []):
                mutated = copy.deepcopy(catalog)
                mutated[group][0]['id'] = value
                with self.subTest(group=group, value=value), self.assertRaises(subprocess.CalledProcessError):
                    identity([], mutated)
        mutated = copy.deepcopy(catalog)
        mutated['models'][0]['id'] = 1
        mutated['countries'][0]['id'] = '1'
        with self.assertRaises(subprocess.CalledProcessError):
            identity([], mutated)

    def test_identity_negative(self):
        fixtures = [
            ({'rocketName': 'Falcon 9 turbo', 'operatorName': ''}, ('generic', None, None)),
            ({'rocketName': 'Ariane 6', 'operatorName': ''}, ('generic', None, None)),
            ({'rocketName': 'Falcon 9', 'operatorName': 'Unknown'}, ('falcon-9', None, 'flag-us')),
            ({'rocketName': 'Falcon 9', 'operatorName': 'Unknown', 'originMode': 'operator'}, ('falcon-9', None, None)),
            ({'rocketName': 'Unknown', 'operatorName': 'SpaceX'}, ('generic', 'company-spacex', None))]
        results = identity([f[0] for f in fixtures])
        self.assertEqual([(r['modelId'], r['companyId'], r['countryId']) for r in results], [f[1] for f in fixtures])
        with self.assertRaises(subprocess.CalledProcessError): identity([{'originMode': 'launch-pad'}])

    def test_layout_positive(self):
        data = load_bound()
        for row in data['rows']:
            if row['variant'] != 'oversize':
                with self.subTest(size=row['variant'], scene=row['scene'], origin=row['originMode']): self.assertTrue(accept(row, data['recordedCatalog'], data['recordedAssetRoot']))

    def test_layout_negative(self):
        data = load_bound()
        for row in data['rows']:
            if row['variant'] == 'oversize':
                with self.subTest(scene=row['scene']), self.assertRaises(ValueError): accept(row, data['recordedCatalog'], data['recordedAssetRoot'])
        source = next(r for r in data['rows'] if r['variant'] == 'large' and r['rocket']['marks'])
        for fault in ('model', 'country', 'mark', 'position', 'body'):
            row = copy.deepcopy(source)
            if fault == 'model': row['rocket']['identity']['modelId'] = 'electron'
            elif fault == 'country': row['rocket']['identity']['countryId'] = 'flag-nz'
            elif fault == 'mark': row['rocket']['marks'].pop()
            elif fault == 'position': row['rocket']['marks'][0]['box']['x'] = 350
            else: row['rocket']['marks'][0]['box']['x'] = row['rocket']['box']['x'] + 1
            with self.subTest(fault=fault), self.assertRaises(ValueError): accept(row, data['recordedCatalog'], data['recordedAssetRoot'])
