"""Gold finish on leather armor bindings, with matching barding edging."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import trim_shader as ts,preservation as pv,gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H.parent/'design_r14/manifest.json').read_text());source=Path(m['candidate']);assert sha(source)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};geometry=pv.geometry_snapshot();pose=pv.poses()
before_bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
changes=[];normal_links={}
for name,kind in [('Mameluke_Dark_Metal_Lamellar_R8','torso'),('Cataphract_Varangian_Bracers_Greaves_Boots_R2','limb')]:
 o=bpy.data.objects[name];src=o.material_slots[0].material;mat=src.copy();mat.name='Mameluke_Gold_Armor_Bindings_R15_'+kind
 shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');normal=[(l.from_node.name,l.from_socket.name) for l in shader.inputs['Normal'].links]
 ts.apply(mat,kind);assert normal==[(l.from_node.name,l.from_socket.name) for l in shader.inputs['Normal'].links];normal_links[name]=normal
 o.material_slots[0].link='OBJECT';o.material_slots[0].material=mat;changes.append({'object':name,'slot':0,'before':src.name,'after':mat.name,'region':'Original warm brown nonmetal bindings within verified plate atlas fields and 12-texel neighborhood of actual plate metal','normal_preserved':True})
hem=[];horse_mat=None
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 for si,slot in enumerate(o.material_slots):
  src=slot.material
  if not src or src.name!='Cataphract_R10_Rider_Matching_Hem_Leather':continue
  if horse_mat is None:
   horse_mat=src.copy();horse_mat.name='Mameluke_Horse_Armor_Gold_Edging_R15';horse_mat.use_nodes=True;nt=horse_mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
   oldcolor=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
   if oldcolor:
    bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(oldcolor,bw.inputs[0]);mapper=nt.nodes.new('ShaderNodeMapRange');mapper.clamp=True;nt.links.new(bw.outputs[0],mapper.inputs['Value']);mapper.inputs['From Min'].default_value=.005;mapper.inputs['From Max'].default_value=.1
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='Source armor edging grain into gold R15';mix.inputs[1].default_value=(.26,.12,.018,1);mix.inputs[2].default_value=(.58,.34,.065,1);nt.links.new(mapper.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
   else:bs.inputs['Base Color'].default_value=(.44,.245,.045,1)
   for key,value in [('Metallic',.95),('Roughness',.35),('Coat Weight',0)]:
    for link in list(bs.inputs[key].links):nt.links.remove(link)
    bs.inputs[key].default_value=value
  slot.link='OBJECT';slot.material=horse_mat;hem.append(o.name);changes.append({'object':o.name,'slot':si,'before':src.name,'after':horse_mat.name,'region':'Separate existing leather armor hem/seam mesh; source saddle/harness excluded'})
assert len(hem)==5,hem
changed={r['object'] for r in changes}
def verify():
 for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
 assert pv.geometry_snapshot()==geometry and pv.poses()==pose
 for name,v in before_bindings.items():
  if name not in changed:assert [s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]==v,name
 for row in changes:assert bpy.data.objects[row['object']].material_slots[row['slot']].material.name==row['after']
 for name,n in normal_links.items():
  bs=next(node for node in bpy.data.objects[name].material_slots[0].material.node_tree.nodes if node.type=='BSDF_PRINCIPLED');assert [(l.from_node.name,l.from_socket.name) for l in bs.inputs['Normal'].links]==n
verify();(H/'_work').mkdir(exist_ok=True);candidate=H/'_work/Mameluke_Gold_Armor_Bindings_R15.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();verify()
manifest={'source':str(source),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,'active_helmet':m['active_helmet'],'material_changes':changes,'horse_armor_edging_objects':hem,'original_geometry_uv_weights_preserved':len(geometry),'world_transforms_preserved':len(worlds),'both_rig_poses_preserved':True,'other_material_bindings_preserved':len(before_bindings)-len(changed),'original_normals_and_rough_surface_detail_retained':True,'texture_files_not_edited':True,'skin_helmet_nasal_sabre_unchanged':True,'selection_proof':'Actual front and quarter Cycles renders inspected before saved edit; red mask shows plate bindings/lacing, not padded cloth','coverage':'Static material/UV/geometry preservation and multi-angle Cycles review only; no animation, sprites or game deployment','author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved gold armor bindings',json.dumps(manifest),flush=True)
import runpy
runpy.run_path(str(H/'render_review.py'),run_name='__main__')
