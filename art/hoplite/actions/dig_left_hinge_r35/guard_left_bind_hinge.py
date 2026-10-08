"""Prospective LEFT hinge calibration from immutable native bind geometry.

The R34 guard used projected world Z, which differs 16.071 degrees from the
actual original bent left arm's rest plane. This class retains every physical
cap and every source structural check. It corrects only that source-derived
left hinge axis before any candidate is opened, and seals its receipt.
Right-arm calibration and all historical R34 files stay unchanged.
"""
import hashlib, json, math, sys
from pathlib import Path
from mathutils import Vector

H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'dig_reset_r34/reference'))
import guard_upper_body as historical

class LeftBindHingeGuard(historical.NativeGuard):
    __slots__=('r35_calibration_seal',)

    def __init__(self, source_rig, p14_key, *, policy=None):
        super().__init__(source_rig,p14_key,policy=policy)
        original=json.loads(self._calibration_json)
        original_sha=hashlib.sha256(self._calibration_json.encode()).hexdigest()
        bl=source_rig.data.bones;W=self._source_world
        S,E,P=[W@bl[n].head_local for n in ('upperarm_l','lowerarm_l','hand_l')]
        hinge=(S-E).cross(P-E)
        if hinge.length<1e-8:raise ValueError('Original left bind hinge is singular')
        hinge.normalize()
        axis=((W@bl['upperarm_l'].matrix_local).to_3x3().inverted()@hinge).normalized()
        old=self._upper_hinge_local['l'].copy()
        discrepancy=math.degrees(old.angle(axis))
        if abs(discrepancy-16.07126)>.002:raise ValueError('Original source hinge discrepancy changed')
        self._upper_hinge_local['l']=axis
        original['schema']='hoplite_r35_left_bind_hinge_source_calibration/1'
        original['native_upper_hinge_local']['l']=[float(v) for v in axis]
        original['left_hinge_correction']={
            'derivation':'Immutable ORIGINAL rest shoulder/elbow/wrist heads: normalize((S-E) cross (W-E)), then original upper-arm bone-local conversion. No fitted candidate used.',
            'historical_r34_calibration_sha256':original_sha,
            'original_rest_hinge_world':[float(v) for v in hinge],
            'historical_left_hinge_local':[float(v) for v in old],
            'source_axis_discrepancy_deg':discrepancy,
            'corrected_guard_script':historical._receipt(Path(__file__)),
            'physical_caps_changed':False,'right_calibration_changed':False}
        self._calibration_json=json.dumps(original,sort_keys=True,separators=(',',':'))
        self.r35_calibration_seal=hashlib.sha256(self._calibration_json.encode()).hexdigest()

    def _verify_policy(self):
        historical.NativeGuard._verify_policy(self)
        if hashlib.sha256(self._calibration_json.encode()).hexdigest()!=self.r35_calibration_seal:
            raise ValueError('R35 immutable source calibration changed')
        sealed=json.loads(self._calibration_json)['native_upper_hinge_local']
        if any((self._upper_hinge_local[s]-Vector(sealed[s])).length>1e-8 for s in 'lr'):
            raise ValueError('R35 source hinge axes changed after construction')

    def audit(self,candidate_rig,*,allow_exact_historical_source=False):
        report=super().audit(candidate_rig,allow_exact_historical_source=allow_exact_historical_source)
        report['schema']='hoplite_r35_left_bind_hinge_upper_body_check/1'
        report['guard_script']=historical._receipt(Path(__file__))
        report['left_source_hinge_correction']=json.loads(self._calibration_json)['left_hinge_correction']
        return report
