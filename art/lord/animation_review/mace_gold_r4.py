"""R4: desaturate only the Lord's mace gold, retaining its texture and shine."""
from pathlib import Path
HELPERS=Path(__file__).parents[1]/'model_edits/hammered_helmet_r37.py'
exec(compile(HELPERS.read_text().split("if MODE=='build':")[0],str(HELPERS),'exec'))

OUT=ART/'lord/animation_review/guard_r4_mace_gold';OUT.mkdir(exist_ok=True)
SOURCE=ART/'lord/animation_review/guard_r3/Lord_Guard_R3_Layout.blend'
SOURCE_SHA='2390644746e2dd651a52a301ace41fc76fabc832faafac1cae7ebfd2ae4475c7'
TARGET=OUT/'Lord_Guard_R4_Muted_Mace_Gold.blend'
MATERIAL='Lord_Ornate_Mace_Gold'
NODE='R4 mace gold saturation to match armor'
SATURATION=.70
PARTS=['Lord_Drawn_Spathion','Lord_Sheathed_Spathion','Lord_Dropped_Spathion']

def structure():
 return {'geometry':{o.name:geo(o) for o in bpy.data.objects if o.type=='MESH'},
         'objects':{o.name:{'matrix_basis':[list(r) for r in o.matrix_basis],
                            'matrix_world':[list(r) for r in o.matrix_world],
                            'visible':[not o.hide_viewport,not o.hide_render],
                            'materials':[m.name if m else None for m in o.data.materials] if o.type=='MESH' else [],
                            'modifiers':[[m.name,m.type,m.show_viewport,m.show_render] for m in o.modifiers]}
                    for o in bpy.data.objects},
         'actions':acts(),'joints':joints(),
         'other_materials':{m.name:material_hash(m) for m in bpy.data.materials if m.use_nodes and m.name!=MATERIAL}}

def verify(meta):
 assert structure()==meta['protected']
 mat=bpy.data.materials[MATERIAL];h=mat.node_tree.nodes[NODE]
 assert abs(h.inputs['Saturation'].default_value-SATURATION)<1e-6
 assert h.inputs['Hue'].default_value==.5 and h.inputs['Value'].default_value==1 and h.inputs['Fac'].default_value==1
 assert json.loads(json.dumps(noncolor(mat)))==meta['mace_noncolor_shader']
 assert maps(mat)==meta['mace_texture_maps']

if MODE=='build':
 assert sha(bpy.data.filepath)==SOURCE_SHA
 assert rig.animation_data.action.name=='Lord_Guard_R3_Layout_Not_Final_Grip'
 before=structure();mat=bpy.data.materials[MATERIAL];nodes=mat.node_tree.nodes;links=mat.node_tree.links
 users={o.name for o in bpy.data.objects if o.type=='MESH' and mat in list(o.data.materials)}
 assert users==set(PARTS),users
 selection={n:sum(mat==bpy.data.objects[n].data.materials[p.material_index] for p in bpy.data.objects[n].data.polygons) for n in PARTS}
 assert min(selection.values())>0
 shader=nodes['Principled BSDF'];color=shader.inputs['Base Color'];assert len(color.links)==1
 original_link=color.links[0];source_color=original_link.from_socket
 noncolor_before=noncolor(mat);textures=maps(mat)
 world={o.name:gk.world_mesh(o)[0] for o in bpy.data.objects if o.type=='MESH' and not o.hide_render}
 np.savez_compressed(OUT/'source_world.npz',**world)
 h=nodes.new('ShaderNodeHueSaturation');h.name=NODE;h.label='Mace gold | saturation 70%'
 h.inputs['Hue'].default_value=.5;h.inputs['Saturation'].default_value=SATURATION;h.inputs['Value'].default_value=1;h.inputs['Fac'].default_value=1
 h.location=(shader.location.x-210,shader.location.y+120)
 links.remove(original_link);links.new(source_color,h.inputs['Color']);links.new(h.outputs['Color'],color)
 assert structure()==before and noncolor(mat)==noncolor_before and maps(mat)==textures
 bpy.context.view_layer.update()
 assert all(np.max(np.abs(gk.world_mesh(bpy.data.objects[n])[0]-co))==0 for n,co in world.items())
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
 meta={'source_sha256':SOURCE_SHA,'candidate_sha256':sha(TARGET),'script_sha256':sha(__file__),
       'protected':before,'material':MATERIAL,'selected_faces':selection,
       'mace_noncolor_shader':noncolor_before,'mace_texture_maps':textures,
       'hue':.5,'saturation':SATURATION,'value':1,'factor':1,
       'scope':'mace base-color saturation only; existing gold texture detail and metallic/roughness/normal response retained',
       'author_review':'pending','animation_status':'unchanged unfinished R3 guard layout; no export or installation'}
 (OUT/'manifest.json').write_text(json.dumps(meta,indent=2))
 print('## Mace gold adjusted',json.dumps({'material':MATERIAL,'saturation':SATURATION,'selected_faces':selection}),flush=True)
else:
 meta=json.loads((OUT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
 assert sha(SOURCE)==SOURCE_SHA and sha(__file__)==meta['script_sha256'];verify(meta)
 if MODE=='audit':
  source=np.load(OUT/'source_world.npz');errors={n:float(np.max(np.abs(gk.world_mesh(bpy.data.objects[n])[0]-source[n]))) for n in source.files}
  assert max(errors.values())==0
  result={'visible_meshes_checked':len(errors),'max_evaluated_geometry_displacement_m':max(errors.values()),
          'raw_mesh_uv_weights_checked':len(meta['protected']['geometry']),
          'other_materials_preserved':len(meta['protected']['other_materials']),
          'actions_preserved':len(meta['protected']['actions']),'all_joint_local_poses_preserved':True,
          'objects_material_assignments_visibility_modifiers_preserved':True,
          'mace_textures_metallic_roughness_normals_preserved':True,
          'only_mace_saturation_changed':True,'author_review':'pending',
          'scope':'static material preservation; no new animation or contact certification'}
  (OUT/'audit.json').write_text(json.dumps(result,indent=2));print('## Mace material audit',json.dumps(result),flush=True)
 else:
  cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
  cam=gk.ensure_camera('Lord mace gold review R4');frames=OUT/'frames';frames.mkdir(exist_ok=True)
  h=bpy.data.materials[MATERIAL].node_tree.nodes[NODE]
  views={'front':((0,-6,1.15),(0,0,1),2.48,(600,750)),
         'detail':((-2,-6,1.65),(0,-.14,1.50),1.20,(750,750))}
  for name,(loc,target,scale,size) in views.items():
   cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
   for role,sat in [('before',1),('after',SATURATION)]:
    h.inputs['Saturation'].default_value=sat
    gk.render_png(cam,frames/(role+'_'+name+'.png'),size);print('## Mace gold preview',role,name,flush=True)
  native_cfg=json.loads(json.dumps(cfg));native_cfg['px_per_m']=72;native_cfg['canvas']={'width':256,'height':256,'pivot_px':[128,80]}
  native_cam=rs.Camera(native_cfg)
  ground=bpy.data.objects.get('Ground')
  if ground:ground.hide_render=True
  for role,sat in [('before',1),('after',SATURATION)]:
   h.inputs['Saturation'].default_value=sat
   gk.render_png(native_cam.cam,frames/(role+'_native.png'),(256,256));print('## Mace native-size proof',role,flush=True)
  (OUT/'render.json').write_text(json.dumps({'candidate_sha256':meta['candidate_sha256'],
    'scene_frame':96,'samples':24,'renderer':'Cycles CPU; Standard/None; hoplite-b fixed lights; red team material tint',
    'same_scene_camera_lights_before_after':True,'native_camera':native_cam.info(),
    'review_only_no_export_or_installation':True},indent=2))
