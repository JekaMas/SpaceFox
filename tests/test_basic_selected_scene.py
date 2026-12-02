"""Current marker pixel assertions with literal resource samples.

The obsolete default selected-scene SDK recipe is preserved in the complete
code-audit retirement evidence. Current scene/runtime guarantees use the mapped
source-bound native runner and existing producer/context/resource controls.
"""
from pathlib import Path
import unittest
from tools.spacefox.native_profile import png_pixels

ROOT = Path(__file__).resolve().parents[1]


def pixel(data, width, x, y):
    return tuple(data[(y * width + x) * 4 : (y * width + x) * 4 + 3])


def marker(test, data, width, center):
    # Independent literals from accepted ring24. Garmin native framebuffer is
    # quantized RGB; permitted channel error is four levels for each RGB component.
    for dx, dy, wanted in [
        (0, 0, (255, 209, 102)),
        (7, 0, (5, 10, 17)),
        (0, 7, (5, 10, 17)),
        (10, 0, (247, 249, 252)),
        (0, 10, (247, 249, 252)),
    ]:
        actual = pixel(data, width, center[0] + dx, center[1] + dy)
        test.assertEqual(len(actual), 3, "marker RGB sample is incomplete")
        test.assertTrue(
            all(abs(a - b) <= 4 for a, b in zip(actual, wanted)),
            (dx, dy, actual, wanted),
        )


class NativeMarkerPixelsTest(unittest.TestCase):
    def test_current_marker_resource_keeps_literal_samples(self):
        width, height, data = png_pixels((ROOT/'watchface/resources/drawables/LaunchMarker.png').read_bytes())
        self.assertEqual((width, height), (28, 28))
        marker(self, data, width, (14, 14))

    def test_marker_rejects_missing_channels(self):
        for data in (b'', b'\x00' * 4):
            with self.subTest(bytes=len(data)), self.assertRaises(AssertionError):
                marker(self, data, 28, (14, 14))

    def test_marker_rejects_wrong_anchor_and_corrupt_center(self):
        width, _, data = png_pixels((ROOT/'watchface/resources/drawables/LaunchMarker.png').read_bytes())
        with self.assertRaises(AssertionError):
            marker(self, data, width, (0, 0))
        damaged = bytearray(data)
        offset = (14*width+14)*4
        damaged[offset:offset+3] = b'\0\0\0'
        with self.assertRaises(AssertionError):
            marker(self, damaged, width, (14, 14))


if __name__ == "__main__":
    unittest.main()
