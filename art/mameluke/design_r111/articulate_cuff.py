"""Pose-preserving wrist skinning on a separate original-cuff copy; no hand edits."""
from pathlib import Path
import ast,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
style=sys.argv[sys.argv.index('--')+1];src=read('design_r111/'+style+'_scene_receipt_FAILED_FIT_PROBE.json')
extended='--extended' in sys.argv
assert sha(src['scene'])==src['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=src['scene'])
presets=src['presets'];first=next(iter(presets.values()));activate(first);a.frame(1);r=bpy.data.objects[a.ACTOR]
original_name=metal(first);original=bpy.data.objects[original_name];original_hash=a.g.geo(original)
ob=original.copy();ob.data=original.data.copy();ob.name='Mameluke_R111_'+style.title()+'_Articulated_Cuff';bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;original.hide_render=True
for p in presets.values():p['combat_cuff']={'original':original_name,'derived':ob.name}
raw=np.array([v.co[:] for v in original.data.vertices],np.float32)
delta=read('design_r101/real_wrist_mesh_delta.json') if style=='scale' else read('design_r103/mesh_delta_final.json')
ids=np.array(delta['parts'][original_name]['changed_vertex_ids'],np.int32);assert len(ids)>100
text=(H.parent/'design_r100/fit_cuff.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='skin_world_matrix');env={'np':np,'bpy':bpy};exec(compile(ast.get_source_segment(text,node),'R111_native_skin_matrix','exec'),env);skin=env['skin_world_matrix']
activate(first);a.frame(1);wrist=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);elbow=np.array((r.matrix_world@r.pose.bones['lowerarm_r'].matrix).translation);axis=wrist-elbow;axis/=np.linalg.norm(axis)
source_points={int(i):(skin(ob,ob.data.vertices[int(i)])@np.r_[raw[int(i)],1])[:3] for i in ids}
names={g.index:g.name for g in ob.vertex_groups};hand=ob.vertex_groups.get('hand_r') or ob.vertex_groups.new(name='hand_r');weight_rows=[];original_weights={}
for i,point in source_points.items():
    v=ob.data.vertices[i];t=float((point-wrist)@axis);fade=float(np.clip((t+.060)/.055,0,1));fade=fade*fade*(3-2*fade)
    if fade<=0:continue
    groups=[(names[w.group],float(w.weight)) for w in v.groups if names.get(w.group) in r.data.bones and r.data.bones[names[w.group]].use_deform]
    total=sum(w for _,w in groups);assert total>.5
    original_weights[i]=groups
    for n,w in groups:ob.vertex_groups[n].add([i],w*(1-fade),'REPLACE')
    old_hand=next((w for n,w in groups if n=='hand_r'),0)
    hand.add([i],old_hand*(1-fade)+total*fade,'REPLACE')
    m=skin(ob,v);ob.data.vertices[i].co=(np.linalg.inv(m)@np.r_[point,1])[:3]
    weight_rows.append({'id':i,'forearm_station_m':t,'hand_blend':fade,'before_deform_weights':groups,'after_deform_weights':[(g.name,next((w.weight for w in v.groups if w.group==g.index),0)) for g in ob.vertex_groups if g.name in r.data.bones and r.data.bones[g.name].use_deform and any(w.group==g.index for w in v.groups)]})
ob.data.update();bpy.context.view_layer.update();assert len(weight_rows)>80
reconstruction=max(float(np.max(np.abs((skin(ob,ob.data.vertices[i])@np.r_[ob.data.vertices[i].co[:],1])[:3]-point))) for i,point in source_points.items());assert reconstruction<2e-6
skinned_raw=np.array([v.co[:] for v in ob.data.vertices],np.float32)
reference_maps={i:skin(ob,ob.data.vertices[i]) for i in original_weights};trials=[];chosen=None
for clearance in ([.004,.005,.006] if extended else [0.,.001,.002,.003]):
    activate(first);a.frame(1);ob.data.vertices.foreach_set('co',skinned_raw.reshape(-1))
    for i,m in reference_maps.items():
        point=source_points[i];t=float((point-wrist)@axis);radial=point-wrist-t*axis;rad=np.linalg.norm(radial)
        fade=float(np.clip((t+.060)/.055,0,1));fade=fade*fade*(3-2*fade)
        if rad>.005:ob.data.vertices[i].co=(np.linalg.inv(m)@np.r_[point+radial/rad*fade*clearance,1])[:3]
    ob.data.update();bpy.context.view_layer.update();observations=[];failed=[]
    for ident,p in presets.items():
        activate(p)
        for f in range(1,p['end']+1,5):
            a.frame(f);c=old.cuff_contacts({ob.name:cuff_scope(p)[ob.name]});row={'id':ident,'frame':f,'cuff':c};observations.append(row)
            if c[ob.name]['exposed_hand_crossings']:failed.append(row);break
        if failed:break
    trial={'radial_clearance_m':clearance,'observations':observations,'failures':failed};trials.append(trial);write(style+'_articulated_cuff_trials'+('_extended' if extended else '')+'.json',trials)
    print('## anatomical cuff skin trial',style,clearance,'checked',len(observations),'failures',[(v['id'],v['frame'],v['cuff'][ob.name]['exposed_hand_crossings']) for v in failed],flush=True)
    if not failed:chosen=trial;break
assert chosen,'Pose-preserving cuff skinning did not clear raw original exposed-hand gate; preserve results.'
assert a.g.geo(original)==original_hash
final=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.flatnonzero(np.any(final!=raw,axis=1));assert set(changed)<=set(ids)
bpy.context.scene['Mameluke_R111_presets']=json.dumps(presets);activate(first)
path=O/('Mameluke_R111_'+style.title()+'_Articulated_Cuff_Intermediate.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
write(style+'_articulated_cuff_receipt.json',{'scene':str(path),'scene_sha256':sha(path),'source':src['scene_sha256'],'original':original_name,'original_geometry_sha256':original_hash,'derived':ob.name,'allowed_original_vertex_ids':ids.tolist(),'changed_vertex_ids':changed.tolist(),'original_positions':raw[changed].tolist(),'final_positions':final[changed].tolist(),'weight_changes':weight_rows,'reference_pose_reconstruction_error_m':reconstruction,'selected_trial':chosen,'scope':'Separate copy with distal wrist skinning blended from unchanged forearm to original hand_r over60–5mm proximal to joint. Original source reference surface preserved, aside from selected0–3mm radial relief. No hand/finger, original geometry, topology, UV, material, original weighting or guard change. Complete native/visual validation still required.','author_review':'pending','installed':False})
