"""Separate full-scale outfit fit on the exact R46/R48 native rest actors.

The static R91 appearance still contains death tracks. It is an appearance donor,
not an idle action donor. Original scenes and archived actions are never saved.
"""
from pathlib import Path
import bpy, json, sys, numpy as np, math
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work'; mode=sys.argv[-1]
assert mode in ('head_turn','head_shake')
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(H.parent/'scale_movement_r92')]
import common as c, gear_kit as gk, safe_pose
from native_keys import keys
sys.path.insert(0,str(H))
from append_objects import append_objects
from appearance_visibility import set_source_visibility,freeze_appearance_action
pre=json.loads((H/'preflight.json').read_text()); cap=pre['actions'][mode]; path=R/cap['capture']; assert c.sha(path)==cap['sha256']; motion=np.load(path)
app=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text()); ap=R/app['scene']; assert c.sha(ap)==app['scene_sha256']
names=['Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_boots','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch','Cataphract_Helmet','Cataphract_Plume','Cataphract_Shield','R72_Round_Shared_Ground_Contact','R72_10_00','R72_10_01','R72_10_02']
bpy.ops.wm.open_mainfile(filepath=str(ap)); s=bpy.context.scene; s.frame_set(0);bpy.context.view_layer.update()
source_visibility={n:not bpy.data.objects[n].hide_render and not bpy.data.objects[n].hide_get() for n in names}
assert len(source_visibility)==11 and not source_visibility['Cataphract_Shield'] and source_visibility['R72_Round_Shared_Ground_Contact']
def raw(ob):
    mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
    for m,_,_ in mods:m.show_viewport=m.show_render=False
    bpy.context.view_layer.update();q=gk.world_mesh(ob)[0]
    for m,v,r in mods:m.show_viewport=v;m.show_render=r
    bpy.context.view_layer.update();return q
app_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
refchest=app_rig.matrix_world@app_rig.pose.bones['spine_03'].matrix
refhead=app_rig.matrix_world@app_rig.pose.bones['Head'].matrix
cape_ref=raw(bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']); plume_ref=raw(bpy.data.objects['Cataphract_Plume'])
assert cape_ref.shape==(285,3) and plume_ref.shape==(52,3)
ref_visibility={n:bpy.data.objects[n].hide_render for n in ['CC0_Head_Only','CC0_Eyes','CC0_Eyebrows']}
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
sp=R/ref['scene'];assert c.sha(sp)==ref['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(sp));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse=bpy.data.objects['AnimalArmature']; before=set(bpy.data.objects)
mesh0={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'}; mat0={m.name:c.material_hash(m) for m in bpy.data.materials}
rests={o.name:c.digest({b.name:c.matrix(b.matrix_local) for b in o.data.bones}) for o in [rig,horse]}
bases={b.name:b.matrix_basis.copy() for b in rig.pose.bones}; rig0=rig.matrix_world.copy()
imported,materials=append_objects(ap,names,app['new_material_hashes']);keep=set(imported)
for name,o in zip(names,imported):
    assert o is not None,name
    s.collection.objects.link(o);o.name='R97_'+name
    set_source_visibility(o,source_visibility[name])
    freeze_appearance_action(o)
    if o.parent and o.parent.type=='ARMATURE':o.parent=rig
    for m in o.modifiers:
        if m.type=='ARMATURE':m.object=rig
for o in list(bpy.data.objects):
    if o not in before and o not in keep:bpy.data.objects.remove(o,do_unlink=True)
torso,boots,cape,clasp,helmet,plume,carrier=imported[:7]
assert carrier.hide_render and all(not o.hide_render for o in imported[8:])
tailoring=np.array([list(v.co) for v in cape.data.shape_keys.key_blocks['Tailored_flat_rest_pattern'].data])
def descendants(o):
    return [o]+[x for ch in o.children for x in descendants(ch)]
for old in ['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Helmet','Cataphract_Plume','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch']:
    ob=bpy.data.objects.get(old)
    if ob:ob.hide_render=True
for ob in descendants(bpy.data.objects['Cataphract_Shield']):ob.hide_render=True
for name,v in ref_visibility.items():bpy.data.objects[name].hide_render=v
horse_targets={'Cataphract_R6_Front_Quarter_Armor':'body','Cataphract_R7_Hind_Quarter_Armor':'body','Cataphract_R8_Fitted_Throat_Neck_Armor':'neck','Cataphract_R9_Joined_Poll_Face_Armor':'head','Cataphract_R13_Upper_Tail_Lamellar_Closure':'body'}
for n,suffix in horse_targets.items():
    ob=bpy.data.objects[n]; material=next(m for m in materials if m.name.startswith('Cataphract_R91_Matching_Scale_'+suffix));ob.material_slots[0].material=material
    assert ob.data.uv_layers.get('Fitted_armor_lamellae'),n
el=json.loads((H.parent/'shield_elbow_r81/scene_receipt.json').read_text())
for n,key in [('upperarm_l','candidate_upper_basis'),('lowerarm_l','candidate_lower_basis')]:bases[n]=Matrix(el[key])
relative=Matrix(json.loads((H.parent/'scale_movement_r92/shield_mount_reference.json').read_text())['forearm_relative'])
carrier.animation_data_clear();carrier.parent=rig;carrier.parent_type='BONE';carrier.parent_bone='lowerarm_l';carrier.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['lowerarm_l'].length,0));carrier.matrix_basis=relative
# Preserve the current helmet/plume relative frames measured in the primary scene.
plume.animation_data_clear();plume.shape_key_clear();plume.parent=rig;plume.parent_type='BONE';plume.parent_bone='Head';plume.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['Head'].length,0));plume.matrix_basis=refhead.inverted();plume.data.vertices.foreach_set('co',plume_ref.astype(np.float32).ravel())
horse.animation_data.action=bpy.data.actions.new('R97_'+mode+'_Exact_Approved_Horse')
rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('R97_'+mode+'_Protected_Rider_With_R81_Shield')
allowed=['spine_01','spine_02','spine_03','neck_01','Head'];rnames=list(motion['rider_names']);hnames=list(motion['horse_names'])
assert rnames==[b.name for b in rig.pose.bones] and hnames==[b.name for b in horse.pose.bones]
source0=Matrix(motion['rider_world'][0]);source_bases={n:Matrix(motion['rider_basis'][0,i]) for i,n in enumerate(rnames)}
cape_points=[]; expected=[]; cloth_local=None;frames=list(range(145));setup=json.loads(rig['cataphract_arm_guard_setup'])
for i,f in enumerate(frames):
    s.frame_set(f)
    for j,n in enumerate(hnames):horse.pose.bones[n].matrix_basis=Matrix(motion['horse_basis'][i,j])
    rig.matrix_world=Matrix(motion['rider_world'][i])@source0.inverted()@rig0
    for n,basis in bases.items():rig.pose.bones[n].matrix_basis=(Matrix(motion['rider_basis'][i,rnames.index(n)])@source_bases[n].inverted()@basis) if n in allowed else basis
    bpy.context.view_layer.update()
    if cloth_local is None:
        chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
        q=(np.c_[cape_ref,np.ones(285)]@np.array(chest@refchest.inverted()).T)[:,:3]
        cloth_local=(q-motion['cloak_raw_world'][0])@np.array(chest.to_3x3().inverted()).T
        weight=np.zeros(285);weight[:15]=1;weight[15:30]=.5;cloth_local*=weight[:,None]
    cape_points.append(motion['cloak_raw_world'][i]+cloth_local@np.array((rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3()).T)
    expected.append({'rider_world':np.array(rig.matrix_world).tolist(),'rider_basis':{n:np.array(rig.pose.bones[n].matrix_basis).tolist() for n in allowed},'horse_head':np.array(horse.matrix_world@horse.pose.bones['Head'].matrix).tolist()})
    safe_pose.require_safe(rig,setup)
    for pb in horse.pose.bones:
        for path in ('location','rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):pb.keyframe_insert(path,frame=f)
    for n in allowed+['upperarm_l','lowerarm_l']:
        pb=rig.pose.bones[n]
        for path in ('location','rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):pb.keyframe_insert(path,frame=f)
    for path in ('location','rotation_quaternion' if rig.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):rig.keyframe_insert(path,frame=f)
    if f%36==0:print('## R97 whole rest baked',mode,f,flush=True)
for ob in [rig,horse]:
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
cape.parent=None;cape.matrix_world=Matrix.Identity(4);cape.animation_data_clear();keys(cape,cape_points,frames,'R97_Exact_Native_Idle_Cloth_');cape.data.vertices.foreach_set('co',np.asarray(cape_points[0],np.float32).ravel())
pattern=cape.shape_key_add(name='Tailored_flat_rest_pattern');pattern.data.foreach_set('co',tailoring.astype(np.float32).ravel());pattern.value=0
for m in cape.modifiers:
    if m.type=='CLOTH':m.settings.rest_shape_key=pattern;m.show_viewport=m.show_render=False
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh0.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mat0.items())
assert all(c.digest({b.name:c.matrix(b.matrix_local) for b in ob.data.bones})==rests[ob.name] for ob in [rig,horse])
np.savez_compressed(W/(mode+'_expected.npz'),cape=cape_points,rider_world=[e['rider_world'] for e in expected],horse_head=[e['horse_head'] for e in expected],rider_basis=[list(e['rider_basis'].values()) for e in expected],rider_changed_names=allowed,protected_names=[n for n in bases if n not in allowed],protected_bases=[np.array(bases[n]) for n in bases if n not in allowed],plume_reference=plume_ref,plume_head_reference=np.array(refhead),cape_local_fit=cloth_local)
s.frame_start=0;s.frame_end=143;s.render.fps=40;s.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
dest=W/('Cataphract_Current_'+mode+'_R97B.blend');assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'status':'DRAFT native fitting; complete saved-fidelity/contact and visual review required','action':mode,'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'motion_capture':cap,'native_source':ref,'appearance_source':app['scene'],'appearance_sha256':app['scene_sha256'],'fps':40,'period_frames':144,'original_meshes_materials_rests_preserved':True,'all_saved_mesh_hashes':{o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'},'appearance_objects':[o.name for o in imported],'horse_targets':horse_targets,'cloth':'Original R46/R48 native idle bake, only sewn30-vertex root fit.255 free cage points exact; no fresh solver.','plume':'Current proportionality/fit from primary R91 scene, rigid bone-following as original approved R46/R48 rest. Fresh idle plume physics is not covered.','horse_armor':'Exact original R46/R48 native skinned rest armor with current scale PBR; not walking/canter or death physics borrowed for idle. Current-shell silhouette comparison remains required.','left_chain':'Current approved R81 calibrated carry and R91 mount; source fists unchanged','limits':'One steel/mace/darkerBlack/current small-round floral outfit. Other loadouts/material appearances/full physics/variants/export/runtime/author/game acceptance remain separate; no install.'}
receipt['source_appearance_visibility']=source_visibility
(H/(mode+'_scene_receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n');print('## R97 saved whole native rest',mode,flush=True)
