"""Actual source-specific arm floor geometry; no model/weight changes.
Reuses existing calibrated skin formulas. Glove specialization retains actual
DQS shape under fixed wrist/finger subtrees, never substitutes arbitrary LBS.
"""
import json,hashlib,numpy as np
from pathlib import Path
from batched_fk import BatchedArmModel

def quaternion_many(matrices):
    r=matrices/np.linalg.norm(matrices,axis=-2,keepdims=True)
    shape=r.shape[:-2];a=r.reshape(-1,3,3);q=np.zeros((len(a),4));trace=np.trace(a,axis1=1,axis2=2)
    for branch in range(4):
        if branch==0:mask=trace>0
        else:mask=(trace<=0)&(np.argmax(np.diagonal(a,axis1=1,axis2=2),axis=1)==branch-1)
        m=a[mask]
        if not len(m):continue
        if branch==0:
            k=np.sqrt(trace[mask]+1)*2;q[mask]=np.column_stack([k/4,(m[:,2,1]-m[:,1,2])/k,(m[:,0,2]-m[:,2,0])/k,(m[:,1,0]-m[:,0,1])/k])
        elif branch==1:
            k=np.sqrt(1+m[:,0,0]-m[:,1,1]-m[:,2,2])*2;q[mask]=np.column_stack([(m[:,2,1]-m[:,1,2])/k,k/4,(m[:,0,1]+m[:,1,0])/k,(m[:,0,2]+m[:,2,0])/k])
        elif branch==2:
            k=np.sqrt(1+m[:,1,1]-m[:,0,0]-m[:,2,2])*2;q[mask]=np.column_stack([(m[:,0,2]-m[:,2,0])/k,(m[:,0,1]+m[:,1,0])/k,k/4,(m[:,1,2]+m[:,2,1])/k])
        else:
            k=np.sqrt(1+m[:,2,2]-m[:,0,0]-m[:,1,1])*2;q[mask]=np.column_stack([(m[:,1,0]-m[:,0,1])/k,(m[:,0,2]+m[:,2,0])/k,(m[:,1,2]+m[:,2,1])/k,k/4])
    q/=np.linalg.norm(q,axis=1,keepdims=True);return q.reshape(*shape,4)

def skin_many(points,weights,matrices,worlds,dqs):
    if not dqs:
        homogeneous=np.c_[points,np.ones(len(points))];posed=np.einsum('vk,bkij,vj->bvi',weights,matrices,homogeneous,optimize=True)[...,:3]
    else:
        rot=matrices[...,:3,:3]
        assert np.max(abs(np.swapaxes(rot,-1,-2)@rot-np.eye(3)))<2e-5,'Skin matrix has unsupported scale/shear beyond current calibrated no-stretch branch'
        q=quaternion_many(rot);t=matrices[...,:3,3]
        dual=.5*np.concatenate([-np.einsum('bki,bki->bk',t,q[...,1:])[...,None],q[...,:1]*t+np.cross(t,q[...,1:])],axis=-1)
        anchors=q[:,np.argmax(weights,axis=1)]
        signed=weights[None]*np.where(np.einsum('bvi,bki->bvk',anchors,q)>=0,1.,-1.)
        real=np.einsum('bvk,bki->bvi',signed,q);d=np.einsum('bvk,bki->bvi',signed,dual);norm=np.linalg.norm(real,axis=-1,keepdims=True);real/=norm;d/=norm
        v=real[...,1:];w=real[...,:1]
        posed=points[None]+2*np.cross(v,np.cross(v,points[None])+w*points[None])+2*(w*d[...,1:]-d[...,:1]*v-np.cross(d[...,1:],v))
    return np.einsum('bvi,bji->bvj',posed,worlds[:,:3,:3])+worlds[:,None,:3,3]

class ArmFloorSurfaces:
    def __init__(self,model,work):
        self.model=model;self.batch=BatchedArmModel(model);work=Path(work)
        source=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/calm_walk/geometry_capture_v2');meta=json.loads((source/'CAPTURE.json').read_text(encoding='utf-8'))
        assert meta['source_sha256']=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
        assert hashlib.sha256((source/'geometry.npz').read_bytes()).hexdigest()==meta['geometry_sha256']
        data=np.load(source/'geometry.npz');bones=data['bones'].tolist();self.parts={}
        for name,r in meta['parts'].items():
            key=r['key'];weights=data[key+'_weights'];active=np.flatnonzero(np.any(weights>0,axis=0));names=[bones[int(j)] for j in active]
            assert all(n in model.rest for n in names)
            self.parts[name]=dict(points=data[key+'_points'],weights=weights[:,active],bones=names,inverse_rest=np.linalg.inv(np.array([model.rest[n] for n in names])),dqs=r['preserve_volume'],baseline=data[key+'_baseline_world'])
        raw=json.loads(Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json').read_text(encoding='utf-8'));arrays=np.load(raw['surfaces_npz']);self.rigid={}
        for side in ('l','r'):
            r=next(r for r in raw['objects'] if r['name']=='Lord_R26_Rigid_Bracer_'+side);points=arrays[r['array_prefix']+'_world'];inv=np.linalg.inv(model.armworld@model.native['lowerarm_'+side])
            self.rigid[r['name']]=dict(bone='lowerarm_'+side,points=(np.c_[points,np.ones(len(points))]@inv.T)[:,:3])
        hand_meta=json.loads((work/'hand_transport_v1/RESULT.json').read_text(encoding='utf-8'));assert hand_meta['all_membership_on_same_side_lowerarm_and_fixed_descendants'] and hand_meta['maximum_relative_chain_matrix_error']<1e-12
        assert hashlib.sha256((work/'hand_transport_v1/HANDS.npz').read_bytes()).hexdigest()==hand_meta['hand_clouds_sha256']
        hands=np.load(work/'hand_transport_v1/HANDS.npz')
        for s,long in [('l','left'),('r','right')]:self.rigid['Actual_DQS_Hand_'+s]=dict(bone='lowerarm_'+s,points=hands[long+'_lowerarm_local'])
    def points_many(self,values,world):
        fk=self.batch.fk_many(values,full=True);worlds=np.broadcast_to(world,(len(values),4,4));result={}
        for name,p in self.parts.items():
            assert all(n in fk for n in p['bones']),'Current skin influence outside required guarded chains'
            matrices=np.stack([fk[n] for n in p['bones']],axis=1)@p['inverse_rest'][None]
            result[name]=skin_many(p['points'],p['weights'],matrices,worlds,p['dqs'])
        for name,p in self.rigid.items():
            m=worlds@fk[p['bone']];result[name]=np.einsum('vi,bji->bvj',p['points'],m[:,:3,:3])+m[:,None,:3,3]
        return result
    def minima_many(self,values,world):
        fk=self.batch.fk_many(values,full=True);worlds=np.broadcast_to(world,(len(values),4,4));result={}
        for name,p in self.parts.items():
            matrices=np.stack([fk[n] for n in p['bones']],axis=1)@p['inverse_rest'][None]
            if p['dqs']:result[name]=skin_many(p['points'],p['weights'],matrices,worlds,True)[...,2].min(axis=1)
            else:
                matrix=worlds[:,None]@matrices;points=np.c_[p['points'],np.ones(len(p['points']))]
                height=np.einsum('vk,bkj,vj->bv',p['weights'],matrix[:,:,2,:],points,optimize=False)
                result[name]=height.min(axis=1)
        for name,p in self.rigid.items():
            matrix=worlds@fk[p['bone']];height=matrix[:,2,:3]@p['points'].T+matrix[:,2,3,None]
            result[name]=height.min(axis=1)
        return result
