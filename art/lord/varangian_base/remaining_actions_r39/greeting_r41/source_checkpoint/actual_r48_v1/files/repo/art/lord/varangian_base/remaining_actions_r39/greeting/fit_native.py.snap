"""Bounded current R26 FK for a free left-hand gesture; no rig mutation here."""
import math
import numpy as np


def euler(values):
    x,y,z=values
    cx,sx=np.cos(x),np.sin(x);cy,sy=np.cos(y),np.sin(y);cz,sz=np.cos(z),np.sin(z)
    return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],
                     [sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])


def fit(fun,start,lo,hi,iterations=90):
    # Same damped bounded finite-difference pattern as the existing anatomical
    # fitter, with no import/execution of a historical builder.
    value=np.clip(start,lo+1e-7,hi-1e-7);damping=.01
    for _ in range(iterations):
        residual=fun(value);cost=residual@residual
        columns=[]
        for index in range(len(value)):
            changed=value.copy();changed[index]+=1e-5
            columns.append((fun(changed)-residual)/1e-5)
        jac=np.asarray(columns).T;gradient=jac.T@residual
        if np.max(abs(gradient))<1e-7:break
        hessian=jac.T@jac
        step=np.linalg.solve(hessian+np.diag(np.maximum(np.diag(hessian),1))*damping,-gradient)
        candidate=np.clip(value+step,lo+1e-7,hi-1e-7)
        updated=fun(candidate)
        if updated@updated<cost:
            if np.linalg.norm(candidate-value)<1e-8:value=candidate;break
            value=candidate;damping=max(1e-6,damping*.5)
        else:damping=min(1e8,damping*5)
    return value,float(fun(value)@fun(value))


class FreeLeftArm:
    def __init__(self,rig):
        self.rig=rig
        self.rest={b.name:np.asarray(b.matrix_local).copy() for b in rig.data.bones}
        self.parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
        self.static={b.name:np.asarray(b.matrix_basis).copy() for b in rig.pose.bones}
        names=['Lord_R28_Clavicle_l','Lord_R26_L_Shoulder','Lord_R26_L_Elbow','Lord_R26_L_Pronation']
        self.params=[];lo=[];hi=[];initial=[]
        for name in names:
            bone=rig.pose.bones[name]
            limit=next(c for c in bone.constraints if c.type=='LIMIT_ROTATION')
            assert bone.rotation_mode=='XYZ' and limit.owner_space=='LOCAL' and not limit.mute and limit.influence==1
            for index,axis in enumerate('xyz'):
                assert getattr(limit,'use_limit_'+axis)
                low,high=getattr(limit,'min_'+axis),getattr(limit,'max_'+axis)
                if high>low+1e-8:
                    self.params.append((name,index));lo.append(low);hi.append(high);initial.append(bone.rotation_euler[index])
        assert len(self.params)==6
        self.lo=np.asarray(lo);self.hi=np.asarray(hi);self.initial=np.asarray(initial)
        self.local={name:self.rest[name] if parent is None else np.linalg.inv(self.rest[parent])@self.rest[name]
                    for name,parent in self.parents.items()}
        actual=self.fk(self.initial)
        self.calibration_error=max(np.max(abs(actual[name]-np.asarray(rig.pose.bones[name].matrix)))
                                   for name in ('upperarm_l','lowerarm_l','hand_l'))
        assert self.calibration_error<3e-6,('Native FK does not match actual rig',self.calibration_error)

    def fk(self,values):
        bases={name:matrix.copy() for name,matrix in self.static.items()}
        rotations={name:self.rig.pose.bones[name].rotation_euler.copy() for name,index in self.params}
        for (name,index),value in zip(self.params,values):rotations[name][index]=float(value)
        for name,rotation in rotations.items():
            bases[name]=np.eye(4);bases[name][:3,:3]=euler(rotation)
        result={}
        def get(name):
            if name in result:return result[name]
            parent=self.parents[name]
            result[name]=(np.eye(4) if parent is None else get(parent))@self.local[name]@bases[name]
            return result[name]
        for name in ('upperarm_l','lowerarm_l','hand_l'):get(name)
        return result

    def apply(self,values):
        assert np.all(values>=self.lo) and np.all(values<=self.hi)
        for (name,index),value in zip(self.params,values):self.rig.pose.bones[name].rotation_euler[index]=float(value)
