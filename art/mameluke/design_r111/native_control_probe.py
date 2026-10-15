"""Diagnose source requested channels versus native constrained pose; no source save."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
rows={}
for key,z in SOURCES.items():
    assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene'])
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];phases=np.arange(1,z['frames']+1.01,.5)
    controls=[];report=[];worst=0
    for f in phases:
        a.frame(float(f));original={b.name:b.matrix.copy() for b in rig.pose.bones};requested={n:list(rig.pose.bones[n].rotation_euler) for n in CTRL}
        changed=[];values=[]
        for n in CTRL:
            b=rig.pose.bones[n];e=list(b.rotation_euler)
            limit=[q for q in b.constraints if q.type=='LIMIT_ROTATION'];assert len(limit)==1
            q=limit[0];assert q.owner_space=='LOCAL' and q.euler_order=='XYZ'
            for j,axis in enumerate('xyz'):
                lo,hi=getattr(q,'min_'+axis),getattr(q,'max_'+axis)
                target=min(hi,max(lo,e[j]))
                if abs(target-e[j])>2e-6:changed.append({'bone':n,'axis':axis,'requested_deg':math.degrees(e[j]),'effective_bound_deg':math.degrees(target)})
                e[j]=target
            b.rotation_euler=e;values.append(e)
        bpy.context.view_layer.update()
        error=max(a.err(b.matrix,original[b.name]) for b in rig.pose.bones);worst=max(worst,error)
        assert error<2e-5,(key,f,'Native projection changes actual posed source',error)
        controls.append(values);report.append({'frame':float(f),'projected_channels':changed,'actual_complete_pose_error':error})
    path=O/(key+'_effective_native_controls.npz');assert not path.exists()
    np.savez_compressed(path,phases=phases,names=np.array(CTRL),euler=np.array(controls))
    rows[key]={'source':z,'cache':str(path),'cache_sha256':sha(path),'samples':len(phases),'maximum_complete_source_pose_error':worst,'out_of_bounds_source_samples':sum(bool(row['projected_channels']) for row in report),'observations':report,'scope':'Exact existing native constraints applied to original requested XYZ channels. Rechecked every source bone matrix, including original hand/fingers, after actual dependency evaluation. Original source scenes never saved.'}
    print('## native effective source replay',key,'maximum pose error',worst,'projected samples',rows[key]['out_of_bounds_source_samples'],flush=True)
write('native_control_projection.json',rows)
