"""Hide obsolete jacket sleeves still following the rejected old arm pose."""
import bpy,sys,json,hashlib
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);source=Path(bpy.data.filepath)
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();body=bpy.data.objects['Male_Peasant_Body'];body.data=body.data.copy()
names={g.index:g.name for g in body.vertex_groups};w=[sum(g.weight for g in v.groups if names[g.group].startswith(('upperarm_','lowerarm_','hand_','VG_ANAT_ARM'))) for v in body.data.vertices]
selected=[sum(w[i] for i in p.vertices)/len(p.vertices)>.1 for p in body.data.polygons]
assert 20<sum(selected)<len(selected)*.65,(sum(selected),len(selected))
attr=body.data.attributes.new('R28_obsolete_old_rig_sleeves','BOOLEAN','FACE');attr.data.foreach_set('value',selected)
ng=bpy.data.node_groups.new('R28 original source arms replace old jacket sleeves','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');a=ng.nodes.new('NodeGroupInput');b=ng.nodes.new('NodeGroupOutput');field=ng.nodes.new('GeometryNodeInputNamedAttribute');field.data_type='BOOLEAN';field.inputs['Name'].default_value=attr.name;delete=ng.nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE';ng.links.new(a.outputs[0],delete.inputs['Geometry']);ng.links.new(field.outputs['Attribute'],delete.inputs['Selection']);ng.links.new(delete.outputs[0],b.inputs[0]);mod=body.modifiers.new('R28 hide obsolete old-rig sleeve caps only','NODES');mod.node_group=ng
body['R28_LAYER_NOTE']='Original source arm mesh supplies both sleeves. Old jacket sleeve caps followed rejected old-rig arms; hidden in 3D, raw geometry/skin/materials retained. Torso jacket retained.'
bpy.context.view_layer.update();candidate=out/'Lord_R28_Carry_Skirt.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'finish.json').write_text(json.dumps(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),body_sleeve_faces_hidden=sum(selected),body_faces=len(selected),source_raw_body_unchanged=True,scope='3D garment visibility only, obsolete old-rig sleeve caps hidden; new original source arm mesh untouched.'),indent=2))
print('## R28 obsolete sleeve caps',sum(selected),len(selected),flush=True)
