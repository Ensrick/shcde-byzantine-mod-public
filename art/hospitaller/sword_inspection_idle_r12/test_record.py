"""Actual-receipt gate plus corruptions; not a replacement for native/visual QA."""
import argparse
import copy
import json
import unittest
from pathlib import Path

from record import validate


class ReceiptTests(unittest.TestCase):
    reports=None

    def test_actual_receipts(self):
        validate(*self.reports)

    def refuse(self,index,mutate):
        reports=copy.deepcopy(self.reports)
        mutate(reports[index])
        with self.assertRaises((AssertionError,KeyError)):
            validate(*reports)

    def test_stale_candidate(self):
        self.refuse(3,lambda r:r.update(candidate_sha256='stale'))

    def test_source_replaced(self):
        self.refuse(0,lambda r:r.update(source_sha256='wrong'))

    def test_missing_fractional_phase(self):
        self.refuse(2,lambda r:r['joint_samples'].pop(20))

    def test_inverted_elbow(self):
        self.refuse(2,lambda r:r['joint_samples'][100]['anatomy'].update(signed_flex=-20))

    def test_broken_grasp(self):
        self.refuse(2,lambda r:r.update(maximum_mount_error=.1))

    def test_unchecked_glove(self):
        self.refuse(2,lambda r:r['geometry_samples'][10]['glove_selection'].update(triangles=0))

    def test_blade_body_contact(self):
        self.refuse(2,lambda r:next(iter(r['geometry_samples'][10]['sword'].values())).update(body=1))

    def test_frozen_not_raw_native(self):
        self.refuse(2,lambda r:r['frozen_native_error'].update(cloak=.1))

    def test_live_physics(self):
        self.refuse(1,lambda r:r.update(final_live_physics=1))

    def test_missing_bare(self):
        self.refuse(4,lambda r:r.update(states=['clothed']))

    def test_wrong_timing(self):
        self.refuse(4,lambda r:r.update(encoded_duration_ms=4000))

    def test_cached_black_helmet(self):
        self.refuse(4,lambda r:r['panels'][20]['helmet'].update(mean=0,black_fraction=1))

    def test_fake_author_acceptance(self):
        self.refuse(4,lambda r:r.update(author_status='approved'))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    a=p.parse_args()
    root=a.root
    bake=json.loads((root/'cloth_c/bake.json').read_text())
    paths=[Path(bake['body_build']),root/'cloth_c/bake.json',root/'audit_c.json',
           root/'views_c/render.json',root/'media_c/media.json']
    ReceiptTests.reports=[json.loads(path.read_text()) for path in paths]
    unittest.main(argv=['test_record'],verbosity=2)
