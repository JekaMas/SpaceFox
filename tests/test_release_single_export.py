"""One-export orchestration and variant derivation with fake external ports."""
from contextlib import ExitStack
import hashlib
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from tools import release


class SingleExport(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(prefix='spacefox-single-export-')
        self.addCleanup(temporary.cleanup)
        self.base=Path(temporary.name)
        self.root=self.base/'source'
        (self.root/'watchface').mkdir(parents=True)
        jungle=self.root/'watchface/monkey.jungle'
        jungle.write_text('base.sourcePath = source\nbase.resourcePath = resources\n')
        self.inputs={'watchface/monkey.jungle':release.digest(jungle)}
        self.output=self.base/'release'
        self.iq=self.base/'fixture.iq'
        self.iq.write_bytes(b'IQ fixture external-port bytes')
        self.prgs={name:self.base/(name+'.prg') for name in ('fr165','fr165m')}
        self.context={'profiles':{
            'fr165':{'partNumbers':[{'number':'a'},{'number':'b'}]},
            'fr165m':{'partNumbers':[{'number':'c'}]}}}
        self.members={'manifest.xml':b'''<iq:manifest xmlns:iq="http://www.garmin.com/xml/connectiq">
<iq:application><iq:products><iq:product partNumber="a" filename="a.prg"/>
<iq:product partNumber="b" filename="b.prg"/><iq:product partNumber="c" filename="c.prg"/>
</iq:products></iq:application></iq:manifest>''',
            'a.prg':b'fr165 program','b.prg':b'fr165 program','c.prg':b'fr165m program'}

    def tar(self,argv,**kwargs):
        if argv[1]=='-tf':
            return SimpleNamespace(returncode=0,stdout='\n'.join(self.members)+'\n')
        return SimpleNamespace(returncode=0,stdout=self.members[argv[-1]])

    def test_derivation_requires_all_profile_variants_to_agree(self):
        with patch.object(release.subprocess,'run',side_effect=self.tar):
            release.derive_standalone_programs(self.iq,self.prgs,self.context)
        self.assertEqual(self.prgs['fr165'].read_bytes(),b'fr165 program')
        self.assertEqual(self.prgs['fr165m'].read_bytes(),b'fr165m program')

    def test_divergence_refuses_before_writing_any_standalone(self):
        self.members['b.prg']=b'different variant'
        with patch.object(release.subprocess,'run',side_effect=self.tar):
            with self.assertRaisesRegex(release.ReleaseBlocked,'variants differ'):
                release.derive_standalone_programs(self.iq,self.prgs,self.context)
        self.assertTrue(all(not path.exists() for path in self.prgs.values()))

    def test_missing_profile_or_unexpected_program_refuses(self):
        original=self.members['manifest.xml']
        for change in ('missing','extra'):
            with self.subTest(change=change):
                self.members['manifest.xml']=original
                if change=='missing':
                    self.members['manifest.xml']=original.replace(b'<iq:product partNumber="c" filename="c.prg"/>',b'')
                else:
                    self.members['extra.prg']=b'unexpected'
                with patch.object(release.subprocess,'run',side_effect=self.tar):
                    with self.assertRaises(release.ReleaseBlocked):
                        release.derive_standalone_programs(self.iq,self.prgs,self.context)
                self.members.pop('extra.prg',None)
        self.assertTrue(all(not path.exists() for path in self.prgs.values()))

    def build(self,*,compiler_status=0):
        compiler=self.base/'compiler.jar'
        compiler.write_bytes(b'compiler port')
        profile=self.base/'profile.json'
        profile.write_bytes(b'profile port')
        public=b'public identity port'
        fingerprint=hashlib.sha256(public).hexdigest()
        policy={'application_uuid':'a'*32,'public_key_spki_sha256':fingerprint,'latest_release':None}
        lock={'dependencies':[],'profiles':self.context['profiles'],'compiler_options':['-O','2'],
              'permissions':[],'sdk_version':'pinned-port','sdk_input_sha256':{},'profile_input_sha256':{}}
        context={**self.context,'lock':lock,'java':self.base/'java','compiler':compiler,
                 'sdk':self.base/'sdk','profile':profile,'simulator_profile':profile,'java_version':'11-port'}
        tree=ET.ElementTree(ET.fromstring('''<iq:manifest xmlns:iq="http://www.garmin.com/xml/connectiq">
<iq:application entry="SpaceFoxApp" id="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" version="0.2.23" minApiLevel="4.0.0"/>
</iq:manifest>'''))
        source={'revision':'a'*40,'inputs':self.inputs}

        def compile_export(argv,cwd,timeout):
            self.assertIsNone(timeout)
            self.assertIn('-e',argv)
            self.assertNotIn('-d',argv)
            Path(argv[argv.index('-o')+1]).write_bytes(self.iq.read_bytes())
            return SimpleNamespace(returncode=compiler_status,stdout='compiler port result\n')

        with ExitStack() as stack:
            for name,result in {'source_state':source,'discover_toolchain':context,
                'validate_api_policy':None,'validate_manifest':tree,'identity_policy':policy,
                'public_key':public,'require_combined_peer':None,'inspect_iq':{'scope':'fake signature-inspection port'}}.items():
                stack.enter_context(patch.object(release,name,return_value=result))
            stack.enter_context(patch('tools.generate_native_version.validate',return_value=None))
            stack.enter_context(patch.object(release.subprocess,'run',side_effect=self.tar))
            compile_call=stack.enter_context(patch.object(release,'run',side_effect=compile_export))
            try:
                return release.build_release(self.output,key=self.base/'unused-key-port',root=self.root)
            finally:
                self.assertEqual(compile_call.call_count,1)

    def test_normal_build_invokes_one_unbounded_export_and_retains_packages(self):
        receipt=self.build()
        self.assertEqual([item['kind'] for item in receipt['commands']],['iq'])
        self.assertEqual(set(receipt['packages']),{'fr165','fr165m','iq'})
        self.assertEqual((self.output/'SpaceFox-fr165.prg').read_bytes(),b'fr165 program')
        self.assertEqual((self.output/'SpaceFox-fr165m.prg').read_bytes(),b'fr165m program')
        self.assertTrue((self.output/'release.json').is_file())

    def test_failed_export_retains_failure_and_rejects_artifact(self):
        with self.assertRaisesRegex(release.ReleaseBlocked,'compilation/export failed'):
            self.build(compiler_status=7)
        self.assertTrue((self.output/'FAILED.json').is_file())
        self.assertTrue((self.output/'iq-compile.log').is_file())
        self.assertTrue((self.output/'SpaceFox.iq.rejected').is_file())
        self.assertFalse((self.output/'release.json').exists())
        self.assertFalse(list(self.output.glob('*.prg')))

    def test_productive_signature_inspector_has_no_deadline(self):
        import json
        app=ET.fromstring(self.members['manifest.xml']).find('iq:application',release.NS)
        for product in app.findall('iq:products/iq:product',release.NS):
            product.set('connectIqVersion','4.0.0')
            product.set('sigFormat','rsa-4096')
            product.set('sig2','a'*1024)
        manifest=ET.Element('{http://www.garmin.com/xml/connectiq}manifest')
        manifest.append(app)
        self.members['manifest.xml']=ET.tostring(manifest)
        for profile in self.context['profiles'].values():
            for part in profile['partNumbers']:
                part['connectIQVersion']='4.0.0'
        self.iq.write_bytes(b"7z\xbc\xaf'\x1cfixture")
        public=self.base/'public.spki'
        public.write_bytes(b'public port')
        self.members['dev_key.pub']=public.read_bytes()
        for profile,path in self.prgs.items():
            path.write_bytes(b'fr165 program' if profile=='fr165' else b'fr165m program')
        context={**self.context,'java':self.base/'java','compiler':self.base/'compiler'}

        def inspect(argv,cwd,**kwargs):
            self.assertIsNone(kwargs.get('timeout','DEFAULT'))
            return SimpleNamespace(returncode=0,stdout=json.dumps({'verified_programs':5}))

        with patch.object(release.subprocess,'run',side_effect=self.tar), \
             patch.object(release,'run',side_effect=inspect) as observed:
            result=release.inspect_iq(self.iq,self.prgs,public,context,app,self.base/'Inspector.java')
        self.assertEqual(observed.call_count,1)
        self.assertEqual(result['verified_programs'],5)
