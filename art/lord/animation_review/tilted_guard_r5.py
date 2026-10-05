"""R5: a spaced, tilted two-handed mace hold; one static pose for author review."""
from pathlib import Path
BOOTSTRAP_R3=Path(__file__).with_name('build_guard_r3.py')
exec(compile(BOOTSTRAP_R3.read_text().split("\nif MODE=='build':")[0],str(BOOTSTRAP_R3),'exec'))

OUT=ART/'lord/animation_review/guard_r5_tilted';OUT.mkdir(exist_ok=True)
SOURCE=ART/'lord/animation_review/guard_r4_mace_gold/Lord_Guard_R4_Muted_Mace_Gold.blend'
SOURCE_SHA='e182578a16c20df94800b81318a846700d9bd268f816aaa4ee330da8f854b22f'
TARGET=OUT/'Lord_Guard_R5_Tilted_Two_Handed.blend'
ACTION='Lord_Guard_R5_Tilted_Two_Handed_Pose'
BASE=json.loads((ART/'lord/animation_review/guard_r3/manifest.json').read_text())
AXIS=Vector((-.65,0,.76)).normalized()
LOW=Vector((.22,-.39,1.02))
GRIPS={'l':.70,'r':1.30}
PALMS={s:LOW+AXIS*(z-GRIPS['l']) for s,z in GRIPS.items()}

def calibrate(s):
 sign=1 if s=='l' else -1
 obj=bpy.data.objects['Lord_Nordwar_Glove_'+s.upper()]
 co,_=gk.world_mesh(obj)
 fit=json.loads((ART/'lord/model_edits/r20/manifest.json').read_text())['gloves'][s]
 rot=Matrix(fit['rotation_row_convention']).transposed()
 sd=Vector((sign*.057,-.280,-.958)).normalized()
 sw=Vector((-sign,0,0));sw=(sw-sd*sw.dot(sd)).normalized()
 origin=Vector((sign*.370,-.045,.986))
 seed=rot@(origin+sd*.090)*fit['uniform_scale']+Vector(fit['translation'])
 D=rot@sd;axial=(co-np.array(seed))@np.array(D)
 region=co[axial>np.quantile(axial,.58)];assert len(region)>100
 lateral=region-region.mean(0);lateral-=np.outer(lateral@np.array(D),np.array(D))
 _,_,vt=np.linalg.svd(lateral,full_matrices=False);W=Vector(vt[0])
 reference=Vector((1,0,-.3)) if s=='r' else rot@sw
 if W.dot(reference)<0:W=-W
 N=D.cross(W).normalized()
 if s=='r' and N.y>0:W=-W;N=-N
 hit=gk.world_bvh(obj).ray_cast(seed+N*.15,-N,.3)
 assert hit[0] is not None,(s,'source palm ray missed',list(seed),co.min(0).tolist(),co.max(0).tolist())
 palm=hit[0]+N*.017
 return {'palm':palm,'D':D,'W':W,'region':len(region),'mesh_vertices':len(co),
         'source_hand_matrix':rig.pose.bones['hand_'+s].matrix.copy()}

def fit_arm(s,cal):
 sign=1 if s=='l' else -1
 upper=rig.pose.bones['upperarm_'+s];lower=rig.pose.bones['lowerarm_'+s];hand=rig.pose.bones['hand_'+s]
 source_hand=cal['source_hand_matrix'];source_lower=lower.matrix.to_quaternion()
 inv=rig.matrix_world.inverted();linear=inv.to_3x3()
 srcp=inv@bindings.inverse_height(cal['palm'])
 source_frame=axes(linear@bindings.height_direction(cal['palm'],cal['D'],True),
                   linear@bindings.height_direction(cal['palm'],cal['W'],True))
 target=PALMS[s];tw=-AXIS
 forward=Vector((0,-1,0));forward-=tw*forward.dot(tw);forward.normalize()
 S=upper.head.copy();L1=(upper.tail-upper.head).length;L2=(lower.tail-lower.head).length
 palm_offset=srcp-source_hand.translation
 neutral_relative=source_lower.inverted()@source_hand.to_quaternion()
 best=None;best_any=None
 def candidate(theta,swivel):
  td=Quaternion(tw,math.radians(theta))@forward
  tf=axes(linear@bindings.height_direction(target,td,True),linear@bindings.height_direction(target,tw,True))
  dq=(tf@source_frame.inverted()).to_quaternion();hq=dq@source_hand.to_quaternion()
  wrist=inv@bindings.inverse_height(target)-dq@palm_offset
  toward=wrist-S
  if not abs(L1-L2)+.003<toward.length<L1+L2-.003:return None
  base=Vector((sign*.65,-.10,-1));base-=toward.normalized()*base.dot(toward.normalized())
  pole=Quaternion(toward.normalized(),math.radians(swivel))@base.normalized()
  E=choose_elbow(S,wrist,L1,L2,pole)
  if sign*E.x<sign*S.x+.045 or E.z>S.z+.03:return None
  U=(E-S).normalized();L=(wrist-E).normalized();normal=U.cross(L).normalized()
  uq=orient(upper,U,normal);lq=orient(lower,L,normal)
  # No axial rotation of the whole lower arm: preserve the native hinge plane.
  neutral=lq@neutral_relative;relative=neutral.inverted()@hq
  swing,twist=relative.to_swing_twist('Y')
  swing_deg=min(math.degrees(swing.angle),360-math.degrees(swing.angle));twist_deg=math.degrees(twist)
  flex=math.degrees(U.angle(L))
  if not 12<flex<145:return None
  # Glove long axis is aligned with the actual forearm in the source. The hand
  # bone +Y differs by 6.7/7.3 degrees; its swing/twist is diagnostic, not anatomy.
  hand_d=tf.col[2].normalized();hand_w=tf.col[0].normalized()
  wrist_bend=math.degrees(hand_d.angle(L))
  native_width=(lq@source_lower.inverted())@source_frame.col[0]
  nw=native_width-L*native_width.dot(L);nw.normalize()
  hw=hand_w-L*hand_w.dot(L);hw.normalize()
  pronation=math.degrees(math.atan2(L.dot(nw.cross(hw)),nw.dot(hw)))
  score=wrist_bend**2*4+pronation**2*.35+theta**2*.025+swivel**2*.035
  return {'score':score,'theta':theta,'swivel':swivel,'wrist_swing':wrist_bend,'wrist_twist':pronation,
          'hand_bone_swing_diagnostic':swing_deg,'hand_bone_twist_diagnostic':twist_deg,
          'elbow_flex':flex,'E':E,'W':wrist,'uq':uq,'lq':lq,'hq':hq,'normal':normal}
 for theta in range(-75,76,5):
  for swivel in range(-90,91,5):
   c=candidate(theta,swivel)
   if c is None:continue
   if best_any is None or c['score']<best_any['score']:best_any=c
   if c['wrist_swing']<=8 and abs(c['wrist_twist'])<=45 and (best is None or c['score']<best['score']):best=c
 seed=best or best_any
 if seed:
  for theta in np.arange(seed['theta']-5,seed['theta']+5.01,1):
   for swivel in np.arange(seed['swivel']-5,seed['swivel']+5.01,1):
    c=candidate(float(theta),float(swivel))
    if c and c['wrist_swing']<=8 and abs(c['wrist_twist'])<=45 and (best is None or c['score']<best['score']):best=c
 if best is None:
  assert best_any is not None,(s,'no reachable arm solution',list(S),L1,L2,list(target))
  raise AssertionError(('wrist profile infeasible; change the target, not the gate',s,
                         {k:v for k,v in best_any.items() if isinstance(v,(int,float))}))
 for theta in np.arange(best['theta']-5,best['theta']+5.01,1):
  for swivel in np.arange(best['swivel']-5,best['swivel']+5.01,1):
   c=candidate(float(theta),float(swivel))
   if c and c['wrist_swing']<=8 and abs(c['wrist_twist'])<=45 and c['score']<best['score']:best=c
 upper.matrix=Matrix.LocRotScale(S,best['uq'],upper.matrix.to_scale());bpy.context.view_layer.update()
 lower.matrix=Matrix.LocRotScale(lower.head,best['lq'],lower.matrix.to_scale());bpy.context.view_layer.update()
 hand.matrix=Matrix.LocRotScale(hand.head,best['hq'],source_hand.to_scale());bpy.context.view_layer.update()
 actual=bindings.forward_height(rig.matrix_world@hand.matrix@source_hand.inverted()@srcp)
 assert (actual-target).length<1e-4,(s,list(actual),list(target))
 socket=source_hand.inverted()@srcp
 return {'source_palm_world_m':list(cal['palm']),'palm_bone_local_m':list(socket),
         'hand_region_vertices':cal['region'],'glove_vertices':cal['mesh_vertices'],
         'target_palm_world_m':list(target),'achieved_palm_world_m':list(actual),
         'knuckle_source_axis_world':list(cal['W']),'knuckle_target_axis_world':list(tw),
         'glove_long_axis_hand_local':list(source_hand.to_3x3().inverted()@source_frame.col[2]),
         'glove_width_axis_hand_local':list(source_hand.to_3x3().inverted()@source_frame.col[0]),
         'source_width_axis_lowerarm_local':list(source_lower.inverted()@source_frame.col[0]),
         'elbow_rig_space_m':list(lower.head),'wrist_rig_space_m':list(hand.head),
         'actual_glove_long_axis_to_forearm_deg':best['wrist_swing'],
         'glove_pronation_from_source_forearm_frame_deg':best['wrist_twist'],
         'hand_bone_swing_diagnostic_deg':best['hand_bone_swing_diagnostic'],
         'hand_bone_twist_diagnostic_deg':best['hand_bone_twist_diagnostic'],
         'elbow_flexion_deg':best['elbow_flex'],'elbow_swivel_deg':best['swivel'],
         'hand_inclination_deg':best['theta'],'whole_lower_arm_axial_roll_added_deg':0,
         'grip_status':'original open donor gloves retained; palm/haft layout only, not a closed-grip certification'}

def contacts():
 body=gk.world_bvh(bpy.data.objects['Male_Peasant_Body'])
 return {s:{n:len(gk.world_bvh(bpy.data.objects[n]).overlap(body)) for n in
             ['Lord_Varangian_Bracer_'+s,'Lord_Nordwar_Glove_'+s]} for s in 'RL'}

def preserve(p):
 assert {n:geo(bpy.data.objects[n]) for n in p['meshes']}==p['meshes']
 assert {n:material_hash(bpy.data.materials[n]) for n in p['materials']}==p['materials']
 assert {n:acts()[n] for n in p['actions']}==p['actions']
 assert all(joints()[n]==M for n,M in p['joints'].items() if n not in ARM_NAMES)

if MODE=='build':
 assert sha(bpy.data.filepath)==SOURCE_SHA
 original=rig.animation_data.action;protected=snapshot();source_contacts=contacts()
 original.use_fake_user=True;draft=original.copy();draft.name=ACTION;draft.use_fake_user=True;ac.play(rig,draft)
 bag=ac.channelbag(draft)
 for fc in list(bag.fcurves):
  if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in ARM_NAMES):bag.fcurves.remove(fc)
 # Calibrate in the existing preserved A-pose, using the corrected R3 arm bindings.
 for n in ARM_NAMES:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
 bpy.context.view_layer.update();cal={s:calibrate(s) for s in 'rl'}
 trials=[];record=None
 # Bounded placement trials. Keep the same shaft grip spacing and joint gates;
 # allow the rigid weapon to lean slightly forward as well as to the right.
 from itertools import product
 placements=[((x,y,z),(-.85,back,.52)) for x,y,z,back in product([.27],[-.36,-.39,-.42],[1.24,1.28],[.15,.20])]
 for center,axis in placements:
  LOW=Vector(center);AXIS=Vector(axis).normalized();PALMS={s:LOW+AXIS*(z-GRIPS['l']) for s,z in GRIPS.items()}
  for n in ARM_NAMES:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
  bpy.context.view_layer.update()
  try:
   record={s:fit_arm(s,cal[s]) for s in 'rl'}
   check=contacts()
   assert all(v==0 for side in check.values() for v in side.values()),('arm/body contact',check)
   print('## Chosen tilted mace placement',json.dumps({'lower_palm':center,'axis':list(AXIS)}),flush=True)
   break
  except AssertionError as error:
   trials.append({'lower_palm':center,'axis':axis,'rejected_reason':str(error)});record=None
   print('## Rejected placement',json.dumps(trials[-1]),flush=True)
 assert record is not None,('no bounded placement passed',trials)
 changes={n:rig.pose.bones[n].matrix_basis.copy() for n in ARM_NAMES}
 for n,M in changes.items():
  p=rig.pose.bones[n];p.matrix_basis=M
  for prop in ['location','rotation_quaternion','scale']:p.keyframe_insert(prop,frame=96)
 weapon=bpy.data.objects['Lord_Drawn_Spathion']
 weapon.matrix_world=Matrix.Translation(LOW)@Vector((0,0,1)).rotation_difference(AXIS).to_matrix().to_4x4()@Matrix.Translation((0,0,-GRIPS['l']))
 bpy.context.view_layer.update();preserve(protected)
 current_contacts=contacts()
 assert current_contacts['L']['Lord_Varangian_Bracer_L']==0,current_contacts
 assert current_contacts['L']['Lord_Nordwar_Glove_L']==0,current_contacts
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
 meta={'source_sha256':SOURCE_SHA,'candidate_sha256':sha(TARGET),'script_sha256':sha(__file__),
       'helpers_sha256':{str(p):sha(p) for p in [BOOTSTRAP_R3,HELPERS,Path(bindings.__file__),Path(gk.__file__),Path(ac.__file__)]},
       'protected':protected,'action':ACTION,'frame':96,'palms':record,
       'shaft_axis_world':list(AXIS),'shaft_tilt_from_vertical_deg':math.degrees(AXIS.angle(Vector((0,0,1)))),
       'hand_spacing_m':GRIPS['r']-GRIPS['l'],'weapon_grip_local_z_m':GRIPS,
       'source_body_crossing_pairs':source_contacts,'candidate_body_crossing_pairs':current_contacts,'rejected_placement_probes':trials,
       'scope':'two full arm chains and existing mace rigid transform only; original fingers, mesh/UV/weights, approved R4 materials and non-arm pose/actions preserved',
       'author_review':'pending','grip':'open source gloves unchanged; not closed-grip certified','animation':'one held pose, no loop or runtime integration'}
 (OUT/'manifest.json').write_text(json.dumps(meta,indent=2));print('## Tilted guard built',json.dumps({k:v for k,v in meta.items() if k not in ['protected']}),flush=True)
else:
 meta=json.loads((OUT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
 assert sha(SOURCE)==SOURCE_SHA and sha(__file__)==meta['script_sha256'];preserve(meta['protected'])
 if MODE=='audit':
  found=contacts();assert found==meta['candidate_body_crossing_pairs']
  palms={s:list(bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(d['palm_bone_local_m']))) for s,d in meta['palms'].items()}
  err=max((Vector(palms[s])-Vector(meta['palms'][s]['target_palm_world_m'])).length for s in 'rl');assert err<1e-4
  lengtherr=max(abs((rig.pose.bones[n].tail-rig.pose.bones[n].head).length-rig.pose.bones[n].bone.length) for n in ARM_NAMES)
  assert lengtherr<2e-6
  result={'fresh_palm_target_error_m':err,'arm_length_max_change_m':lengtherr,'body_surface_crossing_pairs':found,
          'mesh_uv_weight_fingerprints_preserved':len(meta['protected']['meshes']),
          'materials_preserved':len(meta['protected']['materials']),'previous_actions_preserved':len(meta['protected']['actions']),
          'all_non_arm_local_joints_including_fingers_preserved':True,'original_open_glove_shape_preserved':True,
          'scope':'static preservation and left bracer/glove versus body surface diagnostics, not complete collision or anatomy certification',
          'author_review':'pending','sprite_export_installation':'none'}
  (OUT/'audit.json').write_text(json.dumps(result,indent=2));print('## Tilted guard audit',json.dumps(result),flush=True)
 else:
  cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
  cam=gk.ensure_camera('Lord tilted guard review');frames=OUT/'frames';frames.mkdir(exist_ok=True)
  views={'front':((0,-6,1.15),(0,0,1),2.48,(540,675)),
         'quarter':((-4,-6,1.50),(0,0,1),2.48,(540,675)),
         'left':((6,0,1.15),(0,0,1),2.48,(540,675)),
         'right':((-6,0,1.15),(0,0,1),2.48,(540,675))}
  if MODE=='probe':views={k:v for k,v in views.items() if k in ['front','left']}
  if MODE=='rest':views={k:v for k,v in views.items() if k in ['quarter','right']}
  for name,(loc,target,scale,size) in views.items():
   cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
   gk.render_png(cam,frames/(name+'.png'),size);print('## Tilted guard preview',name,flush=True)
