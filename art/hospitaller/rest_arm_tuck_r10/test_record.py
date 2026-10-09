"""Reject missing, stale, empty or colliding static evidence."""
import importlib.util
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('record_r10',HERE/'record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)
ROOT = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-arm-tuck-r10-20261009')


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.fit,self.render,self.publish = [json.loads(p.read_text()) for p in
            (ROOT/'candidate_e/fit.json',ROOT/'views_e/render.json',ROOT/'publish_e/checks.json')]

    def test_complete_static_evidence(self):
        record.validate(self.fit,self.render,self.publish)

    def rejected(self):
        with self.assertRaises(AssertionError):
            record.validate(self.fit,self.render,self.publish)

    def test_stale_render(self):
        self.render['source_sha256'] = 'wrong'
        self.rejected()

    def test_missing_phase(self):
        self.fit['static_samples'].pop()
        self.rejected()

    def test_empty_arm(self):
        self.fit['static_samples'][0]['contacts']['mantle']['Right']['selection']['triangles'] = 0
        self.rejected()

    def test_sword_cloth_collision(self):
        row = next(iter(self.fit['static_samples'][0]['contacts']['sword'].values()))
        row['R9 | posed static mantle'] = 1
        self.rejected()

    def test_weakened_constraints(self):
        self.fit['original_constraints_IK_preserved'] = False
        self.rejected()

    def test_detached_collision_hulls(self):
        self.fit['native_right_collision_proxy_mounts_preserved'] = False
        self.rejected()

    def test_excessive_wrist(self):
        self.fit['static_samples'][0]['measured']['wrist_bend'] = 80
        self.rejected()

    def test_missing_shield(self):
        self.fit['static_samples'][0]['shields'].pop('triangular_kite')
        self.rejected()

    def test_unframed_preview(self):
        self.publish['panels'][0]['margin'] = 0
        self.rejected()


if __name__ == '__main__':
    unittest.main()
