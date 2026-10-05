"""R6: left overhand layout, with distal forearm rotation separate from elbow.

An isolated static candidate. No finger/geometry edits or runtime installation.
"""
from pathlib import Path
R5_RECIPE=Path(__file__).with_name('tilted_guard_r5.py')
exec(compile(R5_RECIPE.read_text().split("\nif MODE=='build':")[0],str(R5_RECIPE),'exec'))
SOURCE=OUT/'Lord_Guard_R5_Tilted_Two_Handed.blend'
SOURCE_SHA='5acec56f53a42be26d27bb5d7407212c9ddbc635aaf0c7a64b282acb5e219ee2'
R5=json.loads((OUT/'manifest.json').read_text())
OUT=ART/'lord/animation_review/guard_r6_left_overhand';OUT.mkdir(exist_ok=True)
TARGET=OUT/'Lord_Guard_R6_Left_Overhand.blend'
ACTION='Lord_Guard_R6_Left_Overhand_Pose'
LEFT=['upperarm_l','lowerarm_l','hand_l']
TWIST='Lord_R6_Left_Distal_Forearm_Rotation'
AXIS=Vector(R5['shaft_axis_world'])
PALMS={s:Vector(d['target_palm_world_m']) for s,d in R5['palms'].items()}

def raw_surface(obj):
 return digest({'co':[v.co[:] for v in obj.data.vertices],
                'faces':[(p.vertices[:],p.material_index) for p in obj.data.polygons],
                'uv':[[d.uv[:] for d in layer.data] for layer in obj.data.uv_layers]})

def skin_weights(obj):
 names={g.index:g.name for g in obj.vertex_groups}
 return [[(names[g.group],g.weight) for g in v.groups] for v in obj.data.vertices]

def install_distal_rotation(angle):
 """One native pronation helper; elbow frame stays on its original hinge.

 Only the existing left forearm weights are split onto the helper. The donor
 metal bracer receives a rigid transfer, so its plates do not corkscrew.
 The visible cloth receives a smooth elbow-to-wrist transition.
 """
 assert abs(angle)<=90
 original_rest={n:rig.data.bones[n].matrix_local.copy() for n in rig.data.bones.keys()}
 hand_matrix=rig.pose.bones['hand_l'].matrix.copy()
 bpy.context.view_layer.objects.active=rig;rig.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones
 lo=eb['lowerarm_l'];hand=eb['hand_l'];b=eb.new(TWIST)
 # A new zero-length EditBone cannot inherit its direction via matrix alone.
 # Establish its anatomical head/tail first, then copy the original roll.
 b.head=lo.head.copy();b.tail=lo.tail.copy();b.align_roll(lo.matrix.col[2].to_3d())
 b.parent=lo;b.use_connect=False;b.use_deform=True
 hand.use_connect=False;hand.parent=b;hand.matrix=original_rest['hand_l']
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 p=rig.pose.bones[TWIST];p.rotation_mode='XYZ';p.rotation_euler=(0,math.radians(angle),0)
 c=p.constraints.new('LIMIT_ROTATION');c.name='R6 isolated forearm pronation bound';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 c.use_limit_x=c.use_limit_y=c.use_limit_z=True;c.min_y=-math.pi/2;c.max_y=math.pi/2
 p.lock_rotation=(True,False,True);p.lock_location=(True,)*3;p.lock_scale=(True,)*3
 for kind,label,value in [('LIMIT_LOCATION','R6 no helper translation',0),('LIMIT_SCALE','R6 no helper stretch',1)]:
  c=p.constraints.new(kind);c.name=label;c.owner_space='LOCAL'
  for axis in 'xyz':
   setattr(c,'use_min_'+axis,True);setattr(c,'use_max_'+axis,True)
   setattr(c,'min_'+axis,value);setattr(c,'max_'+axis,value)
 bpy.context.view_layer.update()
 rig.pose.bones['hand_l'].matrix=hand_matrix;bpy.context.view_layer.update()
 start=rig.data.bones['lowerarm_l'].head_local;end=rig.data.bones['hand_l'].head_local
 direction=(end-start).normalized();length=(end-start).length;skin={}
 for obj in bpy.data.objects:
  if obj.type!='MESH' or not any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers):continue
  old=obj.vertex_groups.get('lowerarm_l')
  if old is None:continue
  selected=[(v.index,next((g.weight for g in v.groups if g.group==old.index),0)) for v in obj.data.vertices]
  selected=[(i,w) for i,w in selected if w>1e-7]
  if not selected:continue
  before=skin_weights(obj);new=obj.vertex_groups.new(name=TWIST)
  positions=obj.data.attributes.get('Lord_guard_preheight_bind_position')
  tr=rig.matrix_world.inverted()@obj.matrix_world;changes=0
  for i,w in selected:
   q=positions.data[i].vector if positions else obj.data.vertices[i].co
   t=(tr@q-start).dot(direction)/length
   t=1.0 if obj.name=='Lord_Varangian_Bracer_L' else float(np.clip((t-.25)/.55,0,1))
   if obj.name!='Lord_Varangian_Bracer_L':t=t*t*(3-2*t)
   if t<=0:continue
   old.add([i],w*(1-t),'REPLACE');new.add([i],w*t,'REPLACE');changes+=1
  skin[obj.name]={'selected_forearm_vertices':len(selected),'changed_vertices':changes,
                 'source_weights':before,'candidate_weights':skin_weights(obj),
                 'rule':'rigid original metal bracer transfer' if obj.name=='Lord_Varangian_Bracer_L' else 'smooth distal forearm rotation'}
 assert skin['Male_Peasant_Arms']['changed_vertices']>10
 assert skin['Lord_Varangian_Bracer_L']['changed_vertices']>10
 for n,M in original_rest.items():
  assert max(abs(M[i][j]-rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-6,n
 bpy.context.view_layer.update();return skin

def preserved(meta):
 p=meta['protected'];changed=meta['forearm_skin'].keys()
 assert all(geo(bpy.data.objects[n])==h for n,h in p['meshes'].items() if n not in changed)
 assert all(raw_surface(bpy.data.objects[n])==h for n,h in meta['raw_geometry_uv'].items())
 assert {n:material_hash(bpy.data.materials[n]) for n in p['materials']}==p['materials']
 assert {n:acts()[n] for n in p['actions']}==p['actions']
 assert all(joints()[n]==M for n,M in p['joints'].items() if n not in LEFT)
 weapon=bpy.data.objects['Lord_Drawn_Spathion']
 assert [list(row) for row in weapon.matrix_world]==meta['weapon_world_matrix']

if MODE=='build':
 assert sha(bpy.data.filepath)==SOURCE_SHA
 protected=snapshot();geometry={n:raw_surface(bpy.data.objects[n]) for n in protected['meshes']}
 weapon=[list(row) for row in bpy.data.objects['Lord_Drawn_Spathion'].matrix_world]
 original=rig.animation_data.action;original.use_fake_user=True;draft=original.copy();draft.name=ACTION;draft.use_fake_user=True;ac.play(rig,draft)
 bag=ac.channelbag(draft)
 for fc in list(bag.fcurves):
  if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in LEFT):bag.fcurves.remove(fc)
 for n in LEFT:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
 bpy.context.view_layer.update();cal=calibrate('l')
 # Reuse the immutable fitting math but invert only the left width target.
 # The 45-degree R5 wrist-roll proxy is replaced by an explicitly separate
 # native distal-forearm control (90-degree outer bound, not wrist torsion).
 fn=R5_RECIPE.read_text().split('def fit_arm(s,cal):')[1].split('\ndef contacts():')[0]
 fn='def fit_overhand(s,cal):'+fn
 fn=fn.replace('tw=-AXIS','tw=AXIS').replace('range(-90,91,5)','range(-175,176,5)')
 fn=fn.replace("c['wrist_swing']<=8 and abs(c['wrist_twist'])<=45", "c['wrist_swing']<=8 and abs(c['wrist_twist'])<=90")
 exec(compile(fn,str(__file__),'exec'))
 left=fit_overhand('l',cal);skin=install_distal_rotation(left['glove_pronation_from_source_forearm_frame_deg'])
 for n in LEFT+[TWIST]:
  pb=rig.pose.bones[n]
  for prop in ['location','rotation_euler' if n==TWIST else 'rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=96)
 bpy.context.view_layer.update()
 meta={'source_sha256':SOURCE_SHA,'script_sha256':sha(__file__),'fitting_helper_sha256':sha(R5_RECIPE),
       'protected':protected,'raw_geometry_uv':geometry,'weapon_world_matrix':weapon,
       'forearm_skin':skin,'left_palm':left,'right_palm':R5['palms']['r'],
       'action':ACTION,'frame':96,'native_distal_control':TWIST,
       'scope':'left chain and distal forearm articulation only; original raw mesh/UV/fingers/materials, right arm and mace preserved',
       'author_review':'pending','closed_glove_grasp':'not addressed; original open donor gloves unchanged',
       'past_actions':'key data retained; left chain needs explicit migration before playing past actions',
       'sprites_runtime_game':'none'}
 preserved(meta)
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
 meta['candidate_sha256']=sha(TARGET);(OUT/'manifest.json').write_text(json.dumps(meta,indent=2))
 print('## Left overhand static candidate',json.dumps({'file':str(TARGET),'forearm_rotation_deg':left['glove_pronation_from_source_forearm_frame_deg'],
       'skin':{n:{k:v for k,v in d.items() if k not in ['source_weights','candidate_weights']} for n,d in skin.items()}}),flush=True)
else:
 meta=json.loads((OUT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
 preserved(meta)
 cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
 cam=gk.ensure_camera('Lord left overhand review');frames=OUT/'frames';frames.mkdir(exist_ok=True)
 views={'front':((0,-6,1.15),(0,0,1),2.48,(540,675)),
        'left':((6,0,1.15),(0,0,1),2.48,(540,675)),
        'quarter':((-4,-6,1.50),(0,0,1),2.48,(540,675)),
        'right':((-6,0,1.15),(0,0,1),2.48,(540,675)),
        'hand':((2,-4,2.3),(.29,-.4,1.29),.52,(600,600))}
 if MODE=='probe':views={k:v for k,v in views.items() if k in ['front','left','hand']}
 if MODE=='rest':views={k:v for k,v in views.items() if k in ['quarter','right']}
 for name,(loc,target,scale,size) in views.items():
  cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
  gk.render_png(cam,frames/(name+'.png'),size);print('## Left overhand review',name,flush=True)
