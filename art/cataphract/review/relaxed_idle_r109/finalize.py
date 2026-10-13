"""Freeze only checked raw secondary motion onto the protected native idle."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
mode=sys.argv[-1];dest=W/f'Cataphract_Relaxed_{mode}_R109N.blend';assert not dest.exists()
reference=read(W/f'{mode}_protected.json');rec=reference['source'];p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
fit=read(H/f'{mode}_fit_receipt_N.json');cache=R/fit['cache'];assert sha(cache)==fit['cache_sha256']
assert fit['source_local_motion_difference_m']<1e-12 and fit['raw_loop_seam_m']<4e-6
cloth=np.load(cache)['last_cycle']
# Reuse plume only after checking ALL native source plume/helmet samples, not
# because both files are called idle. This is one shared secondary cache.
gentle=np.load(W/'head_turn_input_A.npz');current=np.load(W/f'{mode}_input_A.npz')
assert np.max(np.abs(current['plume']-gentle['plume']))<3e-6
assert np.max(np.abs(current['helmets']-gentle['helmets']))<3e-6
plume=np.load(W/'head_turn_plume_A.npz')['raw']
assert cloth.shape==(145,285,3) and plume.shape==(145,52,3)
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;retain();s.frame_set(0);bpy.context.view_layer.update()
approved=read(H.parent/'helmet_steel_r108/author_approval.json');assert sha(R/approved['scene'])==approved['scene_sha256']
names=read(H.parent/'helmet_steel_r108/scene_receipt.json')['materials'];names=[m['candidate'] for m in names]
with bpy.data.libraries.load(str(R/approved['scene']),link=False) as (_,dst):dst.materials=list(names)
helmet=bpy.data.objects['R97_Cataphract_Helmet']
for i,m in enumerate(dst.materials):
    assert graph(m)==reference['helmet_graphs'][i];helmet.material_slots[i].link='OBJECT';helmet.material_slots[i].material=m
for name,buffer,label in [('R97_Cataphract_Native_Cloth_Cloak_R1',cloth,'Cloth'),('R97_Cataphract_Plume',plume,'Plume')]:
    source=bpy.data.objects[name];ob=source.copy();ob.data=source.data.copy();ob.name='R109_Current_Idle_'+label;s.collection.objects.link(ob)
    pattern=np.array([list(v.co) for v in source.data.shape_keys.key_blocks['Tailored_flat_rest_pattern'].data]) if label=='Cloth' else None
    source.hide_render=True;ob.animation_data_clear();ob.parent=None;ob.matrix_world=Matrix.Identity(4)
    keys(ob,buffer,list(range(145)),'R109_Raw_Secondary_')
    ob.data.vertices.foreach_set('co',buffer[0].astype(np.float32).ravel());ob.data.update()
    if pattern is not None:
        rest=ob.shape_key_add(name='Tailored_flat_rest_pattern');rest.data.foreach_set('co',pattern.astype(np.float32).ravel());rest.value=0
        assert c.digest([list(v.co) for v in rest.data])==fit['physical_pattern_sha256']
    for mod in ob.modifiers:
        if mod.type=='CLOTH':mod.show_render=mod.show_viewport=False;mod.settings.rest_shape_key=rest
    # Rendering uses the original smoothing/thickness after native raw physics.
    for mod in ob.modifiers:
        if mod.type in ['SOLIDIFY','SUBSURF']:mod.show_render=mod.show_viewport=True
    for fc in ob.data.shape_keys.animation_data.action.fcurves:fc.modifiers.new('CYCLES')
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
actual=protected();fail=[]
for field,expected in reference['assets'].items():
    for name,value in expected.items():
        if actual[field].get(name)!=value:fail.append((field,name))
assert not fail,fail
for f,expected in enumerate(reference['rigs']):
    s.frame_set(f);bpy.context.view_layer.update();assert all(c.rig_hash(bpy.data.objects[n])==v for n,v in expected.items()),f
s.frame_start=0;s.frame_end=143;s.render.fps=40;s.frame_set(0);bpy.context.view_layer.update();retain();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(H/f'{mode}_scene_receipt.json').write_text(json.dumps({'scene':dest.relative_to(R).as_posix(),'scene_sha256':sha(dest),'source':rec['scene'],'source_sha256':rec['scene_sha256'],'helmet_approval':approved['scene_sha256'],'protected_assets_and_all145_rig_poses':True,'cloth_fit_receipt':f'{mode}_fit_receipt_N.json','cloth':fit['method'],'plume':'Idle-specific damped original rings with helmet collision and exact original root; one shared head-turn cache after all145 source plume/helmet samples match. No hand or rig changes.','period_frames':144,'fps':40,'status':'PROPOSED; reopened complete contacts and visual review required. No export/install.'},indent=2)+'\n',encoding='utf8')
print('## R109 native complete idle saved',mode,flush=True)
