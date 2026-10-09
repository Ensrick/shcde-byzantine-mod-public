"""Evidence-gate regressions using the actual recorded native trial."""
import argparse
import copy
import json
import unittest
from pathlib import Path

from record import gate

DATA=None


class ReceiptGateTests(unittest.TestCase):
    def values(self):
        return copy.deepcopy([DATA['fit'],DATA['preservation'],DATA['contacts'],DATA['renders'],DATA['publication']])

    def test_actual_receipt(self):
        gate(*self.values())

    def test_rejected_r6_is_not_accepted(self):
        data=self.values()
        data[1]['constant_pose_samples'][0].update(data[0]['r7_baseline'])
        with self.assertRaises(AssertionError):
            gate(*data)

    def test_metal_body_contact_is_rejected(self):
        data=self.values()
        next(r for r in data[2]['sword_contacts'].values() if not r['grip_expected'])['body']=1
        with self.assertRaises(AssertionError):
            gate(*data)

    def test_absent_coverage_is_rejected(self):
        for field in ('constant_pose_samples','changed_pose_bones'):
            data=self.values()
            data[1][field]=[]
            with self.subTest(field=field),self.assertRaises(AssertionError):
                gate(*data)

    def test_muted_native_limit_is_rejected(self):
        data=self.values()
        data[0]['r7_native_profile']['mute']=True
        with self.assertRaises(AssertionError):
            gate(*data)

    def test_mismatched_render_source_is_rejected(self):
        data=self.values()
        data[3][0]['source_sha256']='0'*64
        with self.assertRaises(AssertionError):
            gate(*data)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--manifest',type=Path,required=True)
    args=parser.parse_args()
    DATA=json.loads(args.manifest.read_text())
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReceiptGateTests))
    raise SystemExit(not result.wasSuccessful())
