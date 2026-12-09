"""Exercise the actual normalized packer against the proposed scalar observer."""
from types import SimpleNamespace
import unittest

import numpy as np

from native_packet import encode
from phase1_team_observer import PhaseOneTeamObserver


class PhaseOneTeamObserverChecks(unittest.TestCase):
    def fixtures(self):
        entry = "shield_10_black__face_4"
        fields = SimpleNamespace(rgba=np.ones((1, 1, 4), np.float32),
            aid=np.full((1, 1), 14.286, np.float32), weight=np.full((1, 1), .5, np.float32),
            team=np.full((1, 1), .243, np.float32))
        for array in vars(fields).values():
            array.flags.writeable = False
        plan = SimpleNamespace(width=1, height=1, placements=[(entry, 0, 0)])
        return entry, fields, plan, {entry: (382, 321, 1, 1)}

    def test_observed_ratio_matches_actual_packer(self):
        entry, fields, plan, boxes = self.fixtures()
        observer = PhaseOneTeamObserver(entry, plan, boxes, np, action="lance_walk", source_frame=1)
        observer.observe(fields)
        packet, _ = encode(fields.rgba, fields.aid / fields.weight, fields.team / fields.weight,
                           (382, 321), original_facing_groups=True)
        result = observer.finish(packet)
        self.assertEqual(result["native_xy"], [382, 321])
        self.assertEqual(result["stored_depth_mm"], 28572)
        self.assertNotEqual(result["raw_team_bits"], result["normalized_team_bits"])

        other, _ = encode(fields.rgba, fields.aid / fields.weight, fields.team, (382, 321))
        with self.assertRaisesRegex(ValueError, "actual encoded word"):
            observer.finish(other)
        with self.assertRaisesRegex(ValueError, "One observation"):
            observer.observe(fields)

    def test_wrong_frame_and_wrong_crop_fail_closed(self):
        entry, fields, plan, boxes = self.fixtures()
        with self.assertRaisesRegex(ValueError, "source frame 1"):
            PhaseOneTeamObserver(entry, plan, boxes, np, action="lance_walk", source_frame=True)
        boxes[entry] = (0, 0, 1, 1)
        with self.assertRaisesRegex(ValueError, "outside"):
            PhaseOneTeamObserver(entry, plan, boxes, np, action="lance_walk", source_frame=1)


if __name__ == "__main__":
    unittest.main()
