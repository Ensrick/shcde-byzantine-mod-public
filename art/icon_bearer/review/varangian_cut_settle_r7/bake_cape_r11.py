"""Rebake only native cape wind; preserve the identical R10 body and banners."""
import argparse,bpy,hashlib,json,math,shutil,struct,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/'art/tools'))
from clock import map_frame
import anim_cookbook as ac
ap=argparse.ArgumentParser();ap.add_argument('--source-sha',required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
SOURCE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r10/icon_bearer_varangian_cut_settle_r10_LOCAL.blend')
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r11')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rep=json.loads((SOURCE.parent/'receipt.json').read_text())
assert sha(SOURCE)==a.source_sha==rep['candidate_sha256']
assert not OUT.exists(),'Fresh revision only; preserve every prior trial'
body=json.loads((SOURCE.parent/'body_receipt.json').read_text());clock=body['retiming']
CHECKPOINT=SOURCE.parent/(SOURCE.parent.name+'_BODY_ONLY.blend')
assert sha(CHECKPOINT)==body['body_sha256']=='ce416cec3315ebb0b91d9e479947f09cb83d055c08a4036242ae5e15452a0b12'
OUT.mkdir();INPUT=OUT/(OUT.name+'_INPUT.blend');FINAL=OUT/(OUT.name+'_LOCAL.blend')
source_cache=SOURCE.parent/('blendcache_'+SOURCE.stem)
cache_dir=OUT/('blendcache_'+INPUT.stem)
# Open an isolated scene/cache copy before touching any copied modifier cache.
# Even Blender's internal cache disposal must not address the protected source.
shutil.copy2(SOURCE,INPUT);shutil.copytree(source_cache,cache_dir)
shutil.copy2(CHECKPOINT,OUT/(OUT.name+'_BODY_ONLY.blend'))
body.update(revision='11',prefix='IB_Cut_Settle_R11_',body_file=OUT.name+'_BODY_ONLY.blend')
body['native_body_reused_from']={'scene_sha256':sha(SOURCE),'body_sha256':sha(CHECKPOINT),'clock_and_equipped_motion':'Byte-identical R10 body, clasp actions, grasp and phase clock; no pose or attachment changes'}
(OUT/'body_receipt.json').write_text(json.dumps(body,indent=2)+'\n')
(HERE/'body_receipt.json').write_text(json.dumps(body,indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(INPUT),load_ui=False)
sc=bpy.context.scene;END=body['frames']['walk'][1];FIRST=clock['first'];LAST=clock['active_end']
oldrep=rep['native_cloths'][0];src=bpy.data.objects[oldrep['solver']]
sm=next(m for m in src.modifiers if m.type=='CLOTH')
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=False

def copy_settings(x,y):
    for p in x.bl_rna.properties:
        if p.is_readonly or p.identifier=='rna_type':continue
        try:setattr(y,p.identifier,getattr(x,p.identifier))
        except (TypeError,ValueError,AttributeError):pass

cape=src.copy();cape.data=src.data.copy();cape.name='IB_Cut_Settle_R11_Cape'
sc.collection.objects.link(cape);cape.animation_data_clear()
assert cape.parent is None and len(cape.data.vertices)==3965
mod_index=list(cape.modifiers).index(next(m for m in cape.modifiers if m.type=='CLOTH'))
for m in list(cape.modifiers):
    if m.type=='CLOTH':cape.modifiers.remove(m)
cm=cape.modifiers.new('R11 fresh native cape cloth','CLOTH')
copy_settings(sm.settings,cm.settings);copy_settings(sm.settings.effector_weights,cm.settings.effector_weights);copy_settings(sm.collision_settings,cm.collision_settings)
cape.hide_render=False;cape.hide_viewport=False;cape.hide_set(False)
bpy.context.view_layer.objects.active=cape
while list(cape.modifiers).index(cm)>mod_index:
    bpy.ops.object.modifier_move_up(modifier=cm.name)
assert cm.settings.mass==sm.settings.mass and cm.settings.quality==sm.settings.quality==12
DAMP=sm.settings.air_damping
assert DAMP==cm.settings.air_damping==10==cm.settings.bl_rna.properties['air_damping'].hard_max
assert cm.settings.effector_weights.collection==sm.settings.effector_weights.collection
wind_objects=[o for o in cm.settings.effector_weights.collection.objects if o.field.type=='WIND']
assert wind_objects and all(o.field.noise==0 for o in wind_objects)
start,peak,fade0,fade1=FIRST,map_frame(101.47424265979264,clock),map_frame(107.11280387118028,clock),map_frame(115,clock)
smooth=lambda u:(lambda t:t*t*(3-2*t))(max(0.,min(1.,u)))
wind=[];air=[]
for f in range(1,END+1):
    strength=smooth((f-start)/(peak-start)) if f<=fade0 else 1-smooth((f-fade0)/(fade1-fade0))
    wind.extend((f,strength));air.extend((f,DAMP))
ac.write_keys('IB_Cut_Settle_R11_Native_Wind_Envelope',cape,{(cm.settings.effector_weights.path_from_id('wind'),0):wind,(cm.settings.path_from_id('air_damping'),0):air}).use_fake_user=True
cache=cm.point_cache;cache.name=cape.name;cache.frame_start=1;cache.frame_end=END;cache.use_disk_cache=True
assert not cache.is_baked,'New modifier must not own the old cache'
flags=[]
for o in cm.collision_settings.collection.objects:
    for m in o.modifiers:
        if m.type=='COLLISION':
            flags.append((o,m,m.show_viewport,m.show_render,o.hide_viewport))
            o.hide_viewport=False;o.hide_set(False);m.show_viewport=m.show_render=True
bpy.data.objects[oldrep['object']].hide_render=True
bpy.data.objects[oldrep['object']].hide_viewport=True
sc.frame_start,sc.frame_end,sc.render.fps=1,END,30;sc.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(INPUT),compress=True)
cache_dir.mkdir(exist_ok=True)
# The original production recipe bakes these independently. Their body/pole,
# force inputs and collisions are unchanged. Preserve their complete caches,
# conforming print and weighted-pendant actions rather than simulate them again.
for r in rep['native_cloths'][1:]:
    assert len(r['cache_manifest_sha256'])==END
    for name,h in r['cache_manifest_sha256'].items():
        p=source_cache/name;assert sha(p)==h
        shutil.copy2(p,cache_dir/name);assert sha(cache_dir/name)==h
    r['cache_reused_from']='R10 identical native body/standard clock; byte-exact cache and pendant/print actions'
cm.show_viewport=cm.show_render=True
bpy.ops.object.select_all(action='DESELECT');cape.select_set(True);bpy.context.view_layer.objects.active=cape
print('## R11 native cape only; wind fades before late recovery',{'first':FIRST,'peak':peak,'fade0':fade0,'zero':fade1,'end':LAST},flush=True)
with bpy.context.temp_override(point_cache=cache,object=cape,active_object=cape):bpy.ops.ptcache.bake(bake=True)
assert cache.is_baked
files=sorted(cache_dir.glob(cache.name+'_*.bphys'));assert len(files)==END
states={};manifest={}
for f,p in enumerate(files,1):
    assert p.name==f'{cache.name}_{f:06}_00.bphys'
    b=p.read_bytes();assert b[:8]==b'BPHYSICS'
    n=struct.unpack('<3i',b[8:20])[1];assert n==3965
    states[f]=np.frombuffer(b[20:],dtype='<f4').reshape(n,-1)[:,:3].copy()
    assert np.isfinite(states[f]).all();manifest[p.name]=sha(p)
display=cape.copy();display.data=cape.data.copy();display.name='IB_Cut_Settle_R11_Cape_Display'
sc.collection.objects.link(display);display.animation_data_clear();display.shape_key_clear()
for m in list(display.modifiers):
    if m.type=='CLOTH':display.modifiers.remove(m)
display.shape_key_add(name='Basis');display.data.shape_keys.use_relative=False;keys=[]
for f in range(1,END+1):
    k=display.shape_key_add(name=f'R11 native cape {f}');k.interpolation='KEY_LINEAR';k.data.foreach_set('co',states[f].ravel());keys.extend((f,k.frame))
ac.write_keys('IB_Cut_Settle_R11_Verbatim_Native_Cape',display.data.shape_keys,{('eval_time',0):keys}).use_fake_user=True
display.hide_render=False;display.hide_viewport=False;display.hide_set(False)
cape.hide_render=True;cape.hide_viewport=True;cm.show_viewport=cm.show_render=False
for o,m,v,r,h in flags:m.show_viewport=v;m.show_render=r;o.hide_viewport=h
for r in rep['native_cloths'][1:]:
    o=bpy.data.objects[r['object']]
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=True
    o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
new=dict(oldrep);new.update(object=display.name,solver=cape.name,cache=cache.name,cache_manifest_sha256=manifest,max_pin_error_mm_walk_frames=None,cycle_to_cycle_mean_rms_mm=None,last_cycle_vs_previous={},cache_reused_from=None)
rep['native_cloths'][0]=new
rep.update(candidate_file=FINAL.name,body_sha256=body['body_sha256'],source_complete_cloth_sha256=sha(SOURCE),cape_air_damping=DAMP,cape_settle_drag=[DAMP,DAMP,'constant actual R10 native damping; prior request12 clamped to10'],cape_field='Native noiseless headwind5 during cut, smooth force weight0 ->1 ->0; gravity/actual air10 through late recovery',cape_wind_envelope={'first':start,'peak':peak,'fade_start':fade0,'zero':fade1,'weights':[0,1,0],'air_damping':DAMP,'mass':cm.settings.mass},loop_seam_at_review_window={},limits=['Native cape rebaked; three independent R10 banner caches and weighted-pendant/print actions preserved byte-exact.','Cape pin-error diagnostic not remeasured; actual equipped endpoint/contact audit follows.','No filtering, vertex projection, forced return or preview-only recovery tail. Author review pending; no game writes.'])
sc.frame_start,sc.frame_end=FIRST,round(LAST);sc.frame_set(FIRST);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(INPUT),compress=True)
shutil.copytree(cache_dir,OUT/('blendcache_'+FINAL.stem))
bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True)
rep['candidate_sha256']=sha(FINAL)
(OUT/'receipt.json').write_text(json.dumps(rep,indent=1)+'\n');(HERE/'receipt.json').write_text(json.dumps(rep,indent=1)+'\n')
(OUT/'executed_cape_recipe.py').write_text(Path(__file__).read_text())
print('## R11 complete',rep['candidate_sha256'],flush=True)
