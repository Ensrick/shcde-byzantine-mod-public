"""Receipt rejection regressions, using the actual native result as positive fixture."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from record import validate

ROOT = Path(sys.argv.pop(1))
FIT = json.loads((ROOT/'fit.json').read_text())
RENDER = json.loads((ROOT.parent/'views_n/render.json').read_text())
PUBLISH = json.loads((ROOT.parent/'sheets_n/checks.json').read_text())


class ReceiptTests(unittest.TestCase):
    def reject(self,edit):
        fit,render,publish = copy.deepcopy((FIT,RENDER,PUBLISH))
        edit(fit,render,publish)
        with self.assertRaises(AssertionError):
            validate(fit,render,publish)

    def test_actual_native_receipt(self):
        validate(FIT,RENDER,PUBLISH)

    def test_stale_render(self):
        self.reject(lambda f,r,p:r.update(source_sha256='stale'))

    def test_blade_transverse_change(self):
        self.reject(lambda f,r,p:f['blade'].update(transverse_coordinates_exact=False))

    def test_wrong_axial_factor(self):
        self.reject(lambda f,r,p:f['blade'].update(factor=.8))

    def test_changed_heater_one(self):
        self.reject(lambda f,r,p:f.update(heater_1_unchanged=False))

    def test_empty_arm_region(self):
        self.reject(lambda f,r,p:f['static_samples'][0]['contacts']['mantle']['Right']['selection'].update(triangles=0))

    def test_gear_cloth_collision(self):
        self.reject(lambda f,r,p:f['static_samples'][0]['contacts']['sword']['Foot R6 | Guard_low'].update({'R6 | fitted static cloak':1}))

    def test_missing_choice(self):
        self.reject(lambda f,r,p:f['static_samples'][0]['shields'].pop('triangular_kite'))

    def test_broken_grip_mount(self):
        self.reject(lambda f,r,p:f['static_samples'][0].update(sword_mount_error=.1))

    def test_weakened_native_limits(self):
        self.reject(lambda f,r,p:f.update(original_constraints_IK_preserved=False))

    def test_wrong_shield_size(self):
        self.reject(lambda f,r,p:f['shields']['medieval_heater'].update(factor=1.0))

    def test_false_arm_completion(self):
        self.reject(lambda f,r,p:f.update(arm_tuck_status='complete'))

    def test_unframed_pixels(self):
        self.reject(lambda f,r,p:p['panels'][0].update(margin=0))


if __name__=='__main__':
    unittest.main()
