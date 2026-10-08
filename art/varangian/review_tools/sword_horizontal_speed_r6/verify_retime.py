"""Reopen both scenes; verify actual pose equality and unchanged native key values."""
import bpy,hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_speed_r6'
r=json.loads((OUT/'manifest.json').read_text());source=ROOT/r['source_horizontal_r4'];candidate=OUT/r['candidate']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==r['source_horizontal_r4_sha256'];assert sha(candidate)==r['candidate_sha256']
names=['Shared_Humanoid_CC0_Rig']+list(r['mounts']);times=(25,29,29.5,35,45,55,65,74,77,80,83,87,91,105,115,125,135,159)
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
def values():
    result={}
    for n in names:
        action=bpy.data.objects[n].animation_data.action;h=hashlib.sha256();curves={}
        for fc in sorted(action.fcurves,key=lambda f:(f.data_path,f.array_index)):
            key=(fc.data_path,fc.array_index);h.update(repr(key).encode())
            curves[key]=[float(k.co.x) for k in fc.keyframe_points]
            for k in fc.keyframe_points:h.update(struct.pack('f',k.co.y)+k.interpolation.encode())
        result[n]=(h.hexdigest(),curves)
    return result
def at(t):
    bpy.context.scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    rig=bpy.data.objects[names[0]]
    return {'bones':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'props':{n:bpy.data.objects[n].matrix_world.copy() for n in names[1:]}}
def difference(a,b):return max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
load(source);old_values=values();poses={t:at(t) for t in times}
load(candidate);new_values=values();time_error=0
for n in names:
    oh,oc=old_values[n];nh,nc=new_values[n];assert oh==nh,'Native key values/interpolation changed'
    assert oc.keys()==nc.keys()
    for key,old in oc.items():
        new=nc[key];assert len(old)==len(new)
        time_error=max(time_error,max(abs((t if t<=25 else 25+(t-25)/3.0)-u) for t,u in zip(old,new)))
rows=[]
for t,old in poses.items():
    target=t if t<=25 else 25+(t-25)/3.0;new=at(target)
    rows.append({'source_frame':t,'candidate_frame':target,'bone_basis_max_error':max(difference(m,new['bones'][n]) for n,m in old['bones'].items()),'prop_world_max_error':max(difference(m,new['props'][n]) for n,m in old['props'].items())})
report={'source_sha256':sha(source),'candidate_sha256':sha(candidate),'key_values_and_interpolation_unchanged':True,'key_time_max_error':time_error,'pose_samples':rows,'body_duration_ratio':(135-25)/(r['body_active_frames'][1]-25),'limits':'Complete curve-value/time comparison and18actual pose comparisons; native cloth intentionally resimulated, no continuous collision or anatomy certificate.'}
(OUT/'retime_checks.json').write_text(json.dumps(report,indent=2));print('RETIME_CHECKS',json.dumps(report),flush=True)
assert time_error<1e-5 and abs(report['body_duration_ratio']-3.0)<1e-5
assert max(x['bone_basis_max_error'] for x in rows)<1e-4
assert max(x['prop_world_max_error'] for x in rows)<1e-4
