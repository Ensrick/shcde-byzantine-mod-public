"""Receipt acceptance/refusal tests; native geometry tests are separate evidence."""
import argparse
import copy
import unittest
from pathlib import Path

from record import load, validate


def records(root):
    result = dict(baseline=load(root/'catch_baseline.json'))
    for kind,cloth in (('quiet','quiet_cloth_b'),('inspection','inspection_cloth_a')):
        result[kind] = dict(bake=load(root/cloth/'bake.json'),
            audit=load(root/('quiet_audit_b.json' if kind=='quiet' else 'inspection_audit_a.json')),
            catch=load(root/('catch_quiet_b.json' if kind=='quiet' else 'catch_inspection.json')),
            frozen=load(root/('frozen_quiet_b.json' if kind=='quiet' else 'frozen_inspection.json')),
            media=load(root/(kind+'_media')/'media.json'),compact=load(root/(kind+'_media')/'compact.json'))
    return result


class ReceiptTests(unittest.TestCase):
    def test_actual_evidence(self):
        validate(self.evidence)

    def refuse(self,change):
        corrupted = copy.deepcopy(self.evidence)
        change(corrupted)
        with self.assertRaises(AssertionError):
            validate(corrupted)

    def test_missing_baseline_red(self):
        self.refuse(lambda r:r['baseline'].update(clear=True))

    def test_cloak_catch(self):
        self.refuse(lambda r:r['quiet']['catch']['maxima'].update({'right glove':20}))

    def test_different_scene(self):
        self.refuse(lambda r:r['quiet']['bake'].update(candidate_sha256='wrong'))

    def test_live_physics(self):
        self.refuse(lambda r:r['inspection']['frozen'].update(enabled_physics=['cloth']))

    def test_changed_inspection(self):
        self.refuse(lambda r:r['inspection']['catch']['active_action_preservation'].update(exact_active_action_curves=False))

    def test_changed_quiet_limbs(self):
        self.refuse(lambda r:r['quiet']['audit'].update(quiet_fixed_limbs_degrees=1))

    def test_missing_coverage(self):
        self.refuse(lambda r:r['quiet']['audit'].update(joint_phases=0))

    def test_mount_drift(self):
        self.refuse(lambda r:r['quiet']['audit'].update(max_mount_error=.1))

    def test_limit_expansion(self):
        self.refuse(lambda r:r['quiet']['audit'].update(native_limits_preserved=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    a = p.parse_args()
    ReceiptTests.evidence = records(a.root)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReceiptTests))
    raise SystemExit(not result.wasSuccessful())
