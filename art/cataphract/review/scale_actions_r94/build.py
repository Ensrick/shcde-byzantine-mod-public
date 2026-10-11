"""Fit current scale appearance to four protected complete native actions."""
from pathlib import Path
import bpy,json,sys,numpy as np,shutil,hashlib
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';A=sys.argv[-1];death=A in ['death','arrow'];tag='R94_'+A+'_'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(H.parent/'scale_movement_r92')]
import gear_kit as gk,common as c
from native_keys import keys,helmet_similarity
if A=='arrow':
 rec=json.loads((H/'death_scene_receipt.json').read_text());old=R/rec['scene'];assert c.sha(old)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(old))
 for ob in bpy.context.scene.objects:
  if ob.name.startswith('R94_death_'):ob.name=ob.name.replace('R94_death_','R94_arrow_',1)
 ob=bpy.data.objects['Cataphract_R70_Arrow_Horse_Front_Flank'];ob.hide_render=False;ob.hide_set(False)
 for key in ['source_motion','candidate_expected']:shutil.copy2(W/('death_'+key+'.npz'),W/('arrow_'+key+'.npz'))
 rec['action']='arrow';rec['derived_from_ordinary_scene']=str(old);rec['derived_from_ordinary_sha256']=rec['scene_sha256'];rec['appearance_objects']=[n.replace('R94_death_','R94_arrow_',1) for n in rec['appearance_objects']];rec['all_saved_mesh_hashes']={n.replace('R94_death_','R94_arrow_',1):v for n,v in rec['all_saved_mesh_hashes'].items()};dest=W/'Cataphract_Scale_arrow_R94.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);rec['scene']=dest.relative_to(R).as_posix();rec['scene_sha256']=c.sha(dest);rec['ordinary_derivation']='Exact ordinary candidate motion/cloth/drop/blood and equipment, original R70 horse arrow visibility restored only. No new motion solve.';(H/'arrow_scene_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print('## R94 arrow saved from exact ordinary candidate',flush=True)
else:
 sources=json.loads((H/'sources.json').read_text());base=sources['death' if death else A];p=Path(base['scene']);p=p if p.is_absolute() else R/p
 app=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text());assert c.sha(p)==base['sha256'];assert c.sha(R/app['scene'])==app['scene_sha256']
 backup=Path('C:/CodexArtBackups/cataphract/scale_actions_r94/source')/base['sha256'][:16]/p.name;backup.parent.mkdir(parents=True,exist_ok=True)
 if not backup.exists():shutil.copy2(p,backup)
 assert c.sha(backup)==base['sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;start=s.frame_start;end=s.frame_end+(0 if death else 1);frames=list(range(start,end+1));s.frame_set(start);bpy.context.view_layer.update();before=set(bpy.data.objects)
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];oldhelm=bpy.data.objects['Cataphract_Helmet'];oldcape=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];plume=bpy.data.objects['Cataphract_Plume'];weapon=bpy.data.objects['Cataphract_Lance' if A!='mace' else 'Cataphract_Mace']
 mesh0={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'};mat0={m.name:c.material_hash(m) for m in bpy.data.materials}
 def raw(ob):
  mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
  for m,_,_ in mods:m.show_viewport=m.show_render=False
  bpy.context.view_layer.update();a=gk.world_mesh(ob)[0]
  for m,v,r in mods:m.show_viewport=v;m.show_render=r
  return a
 caps=[];plumes=[];display=[];heads=[];chests=[];horses=[];bodies=[];weapons=[];carriers=[]
 for f in frames:
  s.frame_set(f);bpy.context.view_layer.update();caps.append(raw(oldcape));display.append(gk.world_mesh(plume)[0]);plumes.append(raw(plume));heads.append(np.array(oldhelm.matrix_world));chests.append(np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix));horses.append(np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones]));bodies.append({b.name:np.array(b.matrix_basis) for b in rig.pose.bones if death or b.name not in ['upperarm_l','lowerarm_l']});weapons.append(np.array(weapon.matrix_world));carriers.append(np.array(bpy.data.objects['Cataphract_Shield'].matrix_world))
 assert np.array(caps).shape==(len(frames),285,3);assert np.array(plumes).shape==(len(frames),52,3)
 np.savez_compressed(W/(A+'_source_motion.npz'),cape=caps,plume=plumes,plume_display=display,helmet=heads,chest=chests,horse=horses,weapon=weapons,shield=carriers)
 names=['Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_boots','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch','Cataphract_Helmet']
 with bpy.data.libraries.load(str(R/app['scene']),link=False) as (src,dst):dst.objects=list(names);dst.materials=list(app['new_material_hashes'])
 imported=list(dst.objects);materials=list(dst.materials);keep=set(imported)
 for n,o in zip(names,imported):
  s.collection.objects.link(o);o.name=tag+n;o.hide_viewport=False;o.hide_set(False);o.hide_render=False
  if o.parent and o.parent.type=='ARMATURE':o.parent=rig
  for mod in o.modifiers:
   if mod.type=='ARMATURE':mod.object=rig
 for o in list(bpy.data.objects):
  if o not in before and o not in keep:bpy.data.objects.remove(o,do_unlink=True)
 torso,boots,cape,clasp,helm=imported
 for n in ['Cataphract_Helmet','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','CC0_Head_Only','CC0_Eyes','CC0_Eyebrows']:bpy.data.objects[n].hide_render=True
 spec={'R6_Front_Quarter_Armor':'body','R7_Hind_Quarter_Armor':'body','R8_Fitted_Throat_Neck_Armor':'neck','R9_Joined_Poll_Face_Armor':'head','R13_Upper_Tail_Lamellar_Closure':'body'};targets={}
 for suffix,tone in spec.items():
  ob=bpy.data.objects.get('Cataphract_'+suffix);assert ob and not ob.hide_render,(suffix,'missing visible source armor');ob.material_slots[0].material=next(m for m in materials if m.name.startswith('Cataphract_R91_Matching_Scale_'+tone));targets[ob.name]=tone
 # Current corrected carry for combat only. Death's release/fall rig and carrier stay intact.
 carrier=bpy.data.objects['Cataphract_Shield']
 if not death:
  el=json.loads((H.parent/'shield_elbow_r81/scene_receipt.json').read_text());rig.animation_data.action=rig.animation_data.action.copy();act=rig.animation_data.action;act.name=tag+'Current_Left_Chain'
  for fc in list(act.fcurves):
   if any('pose.bones["'+n+'"]' in fc.data_path for n in ['upperarm_l','lowerarm_l']):act.fcurves.remove(fc)
  for n,k in [('upperarm_l','candidate_upper_basis'),('lowerarm_l','candidate_lower_basis')]:
   pb=rig.pose.bones[n];pb.matrix_basis=Matrix(el[k])
   for path in ['rotation_euler' if pb.rotation_mode!='QUATERNION' else 'rotation_quaternion','location','scale']:pb.keyframe_insert(path,frame=start)
  relative=Matrix(json.loads((H.parent/'scale_movement_r92/shield_mount_reference.json').read_text())['forearm_relative']);carrier.animation_data_clear();carrier.parent=rig;carrier.parent_type='BONE';carrier.parent_bone='lowerarm_l';carrier.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['lowerarm_l'].length,0));carrier.matrix_basis=relative
 # Retain complete source shields, choose the same small-round floral review loadout.
 if A in ['mace','death','arrow']:
  donor=json.loads((H.parent/('shared_shield_drop_r72' if death else 'mace_shields_r79')/'scene_receipt.json').read_text(encoding='utf8'))
  for v in donor['variants']:
   for n in v['parts']:
    ob=bpy.data.objects[n];ob.hide_render=v['key']!='sentinel_round/flower_border';ob.hide_set(ob.hide_render)
 if death:
  ob=bpy.data.objects['Cataphract_R70_Arrow_Horse_Front_Flank'];ob.hide_render=A=='death';ob.hide_set(A=='death')
 s.frame_set(start);bpy.context.view_layer.update();delta,fit=helmet_similarity(oldhelm,helm);ref=np.load(W/'appearance_reference.npz');chest0=Matrix(chests[0]);qref=(np.c_[ref['cape'],np.ones(285)]@np.array(chest0@Matrix(ref['chest']).inverted()).T)[:,:3]
 local=(qref-caps[0])@np.array(chest0.to_3x3().inverted()).T;weight=np.zeros(285);weight[:15]=1;weight[15:30]=.5;local*=weight[:,None]
 cape_samples=[];plume_samples=[];plume_expected=[];drift=0;mount_error=0;hinges=[]
 href=Vector(json.loads((H.parent/'shield_elbow_r81/baseline_and_reference.json').read_text())['reference']['hinge_upper_local'])
 for i,f in enumerate(frames):
  s.frame_set(f);bpy.context.view_layer.update();M=np.array(helm.matrix_world)@delta@np.linalg.inv(heads[i]);plume_samples.append((np.c_[plumes[i],np.ones(52)]@M.T)[:,:3]);plume_expected.append((np.c_[display[i],np.ones(len(display[i]))]@M.T)[:,:3]);cape_samples.append(caps[i]+local@np.array((rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3()).T)
  assert np.max(np.abs(np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones])-horses[i]))<1e-6
  for b in rig.pose.bones:
   if death or b.name not in ['upperarm_l','lowerarm_l']:drift=max(drift,float(np.max(np.abs(np.array(b.matrix_basis)-bodies[i][b.name]))))
  assert np.max(np.abs(np.array(weapon.matrix_world)-weapons[i]))<1e-6
  if death:mount_error=max(mount_error,float(np.max(np.abs(np.array(carrier.matrix_world)-carriers[i]))))
  else:mount_error=max(mount_error,float(np.max(np.abs(np.array(carrier.matrix_world)-np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative)))))
  u=(rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head).normalized();v=(rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head).normalized();hinges.append(float(u.cross(v).normalized().dot((rig.pose.bones['upperarm_l'].matrix.to_3x3()@href).normalized())))
 assert drift<1e-6 and mount_error<2e-6
 for ob,points in [(cape,cape_samples),(plume,plume_samples)]:
  ob.parent=None;ob.matrix_world=Matrix.Identity(4);ob.animation_data_clear();ob.data.vertices.foreach_set('co',np.array(points[0],np.float32).ravel());keys(ob,points,frames,tag+'Approved_Action_Cache_')
 for m in cape.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
 # Armor imported after native twist installation must follow that existing deform group.
 setup=json.loads(rig['cataphract_arm_guard_setup']);lower=rig.data.bones['lowerarm_r'];e=lower.head_local.copy();axis=(rig.data.bones['hand_r'].head_local-e).normalized();length=(rig.data.bones['hand_r'].head_local-e).length;group=torso.vertex_groups['lowerarm_r'];twist=setup['controls']['Twist'];assert torso.vertex_groups.get(twist) is None
 coords=np.array([list(v.co) for v in torso.data.vertices]);weights0=[sum(g.weight for g in v.groups) for v in torso.data.vertices];selected=[(v.index,next((g.weight for g in v.groups if g.group==group.index),0)) for v in torso.data.vertices];selected=[(i,w) for i,w in selected if w>1e-7];assert selected;target=torso.vertex_groups.new(name=twist);to_rig=rig.matrix_world.inverted()@torso.matrix_world;changed=0
 for i,w in selected:
  t=((to_rig@torso.data.vertices[i].co-e).dot(axis))/length;t=min(1,max(0,(t-.25)/.55));t=t*t*(3-2*t);group.add([i],w*(1-t),'REPLACE')
  if t>0:target.add([i],w*t,'REPLACE');changed+=1
 weight_error=max(abs(a-sum(g.weight for g in v.groups)) for a,v in zip(weights0,torso.data.vertices));assert weight_error<1e-6;assert np.array_equal(coords,np.array([list(v.co) for v in torso.data.vertices]))
 np.savez_compressed(W/(A+'_candidate_expected.npz'),cape=cape_samples,plume=plume_expected,horse=horses,weapon=weapons,shield=carriers,weights=weight)
 # Same approved native PBR metal-only gilding.
 goldmap={}
 for ob in [torso,boots,helm,*[bpy.data.objects[n] for n in targets]]:
  for slot in ob.material_slots:
   old=slot.material
   if old.name not in goldmap:
    gold=old.copy();gold.name=tag+'Gilded_'+old.name;nt=gold.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');src=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
    if src is None:rgb=nt.nodes.new('ShaderNodeRGB');rgb.outputs[0].default_value=bs.inputs['Base Color'].default_value;src=rgb.outputs[0]
    mono=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(src,mono.inputs[0]);tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(1.65,1.04,.32,1);nt.links.new(mono.outputs[0],tint.inputs[1]);mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(src,mix.inputs[1]);nt.links.new(tint.outputs[0],mix.inputs[2])
    if bs.inputs['Metallic'].is_linked:nt.links.new(bs.inputs['Metallic'].links[0].from_socket,mix.inputs[0])
    else:mix.inputs[0].default_value=bs.inputs['Metallic'].default_value
    nt.links.new(mix.outputs[0],bs.inputs['Base Color']);goldmap[old.name]=gold
  ob['R94_gilded_slots']=json.dumps([goldmap[x.material.name].name for x in ob.material_slots])
 assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh0.items() if n!=plume.name);assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mat0.items())
 for m in bpy.data.materials:m.use_fake_user=True
 for im in bpy.data.images:im.use_fake_user=True
 s.frame_start=start;s.frame_end=end if death else end-1;s.render.fps=40;s.frame_set(start);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;dest=W/('Cataphract_Scale_'+A+'_R94.blend');assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 rec={'status':'PROPOSED','action':A,'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'motion_source':str(p),'motion_sha256':base['sha256'],'source_backup':str(backup),'appearance_source':app['scene'],'appearance_sha256':app['scene_sha256'],'frames':[start,end],'fps':40,'original_materials_preserved':True,'protected_pose_drift':drift,'shield_mount_error_m':mount_error,'left_hinge_min':min(hinges),'left_hinge_max':max(hinges),'helmet_similarity':fit,'all_saved_mesh_hashes':{o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'},'horse_targets':targets,'appearance_objects':[o.name for o in imported],'late_imported_sleeve_bind':{'selected':len(selected),'redistributed':changed,'existing_deform_group':twist,'total_weight_error':weight_error},'cloth':'Exact approved action cape/plume samples transferred, current sewn roots fitted; no new solver. Source free cape vertices30..284 unchanged.','left_chain':'Original complete death arm/fall/release and shield-drop trajectory untouched' if death else 'Accepted R81 coupled carry and R91 shield mount follow protected body motion','limits':'Shown full scale loadout only; finite sampling and visual review required. No export/install/game acceptance.'}
 (H/(A+'_scene_receipt.json')).write_text(json.dumps(rec,indent=2)+'\n');print('## R94',A,'saved',rec['left_hinge_min'],rec['left_hinge_max'],flush=True)
