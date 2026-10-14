"""Persist each diagnostic fit before temporal-quality decisions; no actions."""
from pathlib import Path
import bpy,json,hashlib
import numpy as np
from mathutils.bvhtree import BVHTree
from capture_contact_v3 import NAMES,RIGS,joint_frames
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def record(root,index,gk,original,source_target,poses):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    payload={};trees={}
    for number,name in enumerate(NAMES):
        v,t=gk.world_mesh(bpy.data.objects[name])
        assert np.isfinite(v).all(),('Nonfinite actual diagnostic geometry',index,name)
        assert np.array_equal(t,original['raw'][name]['evaluated_triangles']),('Diagnostic face identity changed',index,name)
        payload['mesh_'+str(number)+'_world']=v
        trees[name]=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    frames=joint_frames()
    for name,row in frames.items():
        assert np.isfinite(row['world']).all() and all(np.isfinite(m).all() for m in row['pose'].values()),('Nonfinite actual diagnostic joints',index,name)
    path=root/('phase_'+str(index).zfill(3)+'.npz')
    np.savez_compressed(path,**payload)
    contacts={a+'/'+b:[list(p) for p in sorted(trees[a].overlap(trees[b]))]
              for a in NAMES[:6]+NAMES[10:] for b in NAMES[6:10] if a!=b}
    report=dict(status='RED original fitting checkpoint before temporal-quality gate',frame=index,
                source_target=source_target,pose_values=poses,actual_joints=frames,actual_bvh_triangle_pairs=contacts,
                geometry=str(path),geometry_sha256=sha(path),geometry_keys={str(i):n for i,n in enumerate(NAMES)},
                source_provenance='../ORIGINAL_SOURCE_PRE_FIT.json',
                limits='Diagnostic native assigned pose only; no action curves or scene save. Source/native safety gates remain immediate. Temporal/source fidelity/contact failures are not accepted.')
    (root/('phase_'+str(index).zfill(3)+'.json')).write_text(json.dumps(report,allow_nan=False),encoding='utf-8')
    return report

def set_projected_pose(rig,left,right,ratio):
    """Same component-linear dense-channel proposal, with no keyframe data."""
    for name,a in left.items():
        b=right[name];p=rig.pose.bones[name]
        assert p.rotation_mode==a['mode']==b['mode'],'Projected native rotation mode changed'
        p.location=(1-ratio)*np.asarray(a['location'])+ratio*np.asarray(b['location'])
        p.scale=(1-ratio)*np.asarray(a['scale'])+ratio*np.asarray(b['scale'])
        if p.rotation_mode=='QUATERNION':
            q=(1-ratio)*np.asarray(a['q'])+ratio*np.asarray(b['q'])
            assert np.isfinite(q).all() and np.linalg.norm(q)>1e-8,('Nonfinite/zero projected quaternion',name)
            p.rotation_quaternion=q
        else:
            p.rotation_euler=(1-ratio)*np.asarray(a['e'])+ratio*np.asarray(b['e'])

def apply_half_phase(frame,poses):
    left=int(frame);right=min(left+1,len(poses)-1);ratio=frame-left
    for name,key in ((RIGS[0],'body'),(RIGS[1],'arms')):
        set_projected_pose(bpy.data.objects[name],poses[left][key],poses[right][key],ratio)
