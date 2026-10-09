"""Reject lost coverage, pose drift, contacts and stale identity in real receipts."""
import copy
import json
import unittest
from pathlib import Path

from record import gate

ROOT = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-cloth-shields-r9-20261009')


class ReceiptGate(unittest.TestCase):
    def setUp(self):
        self.records = [json.loads((ROOT/p).read_text()) for p in
            ('shields_c/fit.json','audit_d/audit.json','views_c/render.json','publish_c/checks.json','guard_c.json')]

    def test_actual(self):
        gate(*self.records)

    def rejected(self, index, mutate):
        rows = copy.deepcopy(self.records)
        mutate(rows[index])
        with self.assertRaises(AssertionError):
            gate(*rows)

    def test_lost_shape(self):
        self.rejected(0,lambda r:r['shapes'].pop('medieval_heater'))

    def test_wrong_candidate(self):
        self.rejected(2,lambda r:r.update(source_sha256='stale'))

    def test_empty_region(self):
        self.rejected(1,lambda r:r['candidate_mantle']['Left']['region'].update(vertices=0))

    def test_arm_clip(self):
        self.rejected(1,lambda r:r['candidate_mantle']['Right'].update(crossings=1))

    def test_pose_changed(self):
        self.rejected(1,lambda r:r['static_samples'][0].update(pose_delta=.01))

    def test_shield_clip(self):
        self.rejected(1,lambda r:r['static_samples'][0]['contacts'].update(Helmet=1))

    def test_lost_frame(self):
        self.rejected(1,lambda r:r['static_samples'].pop())

    def test_mutated_mesh(self):
        self.rejected(1,lambda r:r['changed_original_assets']['meshes'].append('Foot R1 | body'))

    def test_cropped_render(self):
        self.rejected(3,lambda r:r['panels'][0].update(margin=0))

    def test_native_limits_changed(self):
        self.rejected(4,lambda r:r.update(constraint_and_IK_configuration_preserved=False))


if __name__ == '__main__':
    unittest.main()
