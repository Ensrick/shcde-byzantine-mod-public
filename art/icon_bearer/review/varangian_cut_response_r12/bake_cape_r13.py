"""R12 body/banners intact; fresh native cape sees the actual body surface."""
import bpy,hashlib,json,shutil,struct,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'art/tools'))
import anim_cookbook as ac
EXECUTED=Path(__file__).read_text()
SOURCE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r12/icon_bearer_varangian_cut_response_r12_LOCAL.blend')
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r13')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)=='957a977d61ebd75abcb5bf8c1d17781291b5be67f8ede3de714a1a7b5a667521'
assert not OUT.exists(),'Preserve every prior simulation'
rep=json.loads((SOURCE.parent/'receipt.json').read_text());body=json.loads((SOURCE.parent/'body_receipt.json').read_text())
CHECKPOINT=SOURCE.parent/(SOURCE.parent.name+'_BODY_ONLY.blend');assert sha(CHECKPOINT)==body['body_sha256']
OUT.mkdir();INPUT=OUT/(OUT.name+'_INPUT.blend');FINAL=OUT/(OUT.name+'_LOCAL.blend')
source_cache=SOURCE.parent/('blendcache_'+SOURCE.stem);cache_dir=OUT/('blendcache_'+INPUT.stem)
shutil.copy2(SOURCE,INPUT);shutil.copytree(source_cache,cache_dir);shutil.copy2(CHECKPOINT,OUT/(OUT.name+'_BODY_ONLY.blend'))
body.update(revision='13',body_file=OUT.name+'_BODY_ONLY.blend',native_body_reused_from={'scene_sha256':sha(SOURCE),'body_sha256':sha(CHECKPOINT),'clock_and_equipped_motion':'Byte-identical R12 body checkpoint and accepted phase path; unchanged clasp, grasp and native clock'})
(OUT/'body_receipt.json').write_text(json.dumps(body,indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(INPUT),load_ui=False)
sc=bpy.context.scene;END=body['frames']['walk'][1];FIRST=body['retiming']['first'];LAST=body['retiming']['active_end']
old=rep['native_cloths'][0];src=bpy.data.objects[old['solver']];sm=next(m for m in src.modifiers if m.type=='CLOTH')
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=False
def copy_settings(a,b):
    for p in a.bl_rna.properties:
        if p.is_readonly or p.identifier=='rna_type':continue
        try:setattr(b,p.identifier,getattr(a,p.identifier))
        except (TypeError,ValueError,AttributeError):pass
# Construct modifiers in their original order without copying a PointCache.
cape=bpy.data.objects.new('IB_Cut_Response_R13_Cape',src.data.copy());sc.collection.objects.link(cape)
assert src.parent is None and len(cape.data.vertices)==3965
cape.matrix_world=src.matrix_world.copy()
for g in src.vertex_groups:cape.vertex_groups.new(name=g.name)
for oldmod in src.modifiers:
    mod=cape.modifiers.new(oldmod.name,oldmod.type)
    if oldmod.type=='CLOTH':
        cm=mod;copy_settings(oldmod.settings,cm.settings);copy_settings(oldmod.settings.effector_weights,cm.settings.effector_weights);copy_settings(oldmod.collision_settings,cm.collision_settings)
        cm.settings.rest_shape_key=cape.data.shape_keys.key_blocks['Basis']
    else:copy_settings(oldmod,mod)
assert [m.type for m in cape.modifiers]==[m.type for m in src.modifiers]
assert cm.name==sm.name and cm.settings.mass==sm.settings.mass and cm.settings.quality==12
cape.animation_data_create();cape.animation_data.action=src.animation_data.action.copy();cape.animation_data.action.name='IB_Cut_Response_R13_Air_Wind'
cape.animation_data.action.use_fake_user=True
cape.hide_render=False;cape.hide_viewport=False;cape.hide_set(False)
coll=bpy.data.collections.new('IB_Cut_Response_R13_Actual_Body_Colliders');sc.collection.children.link(coll)
for o in sm.collision_settings.collection.objects:coll.objects.link(o)
native=bpy.data.objects['Male_Peasant_Body'];actual=native.copy();actual.data=native.data.copy();actual.animation_data_clear()
actual.name='IB_Cut_Response_R13_Actual_Male_Peasant_Body';actual['collision_source']='Male_Peasant_Body';coll.objects.link(actual)
actual.hide_render=True;actual.hide_viewport=False;actual.hide_set(False)
if not any(m.type=='COLLISION' for m in actual.modifiers):actual.modifiers.new('Actual body collision','COLLISION')
actual.collision.thickness_outer=.003;actual.collision.thickness_inner=.001;actual.collision.cloth_friction=.05
actual.collision.use_culling=False;actual.collision.use_normal=False
cm.collision_settings.collection=coll
cache=cm.point_cache;cache.name=cape.name;cache.frame_start=1;cache.frame_end=END;cache.use_disk_cache=True
assert not cache.is_baked
flags=[]
for o in coll.objects:
    for m in o.modifiers:
        if m.type=='COLLISION':
            flags.append((o,m,m.show_viewport,m.show_render,o.hide_viewport));o.hide_viewport=False;o.hide_set(False);m.show_viewport=m.show_render=True
bpy.data.objects[old['object']].hide_render=True;bpy.data.objects[old['object']].hide_viewport=True
sc.frame_start,sc.frame_end,sc.render.fps=1,END,30;sc.frame_set(1);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(INPUT),compress=True)
for r in rep['native_cloths'][1:]:
    assert len(r['cache_manifest_sha256'])==END
    for name,h in r['cache_manifest_sha256'].items():assert sha(cache_dir/name)==sha(source_cache/name)==h
    r['cache_reused_from']='R12 byte-identical banner cache; unchanged native standard clock, banner forces/collisions, weighted pendants and print actions'
cm.show_viewport=cm.show_render=True
bpy.ops.object.select_all(action='DESELECT');cape.select_set(True);bpy.context.view_layer.objects.active=cape
print('## R13 native cape bake; actual body collider added, R12 inputs unchanged',END,flush=True)
with bpy.context.temp_override(point_cache=cache,object=cape,active_object=cape):bpy.ops.ptcache.bake(bake=True)
assert cache.is_baked
states={};manifest={}
for f in range(1,END+1):
    p=cache_dir/f'{cache.name}_{f:06}_00.bphys';raw=p.read_bytes();assert raw[:8]==b'BPHYSICS' and struct.unpack('<3i',raw[8:20])[1]==3965
    states[f]=np.frombuffer(raw[20:],dtype='<f4').reshape(3965,-1)[:,:3].copy();assert np.isfinite(states[f]).all();manifest[p.name]=sha(p)
display=cape.copy();display.data=cape.data.copy();display.name='IB_Cut_Response_R13_Cape_Display';sc.collection.objects.link(display)
display.animation_data_clear();display.shape_key_clear()
for m in list(display.modifiers):
    if m.type=='CLOTH':display.modifiers.remove(m)
display.shape_key_add(name='Basis');display.data.shape_keys.use_relative=False;keys=[]
for f in range(1,END+1):
    k=display.shape_key_add(name=f'R13 native cape {f}');k.interpolation='KEY_LINEAR';k.data.foreach_set('co',states[f].ravel());keys.extend((f,k.frame))
ac.write_keys('IB_Cut_Response_R13_Verbatim_Native_Cape',display.data.shape_keys,{('eval_time',0):keys}).use_fake_user=True
display.hide_render=False;display.hide_viewport=False;display.hide_set(False)
cape.hide_render=True;cape.hide_viewport=True;cm.show_viewport=cm.show_render=False
for o,m,v,r,h in flags:m.show_viewport=v;m.show_render=r;o.hide_viewport=h
actual.hide_viewport=True
for r in rep['native_cloths'][1:]:
    o=bpy.data.objects[r['object']];o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=True
rep['native_cloths'][0]={**old,'object':display.name,'solver':cape.name,'cache':cache.name,'cache_manifest_sha256':manifest,'cache_reused_from':None,'max_pin_error_mm_walk_frames':None,'cycle_to_cycle_mean_rms_mm':None,'last_cycle_vs_previous':{}}
rep.update(candidate_file=FINAL.name,source_complete_cloth_sha256=sha(SOURCE),additional_actual_cape_collider='Male_Peasant_Body',source_body_visibility={'hide_render':native.hide_render,'hide_viewport':native.hide_viewport},limits=['R12 body/clock and three banner caches/pendant/print actions intact; actual body added only to separate cape collision collection.','Native output verbatim; no force-return, mesh inflation, filtering or preview-only tail.','Reopened contact and pin audits follow; no export/install or author approval presumed.'])
sc.frame_start,sc.frame_end=FIRST,round(LAST);sc.frame_set(FIRST);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(INPUT),compress=True);shutil.copytree(cache_dir,OUT/('blendcache_'+FINAL.stem))
bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True);rep['candidate_sha256']=sha(FINAL)
(OUT/'receipt.json').write_text(json.dumps(rep,indent=1)+'\n');(OUT/'executed_cape_recipe.py').write_text(EXECUTED)
print('## R13 complete',rep['candidate_sha256'],flush=True)
