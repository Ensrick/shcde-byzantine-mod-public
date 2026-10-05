"""Read the accepted Lord and original human-authored guard source."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);HERE=F.parent;R9=HERE.parent/'carry_r9/translation'
assert sha(bpy.data.filepath)==json.loads((R9/'manifest.json').read_text())['candidate_sha256']
protected=snapshot();bone_names=['pelvis','spine_01','spine_02','spine_03','neck_01','Head']+[n+'_'+s for s in 'lr' for n in ['thigh','calf','foot','ball']]
info={'source_sha256':sha(bpy.data.filepath),'rig_world':[list(r) for r in rig.matrix_world],
 'bones':{n:{'basis':[list(r) for r in rig.pose.bones[n].matrix_basis],'pose':[list(r) for r in rig.pose.bones[n].matrix],
 'rest':[list(r) for r in rig.data.bones[n].matrix_local],'head':list(rig.pose.bones[n].head),'tail':list(rig.pose.bones[n].tail),
 'constraints':[(c.name,c.type) for c in rig.pose.bones[n].constraints]} for n in bone_names},'gear':[]}
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_render:
  info['gear'].append({'name':o.name,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,
   'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers],
   'bounds':list(map(list,[gk.world_mesh(o)[0].min(0),gk.world_mesh(o)[0].max(0)]))})
before=set(bpy.data.objects);library=ART/'shared_humanoid/assets/UAL1_Standard.glb'
bpy.ops.import_scene.gltf(filepath=str(library));new=list(set(bpy.data.objects)-before)
source=next(o for o in new if o.type=='ARMATURE');action=bpy.data.actions['Sword_Idle'];ac.play(source,action)
scene.frame_set(16);bpy.context.view_layer.update()
info['donor']={'file':str(library),'sha256':sha(library),'action':'Sword_Idle','frame':16,'frame_range':list(action.frame_range),
 'world':[list(r) for r in source.matrix_world],
 'bones':{n:{'basis':[list(r) for r in source.pose.bones[n].matrix_basis],
 'quaternion':list(source.pose.bones[n].rotation_quaternion),'pose':[list(r) for r in source.pose.bones[n].matrix],
 'rest':[list(r) for r in source.data.bones[n].matrix_local],
 'head_world':list(source.matrix_world@source.pose.bones[n].head),'tail_world':list(source.matrix_world@source.pose.bones[n].tail)} for n in bone_names}}
(HERE/'source_inspection.json').write_text(json.dumps(info,indent=2))
for o in bpy.data.objects:
 if o not in new:o.hide_render=True
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
cam=gk.ensure_camera('Original Quaternius guard reference');cam.location=(3,-6,1.6);cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.45
gk.render_png(cam,HERE/'source_guard.png',(540,675))
print('## Human guard and accepted Lord inspected',json.dumps({'donor':info['donor']['sha256'],'source_frame':16,'gear_count':len(info['gear'])}),flush=True)
