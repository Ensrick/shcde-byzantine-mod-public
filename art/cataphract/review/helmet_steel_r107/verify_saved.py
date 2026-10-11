"""Read-only recovery after a receipt error; never rebuild or overwrite native."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path.insert(0,str(H))
from audit import c,shader,snapshot,motion
case=json.loads((H/'case.json').read_text(encoding='utf8'));inv=json.loads((H/'inventory.json').read_text(encoding='utf8'))
source=R/case['source'];assert c.sha(source)==case['source_sha256']
dest=W/'Cataphract_Helmet_Steel_R107.blend';expected='915db77b314135bbc21ea8dc4639d526ad4a01259e3ec03cd26894a778ec17f3'
assert c.sha(dest)==expected
bpy.ops.wm.open_mainfile(filepath=str(source));base=snapshot();base_motion=motion()
bpy.ops.wm.open_mainfile(filepath=str(dest));assert snapshot()==base and motion()==base_motion
ob=bpy.data.objects[case['helmet_object']];rows=[]
for spec in inv['materials']:
    i=spec['slot'];original=bpy.data.materials[spec['material']];slot=ob.material_slots[i];clone=slot.material
    assert slot.link=='OBJECT' and clone.name=='R107_'+original.name
    assert shader(original,True)==shader(clone,True)
    a=original.node_tree.nodes['R33_Worn_Steel_Tone'].color_ramp.elements
    b=clone.node_tree.nodes['R33_Worn_Steel_Tone'].color_ramp.elements
    assert len(a)==len(b)==2
    for x,y in zip(a,b):
        assert x.position==y.position and x.color[3]==y.color[3]
        assert max(abs(y.color[j]-1.3*x.color[j]) for j in range(3))<1e-7
    count=sum(p.material_index==i for p in ob.data.polygons);assert count>0
    rows.append({'slot':i,'original':original.name,'candidate':clone.name,'faces':count,
      'tone_before':[list(e.color) for e in a],'tone_after':[list(e.color) for e in b],
      'original_shader_hash':shader(original),'candidate_shader_hash':shader(clone)})
assert c.sha(source)==case['source_sha256'] and c.sha(dest)==expected
preserved={'mesh_uv_weights_shapes':len(base['meshes']),'original_materials':len(base['original_materials']),
 'original_images':len(base['images']),'all_actions':len(base['actions']),
 'all_object_and_attachment_states':True,'rigs':len(base['rigs']),'sampled_motion_phases':len(base_motion)}
(H/'scene_receipt.json').write_text(json.dumps({'source':case['source'],'source_sha256':case['source_sha256'],
 'scene':dest.relative_to(R).as_posix(),'scene_sha256':expected,'helmet_object':case['helmet_object'],
 'linear_albedo_multiplier':1.3,'materials':rows,'native_reopened':True,'preserved':preserved,
 'scope':'Two private OBJECT slots; only native worn-steel tone ramp RGB altered. Original albedo/normal/wear, metallic/roughness, team colors and all model/action data unchanged.',
 'status':'PROPOSED; author review pending; no export/install'},indent=2)+'\n',encoding='utf8')
(H/'saved_checks.json').write_text(json.dumps({'source_sha256':case['source_sha256'],'candidate_sha256':expected,'faults':[],
 'native_reopened':True,'protected_source_unchanged':True,'preserved':preserved,'native_slot_graphs_verified':True,
 'ramp_aware_fingerprints':True,'candidate_not_rebuilt_or_resaved':True,
 'limits':'Material-only preservation and 11 native pose samples; not a new anatomical/contact or full-action approval. Original R106 evidence retained.'},indent=2)+'\n',encoding='utf8')
print('## R107 saved native independently reread; preservation and two tone-only material changes verified',flush=True)
