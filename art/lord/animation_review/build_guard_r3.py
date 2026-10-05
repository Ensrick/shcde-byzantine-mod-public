"""Guard R3: make static arm/sleeve fittings follow skinning; held layout."""
from pathlib import Path
HELPERS=Path(__file__).parents[1]/'model_edits/hammered_helmet_r37.py'
exec(compile(HELPERS.read_text().split("if MODE=='build':")[0],str(HELPERS),'exec'))
import math
from mathutils import Quaternion
sys.path.insert(0,str(Path(__file__).parent))
import guard_attachment_bindings as bindings

OUT=ART/'lord/animation_review/guard_r3';OUT.mkdir(exist_ok=True)
SOURCE=ART/'lord/model_edits/r43/Lord_Model_R43_Deep_Woven_Draped_Cape.blend'
TARGET=OUT/'Lord_Guard_R3_Layout.blend'
SOURCE_SHA='ca5bd0e3cba0136402cc39e28047a180353ebfda1c5d2f98ef9bae403045ef90'
ACTION='Lord_Guard_R3_Layout_Not_Final_Grip'
ARM_NAMES=[f'{part}_{s}' for s in 'rl' for part in ['upperarm','lowerarm','hand']]

def axes(primary,lateral):
 d=Vector(primary).normalized();w=Vector(lateral)-d*Vector(lateral).dot(d);w.normalize()
 return Matrix((w,d.cross(w),d)).transposed()

def snapshot():
 return {'meshes':{o.name:geo(o) for o in bpy.data.objects if o.type=='MESH'},
         'materials':{m.name:material_hash(m) for m in bpy.data.materials if m.use_nodes},
         'actions':acts(),'joints':joints()}

def choose_elbow(S,W,L1,L2,pole):
 d=W-S;distance=d.length;assert abs(L1-L2)+.003<distance<L1+L2-.003,(distance,L1,L2)
 u=d.normalized();x=(L1*L1-L2*L2+distance*distance)/(2*distance)
 v=Vector(pole)-u*Vector(pole).dot(u);v.normalize()
 return S+u*x+v*math.sqrt(max(0,L1*L1-x*x))

def orient(bone,direction,normal):
 rest=bone.bone
 rd=(rest.tail_local-rest.head_local).normalized()
 ru=rig.data.bones['upperarm_'+bone.name[-1]]
 rl=rig.data.bones['lowerarm_'+bone.name[-1]]
 hinge=(ru.tail_local-ru.head_local).cross(rl.tail_local-rl.head_local)
 assert hinge.length>1e-6
 return (axes(direction,normal)@axes(rd,hinge).inverted()).to_quaternion()@rest.matrix_local.to_quaternion()

def arm_pose(s,palm_target):
 sign=1 if s=='l' else -1
 glove=bpy.data.objects['Lord_Nordwar_Glove_'+s.upper()]
 co,_=gk.world_mesh(glove)
 fit=json.loads((ART/'lord/model_edits/r20/manifest.json').read_text())['gloves'][s]
 rot=Matrix(fit['rotation_row_convention']).transposed()
 sd=Vector((sign*.057,-.280,-.958)).normalized()
 sw=Vector((-sign,0,0));sw=(sw-sd*sw.dot(sd)).normalized()
 sn=sd.cross(sw)
 origin=Vector((sign*.370,-.045,.986))
 palm_center=rot@(origin+sd*.090)*fit['uniform_scale']+Vector(fit['translation'])
 # Explicitly calibrated on the real donor shell, not on the skeleton's wrist.
 D=rot@sd
 axial=(co-np.array(palm_center))@np.array(D)
 region=co[axial>np.quantile(axial,.58)]
 assert len(region)>100
 lateral=region-region.mean(0);lateral-=np.outer(lateral@np.array(D),np.array(D))
 _,_,vt=np.linalg.svd(lateral,full_matrices=False);W=Vector(vt[0])
 reference=Vector((1,0,-.3)) if s=='r' else rot@sw
 if W.dot(reference)<0:W=-W
 N=D.cross(W).normalized()
 if s=='r' and N.y>0:W=-W;N=-N
 hit=gk.world_bvh(glove).ray_cast(palm_center+N*.15,-N,.3)
 assert hit[0] is not None,'palm ray missed actual glove'
 palm_source=hit[0]+N*.017
 palm_source_pre=bindings.inverse_height(palm_source)
 obj_inv=rig.matrix_world.inverted();linear=obj_inv.to_3x3()
 # Both hands offered toward the front; knuckle lines follow the vertical haft.
 desired_d=Vector((0,-1,-.10))
 desired_w=Vector((0,0,-1 if s=='r' else 1))
 source_d=bindings.height_direction(palm_source,D,inverse=True)
 source_w=bindings.height_direction(palm_source,W,inverse=True)
 target_d=bindings.height_direction(palm_target,desired_d,inverse=True)
 target_w=bindings.height_direction(palm_target,desired_w,inverse=True)
 dq=(axes(linear@target_d,linear@target_w)@axes(linear@source_d,linear@source_w).inverted()).to_quaternion()
 upper=rig.pose.bones['upperarm_'+s];lower=rig.pose.bones['lowerarm_'+s];hand=rig.pose.bones['hand_'+s]
 hand_old=hand.matrix.copy();source_wrist=hand_old.translation
 wanted_wrist=obj_inv@bindings.inverse_height(palm_target)-dq@(obj_inv@palm_source_pre-source_wrist)
 S=upper.head.copy();L1=(upper.tail-upper.head).length;L2=(lower.tail-lower.head).length
 E=choose_elbow(S,wanted_wrist,L1,L2,(sign*.65,.02,-1))
 U=(E-S).normalized();L=(wanted_wrist-E).normalized();normal=U.cross(L).normalized()
 uq=orient(upper,U,normal);lq=orient(lower,L,normal)
 upper.matrix=Matrix.LocRotScale(S,uq,upper.matrix.to_scale());bpy.context.view_layer.update()
 lower.matrix=Matrix.LocRotScale(lower.head,lq,lower.matrix.to_scale());bpy.context.view_layer.update()
 hq=dq@hand_old.to_quaternion()
 neutral=lq@lower.bone.matrix_local.to_quaternion().inverted()@hand.bone.matrix_local.to_quaternion()
 rel=neutral.inverted()@hq
 # Keep forearm roll separate; don't hide it in a badly bent wrist.
 _,twist=rel.to_swing_twist('Y')
 roll=float(np.clip(twist,-math.radians(70),math.radians(70)))
 lq=Quaternion(L,roll)@lq
 lower.matrix=Matrix.LocRotScale(lower.head,lq,lower.matrix.to_scale());bpy.context.view_layer.update()
 hand.matrix=Matrix.LocRotScale(hand.head,hq,hand_old.to_scale());bpy.context.view_layer.update()
 # Palm marker is a diagnostic frame; it makes no claim of closed-finger grasp.
 delta=rig.matrix_world@hand.matrix@hand_old.inverted()@obj_inv
 actual=bindings.forward_height(delta@palm_source_pre)
 assert (actual-Vector(palm_target)).length<1e-4,(actual,palm_target)
 e=bpy.data.objects.new('Lord_Guard_R3_'+s.upper()+'_Palm_Layout',None);scene.collection.objects.link(e)
 e.empty_display_type='ARROWS';e.empty_display_size=.045;e.matrix_world=Matrix.Translation(actual)
 bvh=gk.world_bvh(glove);near=bvh.find_nearest(actual)
 return {'source_palm_world_m':list(palm_source),'palm_target_world_m':list(palm_target),
         'tentative_width_region_vertices':len(region),'source_width_axis':list(W),'source_palm_normal':list(N),
         'achieved_palm_world_m':list(actual),'layout_marker_to_surface_m':near[3],
         'glove_vertices':len(co),'forearm_roll_degrees':math.degrees(roll),
         'elbow_flexion_degrees':math.degrees(U.angle(L)),
         'shaft_axis_to_actual_wrist_distance_m':float((bindings.forward_height(rig.matrix_world@hand.head)-Vector(palm_target)).to_2d().length),
         'grasp_status':'open donor glove; no finger deformation; NOT a completed weapon grip'}

if MODE=='build':
 assert sha(bpy.data.filepath)==SOURCE_SHA
 protected=snapshot();np.savez_compressed(OUT/'source_world.npz',**{o.name:gk.world_mesh(o)[0] for o in bpy.data.objects if o.type=='MESH' and not o.hide_render})
 bind_report=bindings.correct_bindings(rig,['Lord_Nordwar_Glove_R','Lord_Nordwar_Glove_L','Lord_Varangian_Bracer_R','Lord_Varangian_Bracer_L',
                                         'Male_Peasant_Arms','Lord_Gilded_Shoulder_R','Lord_Gilded_Shoulder_L'])
 original_action=rig.animation_data.action;original_action.use_fake_user=True
 draft=original_action.copy();draft.name=ACTION;draft.use_fake_user=True;ac.play(rig,draft)
 for n in ARM_NAMES:
  p=rig.pose.bones[n]
  for c in p.constraints:c.influence=0
 # This first layout stays upright on the accepted model's planted feet.
 palms={'r':(-.075,-.22,1.24),'l':(-.075,-.22,1.04)}
 records={s:arm_pose(s,palms[s]) for s in 'rl'}
 changed={n:rig.pose.bones[n].matrix_basis.copy() for n in ARM_NAMES}
 bag=ac.channelbag(draft)
 for fc in list(bag.fcurves):
  if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in ARM_NAMES):bag.fcurves.remove(fc)
 for n,M in changed.items():
  p=rig.pose.bones[n];p.matrix_basis=M;p.keyframe_insert('location',frame=96);p.keyframe_insert('rotation_quaternion',frame=96);p.keyframe_insert('scale',frame=96)
 weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.hide_render=weapon.hide_viewport=False
 weapon.parent=None;weapon.matrix_parent_inverse=Matrix.Identity(4)
 for mod in weapon.modifiers:
  if mod.name.startswith('Lord stature'):mod.show_viewport=mod.show_render=False
 weapon.matrix_world=Matrix.Translation(Vector(palms['r'])-Vector((0,0,1)))
 bpy.context.view_layer.update()
 assert all(geo(bpy.data.objects[n])==v for n,v in protected['meshes'].items())
 assert all(material_hash(bpy.data.materials[n])==v for n,v in protected['materials'].items())
 assert all(acts()[n]==v for n,v in protected['actions'].items())
 assert all(joints()[n]==v for n,v in protected['joints'].items() if n not in ARM_NAMES)
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
 meta={'source_sha256':SOURCE_SHA,'candidate_sha256':sha(TARGET),'script_sha256':sha(__file__),
       'binding_recipe_sha256':sha(bindings.__file__),
       'protected':protected,'action':ACTION,'frame':96,'palms':records,'binding_corrections':bind_report,
       'scope':'held guard layout; six arm transforms, mace mount, seven non-destructive arm/gear bind/stature corrections. Original coordinates, UVs, weights, materials, legs, torso and finger poses retained',
       'limitations':['Open donor gloves are not an equipped grip.','Cape and armor skirt still static; no moving animation certified.','Guard pose needs author direction and fresh-reopen coverage; no sprites or installation.'],
       'author_review':'pending'}
 (OUT/'manifest.json').write_text(json.dumps(meta,indent=2));print('## Guard layout saved',json.dumps(records),flush=True)
else:
 meta=json.loads((OUT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
 ac.play(rig,bpy.data.actions[ACTION]);scene.frame_set(96);bpy.context.view_layer.update()
 p=meta['protected']
 assert all(geo(bpy.data.objects[n])==v for n,v in p['meshes'].items())
 assert all(material_hash(bpy.data.materials[n])==v for n,v in p['materials'].items())
 assert all(acts()[n]==v for n,v in p['actions'].items())
 assert all(joints()[n]==v for n,v in p['joints'].items() if n not in ARM_NAMES)
 if MODE=='audit':
  source=np.load(OUT/'source_world.npz')
  display={n:d['bound_display_object'] for n,d in meta['binding_corrections'].items()}
  surface={};topology_changes={}
  for n in source.files:
   current,_=gk.world_mesh(bpy.data.objects[display.get(n,n)])
   if current.shape==source[n].shape:surface[n]=float(np.max(np.abs(current-source[n])))
   else:topology_changes[n]={'source_vertices':len(source[n]),'current_vertices':len(current),
                            'status':'existing evaluated topology differs; per-index position preservation NOT certified'}
  finite=all(np.isfinite(np.array(pb.matrix)).all() for pb in rig.pose.bones)
  assert finite
  arm_lengths={n:{'rest_m':rig.pose.bones[n].bone.length,'posed_rig_space_m':(rig.pose.bones[n].tail-rig.pose.bones[n].head).length}
               for n in ARM_NAMES if not n.startswith('hand')}
  max_stretch=max(abs(v['posed_rig_space_m']-v['rest_m']) for v in arm_lengths.values())
  assert max_stretch<2e-6
  trees={n:gk.world_bvh(bpy.data.objects[display.get(n,n)]) for n in
         ['Lord_Nordwar_Glove_R','Lord_Nordwar_Glove_L','Lord_Varangian_Bracer_R','Lord_Varangian_Bracer_L',
          'Lord_Gilded_Shoulder_R','Lord_Gilded_Shoulder_L','Male_Peasant_Arms','Male_Peasant_Body','Lord_R43_Settled_Cape','Lord_Drawn_Spathion']}
  contacts={}
  for s in 'RL':
   contacts[s]={}
   for a,b in [('Lord_R43_Settled_Cape','Lord_Gilded_Shoulder_'+s),
               ('Lord_Varangian_Bracer_'+s,'Male_Peasant_Body'),
               ('Lord_Nordwar_Glove_'+s,'Lord_Drawn_Spathion')]:
    contacts[s][a+' / '+b]=len(trees[a].overlap(trees[b]))
  fixed=[n for n,d in surface.items() if d<1e-7]
  audit={'raw_geometry_uv_weights_materials_preserved':len(p['meshes']),
         'materials_preserved':len(p['materials']),'existing_actions_preserved':len(p['actions']),
         'finger_local_pose_preserved':True,'unchanged_evaluated_visible_meshes':len(fixed),
         'surface_displacement_m':surface,'finite_pose':finite,
         'evaluated_topology_changes_not_passes':topology_changes,
         'arm_lengths_rig_space':arm_lengths,'max_rig_space_arm_length_change_m':max_stretch,
         'static_surface_crossing_pairs_diagnostic_only':contacts,
         'joint_pose_profile':'pending visual direction; no calibrated Lord-specific guard profile certified',
         'grip':'NOT PASSED: donor gloves remain open',
         'author_review':'pending','sprite_export_and_installation':'not performed'}
  (OUT/'audit.json').write_text(json.dumps(audit,indent=2));print('## Guard fresh-reopen audit',json.dumps({k:v for k,v in audit.items() if k!='surface_displacement_m'}),flush=True)
 else:
  cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
  cam=gk.ensure_camera('Lord first held guard layout');frames=OUT/'frames';frames.mkdir(exist_ok=True)
  views={'front':((0,-6,1.15),(0,0,1),2.48,(600,750)),
         'quarter':((-4,-6,1.50),(0,0,1),2.48,(600,750)),
         'right':((-6,0,1.15),(0,0,1),2.48,(600,750)),
         'left':((6,0,1.15),(0,0,1),2.48,(600,750)),
         'back':((0,6,1.15),(0,0,1),2.48,(600,750)),
         'hands':((-3,-6,1.5),(-.075,-.22,1.14),.90,(700,700))}
  if MODE=='probe':views={k:v for k,v in views.items() if k in ['front','hands']}
  for name,(loc,target,scale,size) in views.items():
   cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
   gk.render_png(cam,frames/(name+'.png'),size);print('## Guard layout preview',name,flush=True)
