"""Promotion-guard rejection tests only; not substitute 3D/anatomical evidence."""
import copy
import json
import unittest
from pathlib import Path

from record import validate_audit


class RecordGateTests(unittest.TestCase):
    def setUp(self):
        self.audit=json.loads((Path(__file__).parent/'manifest.json').read_text())['audit']

    def test_actual_record_passes(self):
        validate_audit(self.audit)

    def test_contacts_and_floor_rejected(self):
        for kind in ('shield_body','shield_helmet','floor','cloth'):
            with self.subTest(kind=kind):
                trial=copy.deepcopy(self.audit)
                if kind=='floor':
                    trial['sword_lowest_z']=-.01
                elif kind=='cloth':
                    trial['garment_surfaces']['cloak']['shield_crossings']=1
                else:
                    trial['contacts'][kind]=1
                with self.assertRaises(AssertionError):
                    validate_audit(trial)

    def test_empty_regions_or_wrong_scale_rejected(self):
        for kind in ('arm','cloth','scale'):
            with self.subTest(kind=kind):
                trial=copy.deepcopy(self.audit)
                if kind=='arm':
                    trial['forearm_torso_selectors']['Left']['triangles']=0
                elif kind=='cloth':
                    trial['garment_surfaces']={}
                else:
                    first=next(iter(trial['actual_entire_sword_scale_ratios']))
                    trial['actual_entire_sword_scale_ratios'][first]=[1,1,1]
                with self.assertRaises(AssertionError):
                    validate_audit(trial)


if __name__=='__main__':
    unittest.main()
