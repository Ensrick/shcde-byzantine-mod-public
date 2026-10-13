"""New idle-only native Cloth probe on the intact complete R97 actions."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
mode=sys.argv[-1];assert mode in ['head_turn','head_shake']
destination=W/f'{mode}_Native_Setup_A.blend';assert not destination.exists()
approved=read(H.parent/'helmet_steel_r108/author_approval.json')
p=R/approved['scene'];assert sha(p)==approved['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
donor_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];donor_cape=bpy.data.objects['R93_Cataphract_Native_Cloth_Cloak_R1']
donor_chest=np.array(donor_rig.matrix_world@donor_rig.pose.bones['spine_03'].matrix)
seed=raw(donor_cape);assert seed.shape==(285,3)
helmet_names=[slot.material.name for slot in bpy.data.objects['R93_Cataphract_Helmet'].material_slots]
helmet_graphs=[graph(bpy.data.materials[n]) for n in helmet_names]
rec=read(H.parent/'current_rest_r97'/f'{mode}_scene_receipt.json');p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
original=protected();retain()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
oldcape=bpy.data.objects['R97_Cataphract_Native_Cloth_Cloak_R1'];oldplume=bpy.data.objects['R97_Cataphract_Plume'];helmet=bpy.data.objects['R97_Cataphract_Helmet']
with bpy.data.libraries.load(str(R/approved['scene']),link=False) as (_,dst):dst.materials=list(helmet_names)
for i,m in enumerate(dst.materials):
    assert graph(m)==helmet_graphs[i];helmet.material_slots[i].link='OBJECT';helmet.material_slots[i].material=m
chests=[];roots=[];plume=[];heads=[];rigs=[]
for f in range(145):
    s.frame_set(f);bpy.context.view_layer.update()
    chests.append(np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix))
    plume.append(raw(oldplume));heads.append(np.array(helmet.matrix_world))
    rigs.append({o.name:c.rig_hash(o) for o in [rig,horse]})
chests=np.array(chests);seed=(np.c_[seed,np.ones(285)]@np.array(Matrix(chests[0])@Matrix(donor_chest).inverted()).T)[:,:3]
for M in chests:
    roots.append((np.c_[seed,np.ones(285)]@np.array(Matrix(M)@Matrix(chests[0]).inverted()).T)[:,:3])
roots=np.array(roots);assert np.isfinite(roots).all()
np.savez_compressed(W/f'{mode}_input_A.npz',cape=roots,plume=plume,helmets=heads,chests=chests)
(W/f'{mode}_protected.json').write_text(json.dumps({'assets':original,'rigs':rigs,'source':rec,'helmet_graphs':helmet_graphs},indent=2)+'\n',encoding='utf8')
# Save copies of the native complete actions for simulation only. Restore original
# actions in the final candidate; originals themselves are never edited.
for ob in [rig,horse]:
    old=ob.animation_data.action;new=old.copy();new.name='R109_Simulation_'+mode+'_'+ob.name
    ob.animation_data.action=new
    for fc in new.fcurves:
        for kp in fc.keyframe_points:
            kp.co.x+=1;kp.handle_left.x+=1;kp.handle_right.x+=1
        fc.modifiers.new('CYCLES')
    ob['r109_original_action']=old.name
collision=bpy.data.collections.new('R109 Actual Equipped Idle Colliders');s.collection.children.link(collision)
targets=['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots','Kenchoo_Body_CC0_Gaits_PROOF',
         'Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R13_Arched_Tail_Opening_Leather',
         'Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel','Cataphract_R6_Curved_Cantle',
         'Cataphract_Varangian_Gloved_Hands_R2','R97_R72_10_00','R97_R72_10_01','R97_R72_10_02']
for name in targets:
    source=bpy.data.objects[name];assert not source.hide_render,name
    ob=source.copy();ob.name='R109 Collider '+name;collision.objects.link(ob)
    ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False)
    for mod in list(ob.modifiers):
        if mod.type=='COLLISION':ob.modifiers.remove(mod)
    ob.modifiers.new('R109 Native Cloth Collision','COLLISION')
    ob.collision.thickness_outer=.008;ob.collision.thickness_inner=.004;ob.collision.damping=.6;ob.collision.cloth_friction=6
cape=oldcape.copy();cape.data=oldcape.data.copy();cape.name='R109_Current_Idle_Cloth';s.collection.objects.link(cape)
cape.animation_data_clear();cape.parent=None;cape.matrix_world=Matrix.Identity(4);oldcape.hide_render=True
keys(cape,roots,list(range(1,146)),'R109_Cloth_Input_')
cape.data.vertices.foreach_set('co',seed.astype(np.float32).ravel());cape.data.update()
for fc in cape.data.shape_keys.animation_data.action.fcurves:fc.modifiers.new('CYCLES')
cloth=next(m for m in cape.modifiers if m.type=='CLOTH');cloth.show_render=cloth.show_viewport=True
for m in cape.modifiers:
    if m.type in ['SOLIDIFY','SUBSURF']:m.show_render=m.show_viewport=False
group=cape.vertex_groups.new(name='R109 Sewn Collar and Light Cloth Support')
group.add(list(range(15)),1,'REPLACE');group.add(list(range(15,30)),.55,'REPLACE');group.add(list(range(30,285)),.10,'REPLACE')
cs=cloth.settings;cs.vertex_group_mass=group.name;cs.rest_shape_key=None;cs.use_dynamic_mesh=False
cs.quality=12;cs.mass=.75/285;cs.air_damping=2.0;cs.tension_stiffness=cs.compression_stiffness=100;cs.shear_stiffness=60;cs.bending_stiffness=.035
cs.tension_damping=cs.compression_damping=8;cs.shear_damping=cs.bending_damping=8;cs.pin_stiffness=1;cs.goal_spring=1;cs.goal_friction=25;cs.use_internal_springs=False
cs.effector_weights.wind=.12;cs.effector_weights.turbulence=0;cs.time_scale=1
cc=cloth.collision_settings;cc.collection=collision;cc.use_collision=True;cc.collision_quality=8;cc.distance_min=.014;cc.use_self_collision=True;cc.self_distance_min=.004;cc.self_friction=5
bpy.ops.object.effector_add(type='WIND',location=(0,-3,1.5));wind=bpy.context.object;wind.name='R109 Quiet Constant Headwind No Noise';wind.rotation_euler=Vector((0,1,0)).to_track_quat('Z','Y').to_euler();wind.field.strength=.15;wind.field.noise=0
s.render.fps=40;s.frame_start=1;s.frame_end=1441;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=1441;s.frame_set(1);bpy.context.view_layer.update()
assert len(gk.world_mesh(cape)[0])==285
retain();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
(H/f'{mode}_setup_receipt.json').write_text(json.dumps({'source':rec['scene'],'source_sha256':rec['scene_sha256'],'setup':destination.relative_to(R).as_posix(),'setup_sha256':sha(destination),'helmet_approval':approved['scene_sha256'],'cloth_solver':'Blender4.4 native CLOTH on actual full current fitted drape; moving equipped surface colliders; small constant headwind, noise0. No output projection/filtering.','colliders':targets,'goal_support':{'collar15':1,'transition15':.55,'free255':.10},'period_frames':144,'maximum_cycles':10,'scope':'Idle cloth candidate; original complete actions retained. No author/production/game approval.'},indent=2)+'\n',encoding='utf8')
print('## R109 native idle cloth setup saved',mode,flush=True)
