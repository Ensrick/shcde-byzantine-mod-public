"""Verify effective physical inputs, preserved target mesh and real sewn pins."""
import bpy,hashlib,json,math,sys,struct
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from clock import map_frame,source_phases
OUT=Path(bpy.data.filepath).parent;rep=json.loads((OUT/'receipt.json').read_text());body=json.loads((OUT/'body_receipt.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==rep['candidate_sha256']
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
candidate=Path(bpy.data.filepath)
source=candidate.parent.parent/'icon_bearer_varangian_cut_settle_r10/icon_bearer_varangian_cut_settle_r10_LOCAL.blend'
assert sha(source)==rep['source_complete_cloth_sha256']=='232c41c357140c8a7a8dc69f121b8ddc5ac598d162ab1c048a12ddfce40b7c2d'
mapped=[map_frame(f,body['retiming']) for f in source_phases(body['retiming'])]
owners=['IB_Mantle_Clasp','IB_Mantle_Fastening_-1','IB_Mantle_Fastening_1','IB_Spathion','IB_Icon_Standard']+[f'IB_Cut_Settle_R10_Pendant_{i}' for i in range(1,6)]
def equipped_snapshot():
    r=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    return {**{n:np.array(pb.matrix_basis).copy() for n,pb in r.pose.bones.items()},**{n:np.array(bpy.data.objects[n].matrix_world).copy() for n in owners}}
def read_snapshots():
    rows={}
    for f in mapped:
        bpy.context.scene.frame_set(round(f));bpy.context.view_layer.update();rows[f]=equipped_snapshot()
    return rows
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);reference=read_snapshots()
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);actual=read_snapshots()
matrix_error=max(float(np.abs(actual[f][n]-m).max()) for f,snap in reference.items() for n,m in snap.items())
assert matrix_error<1e-5,'Body, grasp, clasp or weighted-pendant actions changed'
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
new=bpy.data.objects[rep['native_cloths'][0]['solver']];old=bpy.data.objects['IB_Cut_Settle_R10_Cape']
nm=next(m for m in new.modifiers if m.type=='CLOTH');om=next(m for m in old.modifiers if m.type=='CLOTH')
# The saved render uses a frozen display and hides the native solver. Hidden
# object RNA can retain its last value. Evaluate the solver's animation with
# the same object visibility as the bake, but leave the simulation disabled.
new.hide_viewport=False;new.hide_set(False);nm.show_viewport=False
old.hide_viewport=False;old.hide_set(False);om.show_viewport=False
sc.frame_set(1);bpy.context.view_layer.update()
def target_hash(o):
    h=hashlib.sha256()
    for k in o.data.shape_keys.key_blocks:
        a=np.empty(len(k.data)*3,dtype='<f4');k.data.foreach_get('co',a);h.update(a.tobytes())
    return h.hexdigest()
assert target_hash(new)==target_hash(old),'Copied sewn target shape geometry changed'
properties=('mass','quality','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','tension_damping','compression_damping','shear_damping','bending_damping','vertex_group_mass')
settings={p:getattr(nm.settings,p) for p in properties}
assert all(settings[p]==getattr(om.settings,p) for p in properties)
assert settings['air_damping']==10
g=new.vertex_groups[nm.settings.vertex_group_mass]
pins=[v.index for v in new.data.vertices if any(x.group==g.index and x.weight>=.999 for x in v.groups)]
assert len(pins)==rep['native_cloths'][0]['pins']==195
base=np.array([k.co[:] for k in new.data.shape_keys.key_blocks[0].data])[pins]
chest0=(rig.matrix_world @ rig.pose.bones['spine_03'].matrix).copy()
cache=OUT/('blendcache_'+OUT.name+'_LOCAL');cache_name=rep['native_cloths'][0]['cache']
rows=[]
for source in source_phases(body['retiming']):
    f=map_frame(source,body['retiming']);assert f==round(f)
    sc.frame_set(round(f));bpy.context.view_layer.update()
    D=np.array((rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted())
    desired=base @ D[:3,:3].T+D[:3,3]
    b=(cache/f'{cache_name}_{round(f):06}_00.bphys').read_bytes();n=struct.unpack('<3i',b[8:20])[1];assert n==3965
    actual=np.frombuffer(b[20:],dtype='<f4').reshape(n,-1)[:,:3][pins]
    rows.append({'source_frame':source,'native_frame':f,'pin_error_max_mm':float(np.linalg.norm(actual-desired,axis=1).max()*1000),'actual_air':nm.settings.air_damping,'actual_wind_weight':nm.settings.effector_weights.wind})
assert max(r['pin_error_max_mm'] for r in rows)<.1
assert rows[0]['actual_wind_weight']==rows[-1]['actual_wind_weight']==0
wind_check={'candidate_sha256':rep['candidate_sha256'],'solver_object_activated_without_simulation':True,'rows':rows,'curve_path':nm.settings.effector_weights.path_from_id('wind'),'curve_values':[(f,float(new.animation_data.action.fcurves.find(nm.settings.effector_weights.path_from_id('wind'),index=0).evaluate(f))) for f in mapped]}
(HERE/'native_wind_evaluation.json').write_text(json.dumps(wind_check,indent=2)+'\n')
assert max(r['actual_wind_weight'] for r in rows)>.99
assert all(r['actual_wind_weight']==0 for r in rows if r['source_frame']>=115)
for r in rep['native_cloths'][1:]:
    for name,h in r['cache_manifest_sha256'].items():assert sha(cache/name)==h
result={'candidate_sha256':rep['candidate_sha256'],'effective_preserved_settings':settings,'source_wind_only_changed':True,'sewn_target_shape_sha256':target_hash(new),'native_equipped_and_pendant_matrix_max_error':matrix_error,'preserved_pose_samples':len(mapped),'pins':len(pins),'actual_pin_sample_count':len(rows),'actual_pin_max_error_mm':max(r['pin_error_max_mm'] for r in rows),'copied_banner_cache_files_verified':sum(len(r['cache_manifest_sha256']) for r in rep['native_cloths'][1:]),'rows':rows,'limits':'38 actual rendered source phases; does not certify continuous pin contact or all garment clearance. Cache header/mass/collision/preservation checks accompany saved-scene equipped audit.'}
(HERE/'native_inputs_audit.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'native_inputs_audit.json').write_text(json.dumps(result,indent=2)+'\n')
print('## actual native inputs',json.dumps({k:v for k,v in result.items() if k!='rows'}),flush=True)
