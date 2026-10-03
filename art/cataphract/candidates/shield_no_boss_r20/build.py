"""Mask only the central steel boss and its front rivets, on private board copies."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_no_boss_r20'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c

def remove_baked_boss_shadow(mat,board,offset):
 """Local shader repair, not texture/sprite painting; original maps remain packed intact."""
 mat=mat.copy();mat.name=mat.name+'_No_Boss_R20';nt=mat.node_tree
 coords=nt.nodes.new('ShaderNodeTexCoord');coords.name='R20_Original_Board_Coordinates';coords.object=board
 delta=nt.nodes.new('ShaderNodeVectorMath');delta.operation='SUBTRACT';delta.inputs[1].default_value=(.488303774,0,.195656397);nt.links.new(coords.outputs['Object'],delta.inputs[0])
 plane=nt.nodes.new('ShaderNodeVectorMath');plane.operation='MULTIPLY';plane.inputs[1].default_value=(1,0,1);nt.links.new(delta.outputs['Vector'],plane.inputs[0])
 radius=nt.nodes.new('ShaderNodeVectorMath');radius.operation='LENGTH';nt.links.new(plane.outputs['Vector'],radius.inputs[0])
 mask=nt.nodes.new('ShaderNodeMapRange');mask.name='R20_Boss_Shadow_Repair_Only';mask.interpolation_type='SMOOTHERSTEP';mask.clamp=True
 mask.inputs['From Min'].default_value=.064;mask.inputs['From Max'].default_value=.080;mask.inputs['To Min'].default_value=1;mask.inputs['To Max'].default_value=0;nt.links.new(radius.outputs['Value'],mask.inputs['Value'])
 uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=board.data.uv_layers.active.name
 shift=nt.nodes.new('ShaderNodeVectorMath');shift.operation='ADD';shift.inputs[1].default_value=(*offset,0);nt.links.new(uv.outputs['UV'],shift.inputs[0])
 for name in ['Image Texture','Image Texture.001']:
  source=nt.nodes[name];destinations=[l.to_socket for l in nt.links if l.from_socket==source.outputs['Color']]
  sample=nt.nodes.new('ShaderNodeTexImage');sample.name='R20_Clear_Adjacent_Surface_'+name;sample.image=source.image;sample.extension=source.extension;sample.interpolation=source.interpolation;nt.links.new(shift.outputs['Vector'],sample.inputs['Vector'])
  mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R20_Repair_'+name;nt.links.new(mask.outputs['Result'],mix.inputs[0]);nt.links.new(source.outputs['Color'],mix.inputs[1]);nt.links.new(sample.outputs['Color'],mix.inputs[2])
  for socket in destinations:nt.links.new(mix.outputs['Color'],socket)
 mat.use_fake_user=True
 return mat
parent=json.loads((R/'art/cataphract/review/shield_emblems_r19/manifest.json').read_text())
variants=[]
for v in parent['variants']:
 source=R/v['scene'];assert c.sha(source)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
 p={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
 original=bpy.data.objects['Cataphract_Shield'];me=original.data;keys=[tuple(round(x,6) for x in a.co) for a in me.vertices];edges={k:set() for k in keys}
 for e in me.edges:
  a,b=[keys[i] for i in e.vertices];edges[a].add(b);edges[b].add(a)
 seen=set();selected=set();pieces=[]
 for key in edges:
  if key in seen:continue
  stack=[key];part=set()
  while stack:
   k=stack.pop()
   if k in part:continue
   part.add(k);stack.extend(edges[k]-part)
  seen.update(part);ids={i for i,k in enumerate(keys) if k in part};faces=[f for f in me.polygons if all(i in ids for i in f.vertices)];co=np.array([me.vertices[i].co[:] for i in ids])
  r=np.linalg.norm(co[:,[0,2]]-np.array([.488303774,.195656397]),axis=1)
  if faces and all(f.material_index==1 for f in faces) and r.max()<.069 and co[:,1].min()<-.024:
   selected.update(ids);pieces.append({'vertices':len(ids),'faces':len(faces),'bounds':[co.min(0).tolist(),co.max(0).tolist()]})
 assert len(pieces)==9 and len(selected)==281,(len(pieces),len(selected))
 # Original object is retained hidden so all original paint parent/mounts stay exact.
 ob=original.copy();ob.data=original.data.copy();ob.name='Cataphract_No_Boss_Shield_R20';bpy.context.scene.collection.objects.link(ob)
 ob.parent=original;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
 group=ob.vertex_groups.new(name='R20_Central_Boss_And_Front_Rivets');group.add(sorted(selected),1,'REPLACE')
 mask=ob.modifiers.new('R20_Remove_Central_Steel_Boss','MASK');mask.vertex_group=group.name;mask.invert_vertex_group=True
 ob['boss_removed']=True;ob['appearance_only']=True
 original.hide_render=True;original.hide_viewport=True
 # The old boss shadow is baked into the source albedo. Borrow adjacent grain
 # only beneath that removed fitting, with a 16mm feather. UV displacement is
 # measured from the original front surface, not guessed in image coordinates.
 front=[t for t in me.loop_triangles if t.material_index==0 and t.normal.y<-.2]
 if not front:me.calc_loop_triangles();front=[t for t in me.loop_triangles if t.material_index==0 and t.normal.y<-.2]
 uv=me.uv_layers.active
 def surface_uv(x,z):
  for t in front:
   pos=np.array([[me.vertices[i].co.x,me.vertices[i].co.z,1] for i in t.vertices])
   if abs(np.linalg.det(pos))<1e-12:continue
   weights=np.linalg.solve(pos.T,np.array([x,z,1]))
   if min(weights)>=-1e-7:
    return weights@np.array([uv.data[l].uv[:] for l in t.loops])
  raise ValueError('Reference point outside original shield face')
 uvshift=(surface_uv(.488303774+.145,.195656397)-surface_uv(.488303774,.195656397)).tolist()
 print('## measured clear-surface UV displacement',uvshift,flush=True)
 ob.data.materials[0]=remove_baked_boss_shadow(original.data.materials[0],original,uvshift)
 paint=bpy.data.objects[v['paint_object']];paint.material_slots[0].link='OBJECT'
 paint.material_slots[0].material=remove_baked_boss_shadow(paint.data.materials[0],original,uvshift)
 file=OUT/f"_work/cataphract_{v['pattern']}_no_boss_r20.blend";file.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
 variants.append({'pattern':v['pattern'],'source':str(source.relative_to(R)),'source_sha256':v['scene_sha256'],'scene':str(file.relative_to(R)),'scene_sha256':c.sha(file),'paint_object':v['paint_object'],'board_object':ob.name,'protected':p,'selected_vertices':sorted(selected),'selected_components':pieces,'private_board_hash':c.mesh_hash(ob),'paint_state':c.state(paint),'private_materials':{m.name:c.material_hash(m) for m in [ob.data.materials[0],paint.material_slots[0].material]},'shader_shadow_repair':{'center_xz':[.488303774,.195656397],'inner_outer_radius_m':[.064,.080],'adjacent_local_x_offset_m':.145,'uv_offset':uvshift,'original_images_unchanged':True}})
 print('## boss removed',v['pattern'],len(selected),sum(x['faces'] for x in pieces),flush=True)
(OUT/'manifest.json').write_text(json.dumps({'variants':variants,'center_x':parent['center_x'],'author_review':'pending','installed':False,'scope':'Remove central boss and eight front boss rivets on Chi-Rho/cross only; local shader removes baked boss shadow, sampling unchanged adjacent grain. Other geometry, fittings and mounts unchanged.'},indent=2))
