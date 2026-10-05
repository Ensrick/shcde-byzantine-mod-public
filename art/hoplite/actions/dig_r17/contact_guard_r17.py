"""R16 contact guard plus the author-requested sleeve join (sleeve_join_r1) as the only skin change.

Every protected skin except the two padded sleeves must still match the frozen R13 profile exactly.
The padded sleeves must match the frozen fingerprints recorded from sleeve_join_r1's dig-branch
output (out/r16_sleeve_join.blend). Anything else refuses, as before.
"""
import bpy, json, hashlib, sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent / 'dig_elbow_r16'), str(H.parent / 'dig_complete_r13'), str(H.parent / 'dig_safety_r10')]
from contact_guard_r16 import ContactGuard
from guard_r13 import require
from fingerprints import skin_fingerprints

SLEEVE_PRINTS = H.parent.parent / 'sleeve_join_r1' / 'dig_branch_fingerprints.json'
SLEEVES = ('Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R')


class ContactGuardR17(ContactGuard):
    def __init__(self, rig, calibration_path, prints_sha256):
        data = SLEEVE_PRINTS.read_bytes()
        require(hashlib.sha256(data).hexdigest() == prints_sha256, 'Frozen sleeve-join fingerprints changed')
        self.sleeve_prints = json.loads(data)['skin_fingerprints']
        super().__init__(rig, calibration_path)

    def assets(self):
        current = skin_fingerprints([o for o in bpy.data.objects if o != self.proxy], self.rig)
        frozen = self.profile['skin_fingerprints']
        require(set(current) == set(frozen), 'Skinned object set changed')
        for name, digest in current.items():
            if name in SLEEVES:
                require(digest == self.sleeve_prints[name], 'Padded sleeve differs from frozen sleeve_join_r1 ' + name)
            else:
                require(digest == frozen[name], 'Protected original skin changed ' + name)
        if self.proxy:
            require(self.proxy.data == bpy.data.objects['Male_Peasant_Body'].data, 'Fit proxy changed source geometry')
            payload = skin_fingerprints([self.proxy], self.rig)[self.proxy.name]
            require(payload == frozen['Male_Peasant_Body'], 'Fit proxy changed original weights/binding')
            require(not any(m.type == 'MASK' for m in self.proxy.modifiers), 'Fit proxy lost full surface coverage')
            for side in 'LR':
                obj = bpy.data.objects['Hoplite_Shoulder_Cover_' + side]
                require(all(m.target == self.proxy for m in obj.modifiers if m.type == 'SHRINKWRAP'), 'Shoulder fit left posed full source surface')
