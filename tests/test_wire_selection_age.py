"""Selection-age ordering at the current producer/native admission boundary."""
import copy
import json
from pathlib import Path
import unittest

from tools.spacefox.catalog import canonical_bytes
from tools.spacefox.wire import validate_current_feed

ROOT = Path(__file__).resolve().parents[1]


class SelectionAgeAdmission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        packets = json.loads((ROOT / 'tests/fixtures/watch_refresh_cache/packets.json').read_bytes())
        cls.selected = json.loads(packets['packets']['initial'])
        unresolved = json.loads((ROOT / 'tests/fixtures/watch_refresh_cache/unresolved.json').read_bytes())
        cls.empty = json.loads(unresolved['empty1'])

    def test_selected_launch_requires_a_traversal_epoch(self):
        feed = copy.deepcopy(self.selected)
        feed['publisher']['selectionValidatedUtc'] = None
        with self.assertRaisesRegex(ValueError, 'lacks traversal validation'):
            validate_current_feed(canonical_bytes(feed))

    def test_page_epochs_and_empty_selection_remain_valid(self):
        source = self.selected['launch']['source_validated_utc']
        # A traversal spans several observations. Its oldest page epoch may
        # precede an individually newer launch without invalidating that launch.
        for epoch in (source - 1, source, source + 1):
            with self.subTest(epoch=epoch):
                feed = copy.deepcopy(self.selected)
                feed['publisher']['selectionValidatedUtc'] = epoch
                self.assertEqual(validate_current_feed(canonical_bytes(feed))['publisher']['selectionValidatedUtc'], epoch)
        empty = copy.deepcopy(self.empty)
        empty['publisher']['selectionValidatedUtc'] = None
        self.assertIsNone(validate_current_feed(canonical_bytes(empty))['launch'])

    def test_source_age_uses_the_supplied_clock(self):
        source = self.selected['launch']['source_validated_utc']
        feed = copy.deepcopy(self.selected)
        feed['publisher']['selectionValidatedUtc'] = source - 2
        with self.assertRaisesRegex(ValueError, 'source validation cannot be in the future'):
            validate_current_feed(canonical_bytes(feed), now=source - 1)

if __name__ == '__main__':
    unittest.main()
