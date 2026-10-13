"""Current evaluated exterior cloth contacts; retain real meshes for final checks."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
sys.path.insert(0,str(R/'art/cataphract/candidates/varangian_torso_r1'))
from native_cloak import exterior_field
rec=read(H/'head_turn_setup_receipt_I.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;cape=bpy.data.objects['R109_Current_Idle_Cloth']
mod=next(m for m in cape.modifiers if m.type=='CLOTH');mod.show_viewport=mod.show_render=False
def capture(x):return {p.identifier:getattr(x,p.identifier) for p in x.bl_rna.properties if p.identifier!='rna_type' and not p.is_readonly}
settings=capture(mod.settings);collisions=capture(mod.collision_settings);weights=capture(mod.settings.effector_weights)
base=mod.collision_settings.collection
source={o.name.removeprefix('R109 Collider '):o for o in base.objects}
groups={'back':['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots'],
        'top':['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R13_Arched_Tail_Opening_Leather']}
points={k:[] for k in groups};tris={}
for f in range(1,146):
    s.frame_set(f);bpy.context.view_layer.update()
    for kind,names in groups.items():
        a,t=exterior_field([source[n] for n in names],kind)
        points[kind].append(a)
        if kind not in tris:tris[kind]=t
        else:assert np.array_equal(t,tris[kind])
    if f%36==1:print('## R109 actual exterior fields captured',f,flush=True)
collection=bpy.data.collections.new('R109J Current Evaluated Exterior Contacts');s.collection.children.link(collection)
for kind in groups:
    a=np.array(points[kind]);me=bpy.data.meshes.new('R109J '+kind+' current exterior');me.from_pydata(a[0].tolist(),[],tris[kind].tolist());me.update()
    ob=bpy.data.objects.new('R109J '+kind+' current exterior',me);collection.objects.link(ob);ob.hide_render=True
    keys(ob,a,list(range(1,146)),'R109J Actual Surface ')
    for fc in me.shape_keys.animation_data.action.fcurves:fc.modifiers.new('CYCLES')
    ob.modifiers.new('R109J Actual Exterior Collision','COLLISION')
    ob.collision.thickness_outer=.008;ob.collision.thickness_inner=.004;ob.collision.use_culling=True;ob.collision.use_normal=True;ob.collision.damping=.6;ob.collision.cloth_friction=6
    np.savez_compressed(W/f'head_turn_exterior_{kind}_J.npz',points=a,triangles=tris[kind])
for name in ['Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel','Cataphract_R6_Curved_Cantle','Cataphract_Varangian_Gloved_Hands_R2','R97_R72_10_00','R97_R72_10_01','R97_R72_10_02']:
    ob=source[name];collection.objects.link(ob)
for ob in base.objects:
    if ob.name not in collection.objects:ob.hide_viewport=True
cape.modifiers.remove(mod);mod=cape.modifiers.new('R109J Native Cloth Exterior Fit','CLOTH')
for target,values in [(mod.settings,settings),(mod.collision_settings,collisions),(mod.settings.effector_weights,weights)]:
    for key,value in values.items():setattr(target,key,value)
mod.collision_settings.collection=collection
bpy.context.view_layer.objects.active=cape
while list(cape.modifiers).index(mod)>1:bpy.ops.object.modifier_move_up(modifier=mod.name)
assert cape.modifiers[0].type=='DECIMATE' and cape.modifiers[1].type=='CLOTH'
mod.point_cache.frame_start=1;mod.point_cache.frame_end=1441
mod.show_viewport=mod.show_render=True;s.frame_set(0);bpy.context.view_layer.update();retain();bpy.context.preferences.filepaths.save_version=0
dest=W/'head_turn_Native_Setup_J.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='J',
    cloth_solver='Blender4.4 native Cloth with effective original physical rest pattern and pinned native motion. R90-method single exterior surfaces sampled from current evaluated torso/boots and horse/rear/tail geometry at every native frame; exact saddle/hands/shield collision meshes retained. No output fitting. Final actual armor/horse surface checks required.',
    proxy_sources=groups,proxy_samples=145,
    limits='Exterior proxies approximate the outer collision envelope. Final rendered cloth is checked against actual equipped surfaces; proxy samples alone cannot certify clearance.')
(H/'head_turn_setup_receipt_J.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 current exterior collider setup saved',flush=True)
