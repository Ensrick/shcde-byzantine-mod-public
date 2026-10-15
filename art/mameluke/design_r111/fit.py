"""Bounded static cuff derivative and small whole-arm recovery clearance layer."""
from pathlib import Path
import ast,sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from mathutils import Quaternion
style=sys.argv[sys.argv.index('--')+1];src=read('design_r111/'+style+'_scene_receipt_FAILED_FIT_PROBE.json')
assert sha(src['scene'])==src['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=src['scene'])
presets=src['presets'];first=next(iter(presets.values()));activate(first);a.frame(1)
before=a.snapshot();r=bpy.data.objects[a.ACTOR]
original_name=metal(first);original=bpy.data.objects[original_name];original_geometry=a.g.geo(original)
ob=original.copy();ob.data=original.data.copy();ob.name='Mameluke_R111_'+style.title()+'_Combat_Cuff';bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;original.hide_render=True
assert not ob.data.shape_keys
for p in presets.values():p['combat_cuff']={'original':original_name,'derived':ob.name}
raw=np.array([v.co[:] for v in original.data.vertices],np.float32)
delta=read('design_r101/real_wrist_mesh_delta.json') if style=='scale' else read('design_r103/mesh_delta_final.json')
ids=np.array(delta['parts'][original_name]['changed_vertex_ids'],np.int32);assert len(ids)>100
text=(H.parent/'design_r100/fit_cuff.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='skin_world_matrix');env={'np':np,'bpy':bpy};exec(compile(ast.get_source_segment(text,node),str(H.parent/'design_r100/fit_cuff.py'),'exec'),env);skin=env['skin_world_matrix']
activate(first);a.frame(1)
wrist=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);elbow=np.array((r.matrix_world@r.pose.bones['lowerarm_r'].matrix).translation);axis=wrist-elbow;axis/=np.linalg.norm(axis)
attr=ob.data.attributes.new('R111_RAW_CUFF_ID','INT','POINT');attr.data.foreach_set('value',np.arange(len(raw),dtype=np.int32));ob.data.update();bpy.context.view_layer.update()
e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
try:
    actual_ids=np.empty(len(me.vertices),np.int32);me.attributes['R111_RAW_CUFF_ID'].data.foreach_get('value',actual_ids);world=np.array([list(e.matrix_world@v.co) for v in me.vertices]);lookup={int(i):world[j] for j,i in enumerate(actual_ids)}
finally:e.to_mesh_clear();ob.data.attributes.remove(attr);ob.data.update();bpy.context.view_layer.update()
maps={};vectors={};reconstruction=[]
for i in ids:
    i=int(i)
    if i not in lookup:continue
    m=skin(ob,ob.data.vertices[i]);point=(m@np.r_[raw[i],1])[:3];reconstruction.append(float(np.max(np.abs(point-lookup[i]))));assert reconstruction[-1]<2e-6
    t=float((point-wrist)@axis);radial=point-wrist-t*axis;radius=np.linalg.norm(radial)
    if radius<.005:continue
    fade=float(np.clip((t+.070)/.070,0,1));fade=fade*fade*(3-2*fade)
    if fade<=0:continue
    maps[i]=m;vectors[i]=(radial/radius*fade,axis*fade)
assert len(maps)>80
bad=[(row['id'],row['frame']) for row in src['failed_fit_samples'] if row['cuff'][original_name]['exposed_hand_crossings']]
trials=[];chosen=None
for setback in [0.,.002,.004]:
    if chosen:break
    for clearance in [.001,.002,.003,.004,.005,.006,.008]:
        ob.data.vertices.foreach_set('co',raw.reshape(-1))
        for i,m in maps.items():
            point=(m@np.r_[raw[i],1])[:3]+vectors[i][0]*clearance-vectors[i][1]*setback
            ob.data.vertices[i].co=(np.linalg.inv(m)@np.r_[point,1])[:3]
        ob.data.update();bpy.context.view_layer.update();failed=[];maximum=0;count=0
        for ident,f in bad:
            p=presets[ident];activate(p);a.frame(float(f));cuff=old.cuff_contacts({ob.name:cuff_scope(p)[ob.name]});count+=1;hits=cuff[ob.name]['exposed_hand_crossings'];maximum=max(maximum,hits)
            if hits:failed.append({'id':ident,'frame':f,'exposed_hand_crossings':hits});break
        row={'radial_clearance_m':clearance,'proximal_setback_m':setback,'tested_old_failed_samples':count,'maximum_exposed_hand_crossings':maximum,'failed':failed};trials.append(row)
        write(style+'_cuff_fit_trials.json',{'native_failed_probe':src['scene_sha256'],'trials':trials,'all_trials_start_from_original':True})
        print('## bounded cuff fit',style,clearance,setback,'checked',count,'failed',failed,flush=True)
        if not failed:chosen=row;break
assert chosen,'No8mm local relief/4mm lip setback clears original hand; preserve trials, change approach.'
final=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.flatnonzero(np.any(final!=raw,axis=1));assert set(changed)<=set(ids)
assert np.array_equal(final[np.setdiff1d(np.arange(len(raw)),changed)],raw[np.setdiff1d(np.arange(len(raw)),changed)])
assert a.g.geo(original)==original_geometry
write(style+'_combat_cuff_delta.json',{'original':original_name,'derived':ob.name,'source_geometry_sha256':original_geometry,'selected_original_region':len(ids),'changed_vertex_ids':changed.tolist(),'original_positions':raw[changed].tolist(),'fitted_positions':final[changed].tolist(),'maximum_raw_delta_m':float(np.linalg.norm(final[changed]-raw[changed],axis=1).max()),'selected_trial':chosen,'native_linear_skin_reconstruction_error_m':max(reconstruction),'scope':'Static radial cuff relief, smooth proximal70mm fade; optional at-most4mm lip setback. Separate original-mesh copy, no topology/UV/weights/shader/original/fist edits. All other vertices exact. Original inner lining retained.'})

# Scale's bulkier torso grazes the lance late in the medium-thrust recovery.
# Fit a small whole-chain clavicle rotation, preserving all source arm joints,
# wrist/grip, body drive, timing, and exact source endpoints.
layer=None
if style=='scale':
    p=presets['scale_lance_medium'];activate(p);b=r.pose.bones['clavicle_r'];old_action=r.animation_data.action;original_curve=a.g.digest([(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in old_action.fcurves])
    phases=np.arange(1,p['end']+.01,.5);bases=[];axes=[];original_hands=[]
    for f in phases:
        a.frame(float(f));bases.append(b.matrix_basis.copy());world=r.matrix_world@b.matrix;hand=(r.matrix_world@r.pose.bones['hand_r'].matrix).translation;pivot=world.translation;shoulder=(r.matrix_world@r.pose.bones['upperarm_r'].matrix).translation;spine=(r.matrix_world@r.pose.bones['spine_03'].matrix).translation
        outward=shoulder-spine;outward.z=0;outward.normalize();turn=(hand-pivot).cross(outward);assert turn.length>.01;turn.normalize();axes.append(world.to_quaternion().inverted()@turn);original_hands.append(hand.copy())
    candidate=old_action.copy();candidate.name='R111_scale_lance_medium_recovery_clearance';candidate.use_fake_user=True;p['actions'][a.ACTOR]=candidate.name
    path=b.path_from_id('rotation_euler');curves=[fc for fc in candidate.fcurves if fc.data_path==path];assert len(curves)==3
    def weight(f):
        if f<=71 or f>=101:return 0.
        if f<81:t=(f-71)/10;return t*t*(3-2*t)
        if f<=96:return 1.
        t=(101-f)/5;return t*t*(3-2*t)
    trials=[];selected=None
    for degrees in [1.,2.,3.,4.,5.,6.]:
        for fc in list(candidate.fcurves):
            if fc.data_path==path:candidate.fcurves.remove(fc)
        activate(p)
        maximum_hand=0
        for i,f in enumerate(phases):
            a.frame(float(f));loc,rot,scale=bases[i].decompose();b.matrix_basis=Matrix.LocRotScale(loc,rot@Quaternion(axes[i],math.radians(degrees)*weight(f)),scale);b.keyframe_insert('rotation_euler',frame=float(f));bpy.context.view_layer.update();limits(r);maximum_hand=max(maximum_hand,(r.matrix_world@r.pose.bones['hand_r'].matrix).translation.__sub__(original_hands[i]).length)
        for fc in candidate.fcurves:
            if fc.data_path==path:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
        failed=[];observations=[]
        for f in range(71,102,5):
            a.frame(f);c=old.weapon_contacts('lance');observations.append({'frame':f,'weapon':c})
            if c['unintended_crossings']:failed.append({'frame':f,'crossings':c['unintended_crossings']})
        row={'maximum_rotation_deg':degrees,'maximum_hand_displacement_m':maximum_hand,'observations':observations,'failed':failed};trials.append(row);write('scale_recovery_layer_trials.json',trials)
        print('## source recovery shoulder layer',degrees,'failed',failed,flush=True)
        if not failed:selected=row;break
    assert selected,'No6-degree whole-chain fit; preserve trials, change source-fit approach.'
    assert a.g.digest([(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in old_action.fcurves])==original_curve
    layer={'source_action':old_action.name,'new_action':candidate.name,'source_action_curve_sha256':original_curve,'chosen':selected,'changed_channels':[path],'window':'Zero through frame71; smooth rise71–81, held81–96, smooth release96–101. Original timing and endpoints. All right control values/limits and original fist fixed.'}
    write('scale_recovery_layer.json',layer)

checks={};all_failures=[];expect={}
for ident,p in presets.items():
    activate(p);rows=[];samples=[]
    for f in np.arange(1,p['end']+.01,.5):
        a.frame(float(f));limits(r)
        if (f-1)%5==0 or f==p['end']:
            cuff=old.cuff_contacts(cuff_scope(p));weapon=old.weapon_contacts(p['loadout']);row={'frame':float(f),'cuff':cuff,'weapon':weapon};rows.append(row)
            if cuff[metal(p)]['exposed_hand_crossings'] or weapon['unintended_crossings'] or weapon['weapon_floor_m']<=-.002:all_failures.append({'id':ident,**row})
        samples.append({'basis':np.array([b.matrix_basis for b in r.pose.bones]),'posed':np.array([b.matrix for b in r.pose.bones]),'horse_basis':np.array([b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones]),'world':np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])})
    checks[ident]={'samples':len(samples),'contacts':rows,'complete_recovery_error':max(a.err(samples[0][k],samples[-1][k]) for k in samples[0])};assert checks[ident]['complete_recovery_error']<2e-5
    expect[ident]=samples;print('## fitted complete physical melee pass',ident,'failures',len(all_failures),flush=True)
protected=a.verify_protected(before);activate(next(iter(presets.values())));bpy.context.scene['Mameluke_R111_presets']=json.dumps(presets)
path=O/('Mameluke_R111_'+style.title()+'_Melee'+('_FAILED_FITTING' if all_failures else '')+'.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));a.verify_protected(before)
for ident,p in presets.items():
    activate(p);r=bpy.data.objects[a.ACTOR];maxima={k:0 for k in ['basis','posed','horse_basis','world']}
    for i,f in enumerate(np.arange(1,p['end']+.01,.5)):
        a.frame(float(f));limits(r)
        now={'basis':[b.matrix_basis for b in r.pose.bones],'posed':[b.matrix for b in r.pose.bones],'horse_basis':[b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones],'world':[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]}
        for k in maxima:maxima[k]=max(maxima[k],a.err(now[k],expect[ident][i][k]))
    assert max(maxima.values())<2e-5;checks[ident]['saved_reopened_errors']=maxima
    print('## reopened fitted native melee',ident,maxima,flush=True)
write(style+'_scene_receipt'+('_FAILED_FITTING' if all_failures else '')+'.json',{'scene':str(path),'scene_sha256':digest,'appearance':src['appearance'],'sources':SOURCES,'original_replay_receipt':style+'_scene_receipt_FAILED_FIT_PROBE.json','presets':presets,'checks':checks,'protected':protected,'failed_fit_samples':all_failures,'static_cuff_derivative':style+'_combat_cuff_delta.json','optional_source_recovery_layer':layer,'scope':'Original complete source motions with static millimetre cuff clearance and, scale medium lance only, bounded whole-arm recovery fit. Original actors, original failed/source actions and artwork retained unchanged. Full saved native replay, integer/half-frame limits; actual cuff/held-weapon samples every5 native frames. Native visual review remains pending.','author_review':'pending','installed':False})
assert not all_failures,('Fitted physical gates failed; retained',len(all_failures))
