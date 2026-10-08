"""Motion-only tightening overlay on frozen ORIGINAL-BOTH-bind arm solver.

API is NativeBothMotionSolver(p14_rig,key,...), then bind/capture/solve/apply.
Both WORLD and native parent-frame matrix_basis quaternions must respect the
same existing 4-degree/60-Hz temporal target. No source, hand, finger, physical
cap or calibration changes; no scene/key authoring or mid-cycle resets.
"""
import hashlib, importlib.util, json, math
from pathlib import Path
from mathutils import Quaternion

H=Path(__file__).resolve().parent
BASE_PATH=H/'native_both_arm_solver.py'
BASE_SHA256='9fa46a5a05062cfee79ee86c99a65891a3e6e894e2d78ebf4f2dbe0ce3c5baa5'
if hashlib.sha256(BASE_PATH.read_bytes()).hexdigest()!=BASE_SHA256:
    raise ValueError('Frozen source-BOTH base bytes differ; motion overlay refused')
spec=importlib.util.spec_from_file_location('_r36_frozen_both_base_motion',BASE_PATH)
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
ArmFitError=base.ArmFitError
_OVERLAY={'schema':'r36_native_basis_motion_tightening/1',
          'rotation_target':'same sealed max_rotation_step_deg, scaled dt*60',
          'native_selection_margin_deg_per_60Hz':.002,
          'native_rotation_soft_cost_weight':.15,
          'native_rotation_soft_cost_scale_deg_per_60Hz':3.,
          'required_previous_channels':['upperarm','lowerarm','hand'],
          'physical_policy_or_source_calibration_changed':False}
_OVERLAY_JSON=json.dumps(_OVERLAY,sort_keys=True,separators=(',',':'))

class NativeBothMotionSolver(base.NativeBothArmSolver):
    def __init__(self,*args,**kwargs):
        self._native_motion_overlay_json=_OVERLAY_JSON
        super().__init__(*args,**kwargs)

    def _verify(self):
        super()._verify()
        if self._native_motion_overlay_json!=_OVERLAY_JSON:
            raise ArmFitError('Frozen native-basis motion overlay modified')

    def _motion(self,side,S,E,Mh,predicted,metrics,previous):
        reasons,cost,values=super()._motion(side,S,E,Mh,predicted,metrics,previous)
        if previous is None:return reasons,cost,values
        prior=previous.get('native_basis_quaternions')
        if not isinstance(prior,dict):
            raise ArmFitError('Continuous motion requires complete previous native_basis_quaternions')
        scale=float(self.continuity['dt'])*60.
        limit=float(self.continuity['max_rotation_step_deg'])*scale
        selected_limit=limit-.002*scale
        if selected_limit<=0:raise ArmFitError('Temporal target smaller than conservative native selection margin')
        for n,M in predicted['basis'].items():
            q=prior.get(n)
            if not isinstance(q,(list,tuple)) or len(q)!=4 or not all(math.isfinite(float(v)) for v in q):
                raise ArmFitError('Complete finite previous native basis quaternion missing: '+n)
            old=Quaternion(q)
            if old.magnitude<1e-8:raise ArmFitError('Singular previous native basis quaternion: '+n)
            step=base.released._qangle(M.to_quaternion().normalized(),old.normalized())
            values[n+'_native_basis_rotation_step_deg']=step
            if step>selected_limit:
                reasons.append(n+'_native_basis_rotation_step')
            cost+=.15*(step/(3.*scale))**2
        values['native_basis_selection_limit_deg']=selected_limit
        values['native_basis_declared_limit_deg']=limit
        return reasons,cost,values

    def receipt(self):
        row=super().receipt()
        row['schema']='hoplite_r36_native_both_motion_solver/1'
        row['script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        row['frozen_base_solver']={'path':BASE_PATH.relative_to(H.parents[4]).as_posix(),
                                   'sha256':BASE_SHA256}
        row['native_basis_motion_overlay']=json.loads(self._native_motion_overlay_json)
        row['native_basis_motion_overlay_sha256']=hashlib.sha256(self._native_motion_overlay_json.encode()).hexdigest()
        return row

NativeArmSolver=NativeBothMotionSolver
