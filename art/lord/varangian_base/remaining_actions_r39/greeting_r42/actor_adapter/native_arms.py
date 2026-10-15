"""Both original R26 arm chains; read actual native bounds, never add a joint."""
import numpy as np


def euler_xyz(values):
    x,y,z=values;cx,sx=np.cos(x),np.sin(x);cy,sy=np.cos(y),np.sin(y);cz,sz=np.cos(z),np.sin(z)
    return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],
                     [sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])


class CoupledArms:
    """Twelve existing scalar controls, evaluated together in original rig space.

    The six controls on each side are clavicleY, shoulderXYZ, elbowX and
    pronationY. Wrists remain the original neutral, rigid distal joints.
    This is FK/control access, not a promise that a requested pose is feasible.
    """
    def __init__(self,rig):
        self.rig=rig
        self.rest={b.name:np.asarray(b.matrix_local).copy() for b in rig.data.bones}
        self.parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
        self.static={p.name:np.asarray(p.matrix_basis).copy() for p in rig.pose.bones}
        self.rotation_eulers={p.name:np.asarray(p.rotation_euler).copy() for p in rig.pose.bones}
        self.params=[];low=[];high=[];initial=[]
        for side in ('l','r'):
            names=(f'Lord_R28_Clavicle_{side}',f'Lord_R26_{side.upper()}_Shoulder',
                   f'Lord_R26_{side.upper()}_Elbow',f'Lord_R26_{side.upper()}_Pronation')
            for name in names:
                bone=rig.pose.bones[name]
                limits=[c for c in bone.constraints if c.type=='LIMIT_ROTATION']
                assert len(limits)==1
                limit=limits[0]
                assert bone.rotation_mode=='XYZ' and limit.owner_space=='LOCAL' and not limit.mute and limit.influence==1
                assert limit.use_transform_limit and limit.euler_order=='XYZ'
                assert tuple(bone.lock_location)==tuple(bone.lock_scale)==(True,)*3
                for index,axis in enumerate('xyz'):
                    assert getattr(limit,'use_limit_'+axis)
                    lo,hi=getattr(limit,'min_'+axis),getattr(limit,'max_'+axis)
                    if hi>lo+1e-8:
                        self.params.append((name,index));low.append(lo);high.append(hi);initial.append(bone.rotation_euler[index])
            assert len(self.params)==6*(1+('l','r').index(side))
        self.lo=np.asarray(low);self.hi=np.asarray(high);self.initial=np.asarray(initial)
        assert self.params==[(f'Lord_R28_Clavicle_{s}',1) if role=='clavicle' else
                            (f'Lord_R26_{s.upper()}_{role}',axis)
                            for s in ('l','r') for role,axis in (('clavicle',1),('Shoulder',0),('Shoulder',1),('Shoulder',2),('Elbow',0),('Pronation',1))]
        assert np.isfinite(self.initial).all() and np.all(self.initial>=self.lo) and np.all(self.initial<=self.hi)
        self.local={n:self.rest[n] if parent is None else np.linalg.inv(self.rest[parent])@self.rest[n] for n,parent in self.parents.items()}
        actual=self.fk(self.initial)
        self.calibration_error=max(float(np.max(np.abs(actual[n]-np.asarray(rig.pose.bones[n].matrix))))
                                   for s in ('l','r') for n in ('upperarm_'+s,'lowerarm_'+s,'hand_'+s))
        assert self.calibration_error<3e-6,('Both-arm native FK calibration differs',self.calibration_error)

    def fk(self,values):
        values=np.asarray(values,dtype=float)
        assert values.shape==(12,) and np.isfinite(values).all()
        bases={n:m.copy() for n,m in self.static.items()}
        rotations={n:self.rotation_eulers[n].copy() for n,_ in self.params}
        for (name,index),value in zip(self.params,values):rotations[name][index]=float(value)
        for name,rotation in rotations.items():
            bases[name]=np.eye(4);bases[name][:3,:3]=euler_xyz(rotation)
        result={}
        def get(name):
            if name not in result:
                parent=self.parents[name];result[name]=(np.eye(4) if parent is None else get(parent))@self.local[name]@bases[name]
            return result[name]
        for side in ('l','r'):
            for stem in ('upperarm','lowerarm','hand'):get(stem+'_'+side)
        return result

    def apply(self,values):
        values=np.asarray(values,dtype=float)
        assert values.shape==(12,) and np.isfinite(values).all()
        assert np.all(values>=self.lo) and np.all(values<=self.hi),'Native arm envelope cannot be widened or clipped silently'
        for (name,index),value in zip(self.params,values):self.rig.pose.bones[name].rotation_euler[index]=float(value)

    def inventory(self):
        return dict(params=self.params,initial=self.initial.tolist(),lo=self.lo.tolist(),hi=self.hi.tolist(),
                    rest={n:m.tolist() for n,m in self.rest.items()},parents=self.parents,
                    static={n:m.tolist() for n,m in self.static.items()},
                    rotation_eulers={n:m.tolist() for n,m in self.rotation_eulers.items()},
                    native_calibration_error=self.calibration_error,
                    coverage='Both native fixed-length arm chains; no fingers, wrist, stretch, constraints or rest changes.')


def reference_arm_targets(reference_rig):
    """Capture the coordinated whole-human pose, not independently posed hands.

    Call on the current full-body donor/isolated bind-aware retarget reference.
    Coordinates are source chest-local; the actor builder owns the measured
    source-to-actor transform and any explicitly documented directional edits.
    """
    chest=reference_rig.pose.bones['spine_03'].matrix
    inv=chest.inverted();rows={}
    for side in ('l','r'):
        rows[side]=dict(shoulder=list(inv@reference_rig.pose.bones['upperarm_'+side].head),
                       elbow=list(inv@reference_rig.pose.bones['lowerarm_'+side].head),
                       hand_matrix=[list(r) for r in inv@reference_rig.pose.bones['hand_'+side].matrix])
    return dict(chest=[list(r) for r in chest],sides=rows,
                scope='Actual simultaneous source shoulder/elbow/hand frames; palm orientation must use source/local hand axes, not world-axis guesses.')
