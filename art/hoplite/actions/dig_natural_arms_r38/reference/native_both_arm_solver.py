"""Source-only BOTH native bent-bind solver; same full grips/physical caps.

Public API matches immutable NativeLeftArmSolver: initialize(p14_rig,key),
bind(reopened_rig), capture, solve, apply, reset_motion, receipt. No scene,
finger, contact, timing or geometry authoring. Existing legacy scenes must
reopen and pass the BOTH guard before being used as exact motion seeds.
"""
import copy, hashlib, importlib.util, math
from pathlib import Path
from mathutils import Matrix, Vector

H=Path(__file__).resolve().parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
released=module('_r36_released_left_only_solver',H/'native_left_arm_solver.py')
corrected=module('_r36_corrected_both_guard',H/'guard_both_bind_hinge.py')
ArmFitError=released.ArmFitError
wrist_decomp=released.wrist_decomp

class NativeBothArmSolver(released.NativeLeftArmSolver):
    def __init__(self,source_rig,p14_key,clearance=None,*,guard=None,
                 continuity=None,minimum_clearance=0.0,preferred_clearance=.035):
        # The inherited constructor already refuses any trial calibration.
        super().__init__(source_rig,p14_key,clearance,continuity=continuity,
                         minimum_clearance=minimum_clearance,preferred_clearance=preferred_clearance)
        source_guard=corrected.BothBindHingeGuard(source_rig,p14_key)
        if guard is not None:
            a,b=guard.policy_receipt(),source_guard.policy_receipt()
            if (a['policy_sha256'],a['source_calibration_sha256'])!=(b['policy_sha256'],b['source_calibration_sha256']):
                raise ArmFitError('Supplied BOTH guard differs from protected original calibration')
            self.guard=guard
        else:self.guard=source_guard
        source_pose=released.legacy._key_pose_matrices(source_rig,p14_key['basis'])
        for s in 'lr':
            ur,ar,hr,_=self._rest_segments[s]
            R=self._rest_world['upperarm_'+s].to_3x3().normalized()
            ul,hl=R.inverted()@ur,R.inverted()@hr
            self.upper_rest_frame_inv[s]=Matrix((ul,hl,ul.cross(hl)))
            S,E,W=[(self.W@source_pose[n+s]).translation for n in ('upperarm_','lowerarm_','hand_')]
            self.baseline_upper_quaternion[s]=self.upper_quaternion(s,S,E,W)

    def _predict(self,side,S,E,Mh):
        """Same native construction for BOTH arms, signed original hinge bend."""
        S,E,Mh=Vector(S),Vector(E),Matrix(Mh);Wr=Mh.translation.copy()
        u,a=(E-S).normalized(),(Wr-E).normalized();h=(S-E).cross(Wr-E).normalized()
        ur,ar,hr,Fr=self._rest_segments[side]
        Ru=self._rest_world['upperarm_'+side].to_3x3().normalized()
        U=self.upper_quaternion(side,S,E,Wr).to_matrix();D=U@Ru.inverted()
        delta=math.atan2(h.dot((D@ar).cross(a)),(D@ar).dot(a))
        B=Matrix.Rotation(delta,3,h)
        L0=B@D@self._rest_world['lowerarm_'+side].to_3x3().normalized()
        H0=B@D@self._rest_world['hand_'+side].to_3x3().normalized()
        q=(Mh.to_3x3().normalized()@H0.inverted()).to_quaternion().normalized()
        projection=Vector((q.x,q.y,q.z)).dot(a)
        if abs(q.w)+abs(projection)<=1e-10:raise ArmFitError('Singular projected complete hand residual twist')
        total=2*math.atan2(projection,q.w);total=(total+math.pi)%math.tau-math.pi
        prior=self.previous_applied_twist.get(side)
        if prior is not None:total+=math.tau*round((prior-total)/math.tau)
        L=Matrix.Rotation(total*.5,3,a)@L0
        world={'upperarm_'+side:released._pose(U,S),'lowerarm_'+side:released._pose(L,E),'hand_'+side:Mh.copy()}
        bases={}
        for n,M in world.items():
            bone=self.rig.data.bones[n]
            parent=self.W.inverted()@world[bone.parent.name] if bone.parent.name in world else self.pb[bone.parent.name].matrix.copy()
            bases[n]=bone.convert_local_to_pose(self.W.inverted()@M,bone.matrix_local,parent_matrix=parent,
                                              parent_matrix_local=bone.parent.matrix_local,invert=True)
        return {'world':world,'basis':bases,'total_twist_rad':total,'hinge':h,'direction':u}

    def _record(self,side,Mh,E,previous=None,base=None):
        row=super()._record(side,Mh,E,previous,base)
        row['source_hinge']='original_bent_'+side.upper()+'_rest_plane'
        return row

    def receipt(self):
        row=super().receipt();row['schema']='hoplite_r36_native_both_solver/1'
        row['script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        row['inherited_released_left_solver_sha256']=hashlib.sha256((H/'native_left_arm_solver.py').read_bytes()).hexdigest()
        row['both_original_bent_bind_hinges']=True
        return row

# Explicit names, no silent replacement of the old left-only import/API.
NativeArmSolver=NativeBothArmSolver
