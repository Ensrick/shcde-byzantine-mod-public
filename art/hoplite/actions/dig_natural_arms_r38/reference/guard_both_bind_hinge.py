"""Prospective BOTH elbow hinge axes from immutable original bent bind arms.

Every physical cap and source asset/rest/finger check is inherited unchanged.
Only projected world-Z hinge references are replaced by actual ORIGINAL
shoulder/elbow/wrist rest planes before any fitted candidate is opened.
Historical R34/R35 guard and released left-only helper files remain immutable.
"""
import hashlib, json, math, importlib.util
from pathlib import Path
from mathutils import Vector

H=Path(__file__).resolve().parent
path=H.parents[1]/'dig_reset_r34/reference/guard_upper_body.py'
spec=importlib.util.spec_from_file_location('_r36_immutable_original_guard',path)
historical=importlib.util.module_from_spec(spec);spec.loader.exec_module(historical)

class BothBindHingeGuard(historical.NativeGuard):
    __slots__=('r36_calibration_seal',)

    def __init__(self,source_rig,p14_key,*,policy=None):
        super().__init__(source_rig,p14_key,policy=policy)
        original=json.loads(self._calibration_json)
        old_sha=hashlib.sha256(self._calibration_json.encode()).hexdigest()
        bl=source_rig.data.bones;W=self._source_world;changes={}
        for s,expected in (('l',16.071275),('r',70.773580)):
            S,E,P=[W@bl[n+s].head_local for n in ('upperarm_','lowerarm_','hand_')]
            h=(S-E).cross(P-E)
            if h.length<1e-8:raise ValueError('Original '+s+' bent bind hinge is singular')
            magnitude=h.length;h.normalize()
            axis=((W@bl['upperarm_'+s].matrix_local).to_3x3().inverted()@h).normalized()
            old=self._upper_hinge_local[s].copy();discrepancy=math.degrees(old.angle(axis))
            if abs(discrepancy-expected)>.002:raise ValueError('Original '+s+' bind discrepancy changed')
            self._upper_hinge_local[s]=axis
            original['native_upper_hinge_local'][s]=[float(v) for v in axis]
            changes[s]={'original_rest_hinge_world':[float(v) for v in h],
                        'original_rest_hinge_cross_magnitude_m2':magnitude,
                        'historical_hinge_local':[float(v) for v in old],
                        'corrected_hinge_local':[float(v) for v in axis],
                        'source_axis_discrepancy_deg':discrepancy}
        original['schema']='hoplite_r36_both_bind_hinge_source_calibration/1'
        original['both_hinge_correction']={'derivation':'Immutable ORIGINAL native rest heads: normalize((S-E) cross (W-E)), converted by ORIGINAL upper-arm rest rotation. No fitted pose or clinical cap inferred.',
            'historical_r34_calibration_sha256':old_sha,'arms':changes,
            'corrected_guard_script':historical._receipt(Path(__file__)),
            'physical_caps_changed':False,'source_key_rest_fingers_changed':False}
        self._calibration_json=json.dumps(original,sort_keys=True,separators=(',',':'))
        self.r36_calibration_seal=hashlib.sha256(self._calibration_json.encode()).hexdigest()

    def _verify_policy(self):
        historical.NativeGuard._verify_policy(self)
        if hashlib.sha256(self._calibration_json.encode()).hexdigest()!=self.r36_calibration_seal:
            raise ValueError('R36 immutable BOTH bind calibration changed')
        axes=json.loads(self._calibration_json)['native_upper_hinge_local']
        if any((self._upper_hinge_local[s]-Vector(axes[s])).length>1e-8 for s in 'lr'):
            raise ValueError('R36 source bind hinge axes changed after initialization')

    def audit(self,candidate_rig,*,allow_exact_historical_source=False):
        row=super().audit(candidate_rig,allow_exact_historical_source=allow_exact_historical_source)
        row['schema']='hoplite_r36_both_bind_hinge_upper_body_check/1'
        row['guard_script']=historical._receipt(Path(__file__))
        row['both_source_hinge_correction']=json.loads(self._calibration_json)['both_hinge_correction']
        return row

    def policy_receipt(self):
        row=super().policy_receipt()
        row['guard_script']=historical._receipt(Path(__file__))
        row['definitions']['native_hinge']='Actual original BENT bind-plane hinge for BOTH arms, transported by actual native upper-arm matrix. Legacy world-Z projected axes are rejected as bind geometry.'
        return row
