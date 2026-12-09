"""Controls for reference-constrained depth and TEAM recovery."""
import struct
import unittest
import zlib

import numpy as np

from native_packet_read import decode
from retained_field_repair import DTYPE, _repair_color


def packet(rgb=(0.25, 0.5, 0.75), alpha=1.0, team=0.5, depth=29106, x=2):
    fields = np.zeros(1, dtype=DTYPE)
    fields["fields"] = np.asarray((*rgb, alpha, team), dtype="<f2").view("<u2")
    fields["depth"] = depth
    compressor = zlib.compressobj(1, zlib.DEFLATED, -15)
    return (struct.pack("<4s6H", b"CLY1", 1, 1, x, 2, 2, 0)
            + compressor.compress(fields.tobytes()) + compressor.flush())


class RepairChecks(unittest.TestCase):
    def test_exact_reference_depth_team_and_original_beauty_words(self):
        reference = packet()
        retained = packet(rgb=(0.5, 0.25, 0.75), depth=29105, team=0.499755859375)
        repaired, counts = _repair_color(reference, retained)
        _, right = decode(repaired)
        self.assertEqual(counts, dict(depth=1, team=1))
        self.assertEqual(right[:8], decode(retained)[1][:8])
        self.assertEqual(right[8:], decode(reference)[1][8:])

    def test_preserves_original_transport_when_no_correction_is_needed(self):
        reference = packet()
        retained = packet(rgb=(0.5, 0.25, 0.75))
        self.assertEqual(_repair_color(reference, retained), (retained, dict(depth=0, team=0)))

    def test_refuses_crop_alpha_and_material_differences(self):
        reference = packet()
        for retained, message in ((packet(x=3), "crop"),
                                  (packet(alpha=0.75), "exact alpha"),
                                  (packet(team=0.25), "half-word"),
                                  (packet(depth=29103), "millimeter"),
                                  (packet(depth=65535), "validity"),
                                  (packet(team=1.25), "packet contract")):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                _repair_color(reference, retained)

    def test_refuses_nonfinite_and_uncovered_inconsistencies(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            _repair_color(packet(), packet(team=np.nan))
        with self.assertRaisesRegex(ValueError, "covered/empty"):
            _repair_color(packet(alpha=0, team=0, depth=65535), packet(alpha=0, team=0, depth=0))


if __name__ == "__main__":
    unittest.main()
