"""Lift the existing textured steel albedo, preserving its complete source."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path.insert(0,str(H))
from audit import c,shader,snapshot,motion
case=json.loads((H/'case.json').read_text(encoding='utf8'));source=R/case['source'];assert c.sha(source)==case['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));base=snapshot();base_motion=motion();ob=bpy.data.objects[case['helmet_object']];rows=[]
(W/'source_preservation.json').write_text(json.dumps({'snapshot':base,'motion':base_motion},indent=2)+'\n',encoding='utf8')
for i,slot in enumerate(ob.material_slots):
    original=slot.material
    # After replacing an OBJECT slot, its former private shader has no users.
    # Retain that exact source graph as an unused reference in the saved file.
    original.use_fake_user=True
    clone=original.copy();clone.name='R108_'+original.name
    assert shader(original)==shader(clone)
    tree=clone.node_tree;bsdf=tree.nodes['Principled BSDF'];target=bsdf.inputs['Base Color'];link=target.links[0]
    assert len(target.links)==1 and link.from_node.name=='R33_Keep_Native_Texture'
    before=link.from_socket
    gamma=tree.nodes.new('ShaderNodeGamma');gamma.name='R108_Steel_Dark_Midtone_Lift';gamma.label='Steel albedo lift; gamma 0.85';gamma.inputs['Gamma'].default_value=.85
    tree.links.remove(link);tree.links.new(before,gamma.inputs['Color']);tree.links.new(gamma.outputs['Color'],target)
    # Verify the original nodes/inputs exactly and allow just the one new node
    # and the declared replaced Base Color edge. Link order is immaterial.
    from compare_shader import normalized_shader
    assert normalized_shader(original)==normalized_shader(clone,strip_gamma=True)
    slot.link='OBJECT';slot.material=clone
    rows.append({'slot':i,'original':original.name,'candidate':clone.name,'faces':sum(p.material_index==i for p in ob.data.polygons),
      'gamma':float(gamma.inputs['Gamma'].default_value),'original_shader_hash':shader(original),'candidate_shader_hash':shader(clone),
      'preserved_graph_signature':normalized_shader(original)})
assert all(x['faces']>0 for x in rows) and snapshot()==base and motion()==base_motion
dest=W/'Cataphract_Helmet_Steel_R108B.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
digest=c.sha(dest);bpy.ops.wm.open_mainfile(filepath=str(dest));assert snapshot()==base and motion()==base_motion
for row in rows:
    mat=bpy.data.objects[case['helmet_object']].material_slots[row['slot']].material
    assert shader(mat)==row['candidate_shader_hash'] and normalized_shader(mat,strip_gamma=True)==row['preserved_graph_signature']
assert c.sha(source)==case['source_sha256']
preserved={'mesh_uv_weights_shapes':len(base['meshes']),'original_materials':len(base['original_materials']),'original_images':len(base['images']),
 'all_actions':len(base['actions']),'all_object_and_attachment_states':True,'rigs':len(base['rigs']),'sampled_motion_phases':len(base_motion)}
(H/'scene_receipt.json').write_text(json.dumps({'source':case['source'],'source_sha256':case['source_sha256'],'scene':dest.relative_to(R).as_posix(),
 'scene_sha256':digest,'helmet_object':case['helmet_object'],'materials':rows,'albedo_gamma':.85,'native_reopened':True,'preserved':preserved,
 'scope':'Only two private helmet OBJECT slots and one gamma node per clone on final Base Color; original ramp, all textures/wear, metallic/roughness and all model/motion/other materials retained. Two original private shader graphs retained as unused fake-user references to survive native saving.',
 'status':'PROPOSED; author review pending; no export/install'},indent=2)+'\n',encoding='utf8')
(H/'saved_checks.json').write_text(json.dumps({'source_sha256':case['source_sha256'],'candidate_sha256':digest,'faults':[],
 'native_reopened':True,'protected_source_unchanged':True,'preserved':preserved,'native_slot_graphs_verified':True,'ramp_aware_fingerprints':True,
 'original_nodes_and_shader_edges_exact_except_declared_gamma':True,
 'limits':'Material-only preservation and 11 native pose samples; not new anatomy/contact/full-action approval. R106/R107 evidence retained.'},indent=2)+'\n',encoding='utf8')
print('## R108 saved/reopened; tone-only helmet change and native preservation verified',flush=True)
