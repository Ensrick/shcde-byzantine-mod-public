"""60Hz native cape on the same physical driver; R12 banners frozen verbatim."""
import bpy,hashlib,json,math,shutil,struct,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'art/tools'));sys.path.insert(0,str(ROOT/'art/icon_bearer/review/varangian_cut_settle_r7'))
import anim_cookbook as ac
from clock import map_frame,source_phases
EXECUTED=Path(__file__).read_text()
SOURCE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r12/icon_bearer_varangian_cut_response_r12_LOCAL.blend')
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r14')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)=='957a977d61ebd75abcb5bf8c1d17781291b5be67f8ede3de714a1a7b5a667521'
assert not OUT.exists();OUT.mkdir()
INPUT=OUT/(OUT.name+'_INPUT.blend');FINAL=OUT/(OUT.name+'_LOCAL.blend')
rep=json.loads((SOURCE.parent/'receipt.json').read_text());body=json.loads((SOURCE.parent/'body_receipt.json').read_text())
shutil.copy2(SOURCE,INPUT)
source_cache=SOURCE.parent/('blendcache_'+SOURCE.stem);cache_dir=OUT/('blendcache_'+INPUT.stem)
shutil.copytree(source_cache,cache_dir)
bpy.ops.wm.open_mainfile(filepath=str(INPUT),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old_clock=body['retiming'].copy()
stretch=lambda f:1+2*(f-1)
def frame(f):sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=False
owners=[rig]+[bpy.data.objects[n] for n in ('IB_Mantle_Clasp','IB_Mantle_Fastening_-1','IB_Mantle_Fastening_1')]
props=[bpy.data.objects[n] for n in ('IB_Spathion','IB_Icon_Standard')]
reference={}
phases=[85+i/4 for i in range(181)]
for phase in phases:
    frame(map_frame(phase,old_clock));reference[phase]={'bones':{n:np.array(pb.matrix).copy() for n,pb in rig.pose.bones.items()},'props':{o.name:np.array(o.matrix_world).copy() for o in owners[1:]+props}}
def retime(owner,name):
    old=owner.animation_data.action;action=old.copy();action.name=name;action.use_fake_user=True
    for curve in action.fcurves:
        assert not curve.modifiers
        for key in curve.keyframe_points:
            key.co.x=stretch(key.co.x);key.handle_left.x=stretch(key.handle_left.x);key.handle_right.x=stretch(key.handle_right.x)
        curve.update()
    owner.animation_data.action=action
for o in owners:retime(o,'IB_Cut_Response_R14_'+o.name)
for n in range(1,6):retime(bpy.data.objects[f'IB_Cut_Response_R12_Pendant_{n}'],f'IB_Cut_Response_R14_Pendant_{n}')
retime(bpy.data.objects['IB_Cut_Response_R12_Conforming_Eagle_Print'].data.shape_keys,'IB_Cut_Response_R14_Print')
clock={**old_clock,'knots':[[s,stretch(f)] for s,f in old_clock['knots']],'first':stretch(old_clock['first']),'last':stretch(old_clock['last']),'active_end':stretch(old_clock['active_end']),'native_fps':60,'previous_native_fps':30,'frame_mapping':'new=1+2*(old-1); same seconds, not slower body motion'}
sc.render.fps=60
error=0.
for phase,snapshot in reference.items():
    frame(map_frame(phase,clock))
    error=max(error,max(float(np.abs(np.array(rig.pose.bones[n].matrix)-value).max()) for n,value in snapshot['bones'].items()),max(float(np.abs(np.array(bpy.data.objects[n].matrix_world)-value).max()) for n,value in snapshot['props'].items()))
assert error<1e-5,error
END=int(stretch(body['frames']['walk'][1]));FIRST=int(clock['first']);LAST=int(clock['active_end'])
body.update(revision='14',action=rig.animation_data.action.name,body_file=OUT.name+'_BODY_ONLY.blend',retiming=clock)
body['frames']={**body['frames'],'walk':[FIRST,END],'review':[FIRST,int(clock['last'])],'action':[FIRST,int(clock['last'])],'fps':60,'phase_frames':[stretch(f) for f in body['frames']['phase_frames']]}
body['native_temporal_refinement']={'baseline_sha256':sha(SOURCE),'body_source_phase_samples':len(phases),'max_equipped_matrix_error':error,'fps':60,'same_physical_duration':True,'banner_method':'Verbatim original30Hz native coordinates with keys mapped to60Hz; print and weighted pendant actions rebased identically. No new banner simulation or output filtering.'}
def copy_settings(a,b):
    for p in a.bl_rna.properties:
        if p.is_readonly or p.identifier=='rna_type':continue
        try:setattr(b,p.identifier,getattr(a,p.identifier))
        except (TypeError,ValueError,AttributeError):pass
def fresh_mesh(src,name,include_cloth=False):
    o=bpy.data.objects.new(name,src.data.copy());sc.collection.objects.link(o);o.matrix_world=src.matrix_world.copy()
    for key in src.keys():
        if key!='_RNA_UI':o[key]=src[key]
    for original in src.modifiers:
        if original.type=='CLOTH' and not include_cloth:continue
        mod=o.modifiers.new(original.name,original.type)
        if original.type=='CLOTH':
            copy_settings(original.settings,mod.settings);copy_settings(original.settings.effector_weights,mod.settings.effector_weights);copy_settings(original.collision_settings,mod.collision_settings)
        else:copy_settings(original,mod)
    return o
# Banners are independent of the cape. Freeze their actual native coordinates,
# preserving identical physical-time locations, weighted ornaments and print.
for r in rep['native_cloths'][1:]:
    src=bpy.data.objects[r['object']];display=fresh_mesh(src,'IB_Cut_Response_R14_Frozen_'+r['kind'])
    display.shape_key_clear();display.shape_key_add(name='Basis');display.data.shape_keys.use_relative=False;keys=[]
    for old_f in range(1,len(r['cache_manifest_sha256'])+1):
        name=f'{r["cache"]}_{old_f:06}_00.bphys';raw=(source_cache/name).read_bytes();assert sha(source_cache/name)==r['cache_manifest_sha256'][name]
        N=struct.unpack('<3i',raw[8:20])[1];assert N==len(display.data.vertices)
        co=np.frombuffer(raw[20:],dtype='<f4').reshape(N,-1)[:,:3]
        key=display.shape_key_add(name=f'R12 native banner {old_f}');key.interpolation='KEY_LINEAR';key.data.foreach_set('co',co.ravel());keys.extend((stretch(old_f),key.frame))
    ac.write_keys(display.name+'_Verbatim',display.data.shape_keys,{('eval_time',0):keys}).use_fake_user=True
    display.hide_render=False;display.hide_viewport=False;display['r86_walk_display']=True
    src.hide_render=True;src.hide_viewport=True
    r.update(object=display.name,solver=src.name,display_mode='verbatim30Hz native positions at same physical times on60Hz scene',source_native_fps=30,cache_reused_from='R12 exact cache/print/pendants, same physical driver; frozen display, not reused as a60Hz PointCache')
# Keep a checkpoint before the new cape simulation is constructed.
bpy.context.preferences.filepaths.save_version=0
frame(FIRST);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/body['body_file']),compress=True)
body['body_sha256']=sha(OUT/body['body_file']);(OUT/'body_receipt.json').write_text(json.dumps(body,indent=2)+'\n')
old=rep['native_cloths'][0];src=bpy.data.objects[old['solver']];sm=next(m for m in src.modifiers if m.type=='CLOTH')
cape=fresh_mesh(src,'IB_Cut_Response_R14_Cape',True);cm=next(m for m in cape.modifiers if m.type=='CLOTH')
assert len(cape.data.vertices)==3965
cape.animation_data_create();cape.animation_data.action=src.animation_data.action
retime(cape,'IB_Cut_Response_R14_Air_Wind')
cm.collision_settings.collision_quality=12
group=cape.vertex_groups[cm.settings.vertex_group_mass];pins=[v.index for v in cape.data.vertices if any(g.group==group.index and g.weight>.99999 for g in v.groups)];assert len(pins)==195
basis=np.array([v.co[:] for v in cape.data.shape_keys.key_blocks['Basis'].data])
for key in list(cape.data.shape_keys.key_blocks)[1:]:cape.shape_key_remove(key)
cape.data.shape_keys.use_relative=False
frame(1);chest0=(rig.matrix_world @ rig.pose.bones['spine_03'].matrix).copy();prev=None;keys=[]
for f in range(1,END+1):
    frame(f);D=np.array((rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted());co=basis @ D[:3,:3].T+D[:3,3]
    desired=co[pins].copy();target=desired if prev is None else (12*desired+prev)/13;co[pins]=target;prev=target
    key=cape.shape_key_add(name=f'R14 sewn input {f}');key.interpolation='KEY_LINEAR';key.data.foreach_set('co',co.astype(np.float32).ravel());keys.extend((f,key.frame))
ac.write_keys('IB_Cut_Response_R14_Sewn_Targets',cape.data.shape_keys,{('eval_time',0):keys}).use_fake_user=True
cm.settings.rest_shape_key=cape.data.shape_keys.key_blocks['Basis'];cape.hide_render=False;cape.hide_viewport=False;cape.hide_set(False)
cache=cm.point_cache;cache.name=cape.name;cache.frame_start=1;cache.frame_end=END;cache.use_disk_cache=True;assert not cache.is_baked
flags=[]
for o in cm.collision_settings.collection.objects:
    for m in o.modifiers:
        if m.type=='COLLISION':
            flags.append((o,m,m.show_viewport,m.show_render,o.hide_viewport));o.hide_viewport=False;o.hide_set(False);m.show_viewport=m.show_render=True
bpy.data.objects[old['object']].hide_render=True;bpy.data.objects[old['object']].hide_viewport=True
sc.frame_start,sc.frame_end=1,END;frame(1);bpy.ops.wm.save_as_mainfile(filepath=str(INPUT),compress=True)
cm.show_viewport=cm.show_render=True;bpy.ops.object.select_all(action='DESELECT');cape.select_set(True);bpy.context.view_layer.objects.active=cape
print('## R14 native60Hz cape; same physical motion, finer output/collision cadence',END,flush=True)
with bpy.context.temp_override(point_cache=cache,object=cape,active_object=cape):bpy.ops.ptcache.bake(bake=True)
assert cache.is_baked
display=fresh_mesh(cape,'IB_Cut_Response_R14_Cape_Display');display.shape_key_clear();display.shape_key_add(name='Basis');display.data.shape_keys.use_relative=False;keys=[];manifest={}
for f in range(1,END+1):
    p=cache_dir/f'{cache.name}_{f:06}_00.bphys';raw=p.read_bytes();assert raw[:8]==b'BPHYSICS' and struct.unpack('<3i',raw[8:20])[1]==3965
    co=np.frombuffer(raw[20:],dtype='<f4').reshape(3965,-1)[:,:3];assert np.isfinite(co).all();manifest[p.name]=sha(p)
    key=display.shape_key_add(name=f'R14 native cape {f}');key.interpolation='KEY_LINEAR';key.data.foreach_set('co',co.ravel());keys.extend((f,key.frame))
ac.write_keys('IB_Cut_Response_R14_Verbatim',display.data.shape_keys,{('eval_time',0):keys}).use_fake_user=True
display.hide_render=False;display.hide_viewport=False;display['r86_walk_display']=True;cape['r86_walk_display']=False
cape.hide_render=True;cape.hide_viewport=True;cm.show_viewport=cm.show_render=False
for o,m,v,r,h in flags:m.show_viewport=v;m.show_render=r;o.hide_viewport=h
rep['native_cloths'][0]={**old,'object':display.name,'solver':cape.name,'cache':cache.name,'cache_manifest_sha256':manifest,'max_pin_error_mm_walk_frames':None,'cycle_to_cycle_mean_rms_mm':None,'last_cycle_vs_previous':{},'cache_reused_from':None}
rep.update(candidate_file=FINAL.name,action=body['action'],body_sha256=body['body_sha256'],source_complete_cloth_sha256=sha(SOURCE),native_cape_fps=60,banner_native_fps=30,native_sampling_correction='Finer native cape cache and collision sampling at identical physical body/force timing; original banner coordinates preserved verbatim, not filtered',frames={**rep['frames'],'simulated':[1,END],'lead_in':[1,FIRST],'review_cycle':[FIRST,int(clock['last'])]},limits=['Author cloth review pending. Native resolution/collision trial requires saved-scene contact/temporal audits.','Original body/grips/materials protected. No frame blending toward a rest target, output projection/filtering, added standing tail or game writes.'])
sc.frame_start,sc.frame_end=FIRST,LAST;frame(FIRST);bpy.ops.wm.save_as_mainfile(filepath=str(INPUT),compress=True)
shutil.copytree(cache_dir,OUT/('blendcache_'+FINAL.stem));bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True)
rep['candidate_sha256']=sha(FINAL);(OUT/'receipt.json').write_text(json.dumps(rep,indent=1)+'\n');(OUT/'executed_recipe.py').write_text(EXECUTED)
print('## R14 complete',rep['candidate_sha256'],flush=True)
