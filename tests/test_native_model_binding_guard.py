"""Exercise maintained model readers before expensive catalog or pixel operations."""
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from tests import test_reviewed_model_bindings as reviewed
from tests import test_rocket_source_proportions as proportions

ROOT = Path(__file__).resolve().parents[1]
MODEL_SOURCE = ROOT / 'watchface/source/generated/NativeModels.mc'


def duplicate_first_return(source, identity):
    row = re.search(r'id\.equals\("' + re.escape(identity)
                    + r'"\)\)\{return Rez\.Drawables\.(BundledModel\d+);\}', source)
    if row is None:
        raise AssertionError('missing current model witness: ' + identity)
    alternative = next(resource for resource in re.findall(r'Rez\.Drawables\.(BundledModel\d+)', source)
                       if resource != row.group(1))
    duplicate = row.group(0).replace(row.group(1), alternative)
    return source[:row.start()] + duplicate + 'if(' + source[row.start():]


class NativeModelBindingGuards(unittest.TestCase):
    def source_reader(self, changed):
        original = Path.read_text

        def read(path, *args, **kwargs):
            return changed if path == MODEL_SOURCE else original(path, *args, **kwargs)

        return read

    def test_proportion_guards_refuse_duplicate_before_decoding(self):
        source = MODEL_SOURCE.read_text()
        for method, identity in (
                ('test_radial_boosters_form_one_attached_stack', 'll2:configuration:15'),
                ('test_primary_launch_envelopes', 'll2:configuration:164')):
            changed = duplicate_first_return(source, identity)
            with self.subTest(method=method), patch.object(Path, 'read_text',
                    self.source_reader(changed)), patch.object(proportions, 'png_pixels',
                    side_effect=AssertionError('pixel decoder boundary reached')) as pixels:
                case = proportions.PublishedRocketProportions(method)
                with self.assertRaisesRegex(AssertionError, 'duplicate native model identity'):
                    getattr(case, method)()
                pixels.assert_not_called()

    def test_reviewed_setup_refuses_duplicate_before_catalog(self):
        changed = duplicate_first_return(MODEL_SOURCE.read_text(), 'll2:configuration:17')

        class BindingProbe(reviewed.ReviewedModelBindings):
            pass

        with patch.object(Path, 'read_text', self.source_reader(changed)), patch.object(
                reviewed, 'build_catalog', return_value={}) as build:
            with self.assertRaisesRegex(AssertionError, 'duplicate native model identity'):
                BindingProbe.setUpClass()
            build.assert_not_called()

    def test_shared_parser_preserves_current_unique_and_ignores_comments(self):
        from tests.model_binding_support import native_model_bindings

        source = MODEL_SOURCE.read_text()
        pairs = re.findall(r'id\.equals\("([^"]+)"\)\)\{return Rez\.Drawables\.(BundledModel\d+);\}', source)
        self.assertGreater(len(pairs), 0)
        self.assertEqual(list(native_model_bindings(source).items()), pairs)
        fake = 'if(id.equals("' + pairs[0][0] + '")){return Rez.Drawables.BundledModel999999;}'
        for comment in ('// ' + fake, '/* ' + fake + ' */'):
            with self.subTest(comment=comment):
                self.assertEqual(list(native_model_bindings(source + '\n' + comment).items()), pairs)


if __name__ == '__main__':
    unittest.main()
