"""Regression checks against this correction's real receipts, not synthetic approval."""
import copy
import json
import unittest
from pathlib import Path

from record import gate


class ReceiptGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record=json.loads((Path(__file__).parent/'manifest.json').read_text())

    def receipts(self):
        return [copy.deepcopy(self.record[k]) for k in ('fit','preservation','contacts','renders','publication')]

    def test_actual_receipts(self):
        gate(*self.receipts())

    def test_old_roll_is_rejected(self):
        parts=self.receipts()
        parts[1]['constant_pose_samples'][0]['wrist_twist']=-74.2
        with self.assertRaises(AssertionError):
            gate(*parts)

    def test_backward_blade_is_rejected(self):
        parts=self.receipts()
        parts[1]['constant_pose_samples'][0]['blade_forward']=-.8
        with self.assertRaises(AssertionError):
            gate(*parts)

    def test_empty_sample_coverage_is_rejected(self):
        parts=self.receipts()
        parts[1]['constant_pose_samples']=[]
        with self.assertRaises(AssertionError):
            gate(*parts)

    def test_stale_render_is_rejected(self):
        parts=self.receipts()
        parts[3][0]['source_sha256']=parts[0]['r8_source_sha256']
        with self.assertRaises(AssertionError):
            gate(*parts)

    def test_metal_glove_contact_is_rejected(self):
        parts=self.receipts()
        parts[2]['sword_contacts']['Foot R6 | Guard_low']['glove']=1
        with self.assertRaises(AssertionError):
            gate(*parts)

    def test_native_limit_change_is_rejected(self):
        parts=self.receipts()
        parts[1]['native_elbow_profile']['mute']=True
        with self.assertRaises(AssertionError):
            gate(*parts)

    def test_sword_cape_contact_is_rejected(self):
        parts=self.receipts()
        parts[1]['sword_garment_contacts']['Foot R6 | Blade_low']['cloak']=1
        with self.assertRaises(AssertionError):
            gate(*parts)


if __name__=='__main__':
    unittest.main()
