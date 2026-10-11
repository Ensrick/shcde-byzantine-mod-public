"""Brighten only the existing steel-tone ramps on private helmet materials."""
from pathlib import Path
import bpy, json, sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H))
from audit import c,shader,snapshot,motion
case=json.loads((H/'case.json').read_text(encoding='utf8'));source=R/case['source']
assert c.sha(source)==case['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
base=snapshot();base_motion=motion();ob=bpy.data.objects[case['helmet_object']]
assert len(ob.material_slots)==2
rows=[]
for i,slot in enumerate(ob.material_slots):
    original=slot.material;clone=original.copy();clone.name='R107_'+original.name
    ramp=clone.node_tree.nodes.get('R33_Worn_Steel_Tone')
    assert ramp and len(ramp.color_ramp.elements)==2
    old=[list(e.color) for e in ramp.color_ramp.elements]
    for e in ramp.color_ramp.elements:
        e.color=tuple(float(v)*1.30 for v in e.color[:3])+(e.color[3],)
        assert max(e.color[:3])<1.0
    assert shader(original,True)==shader(clone,True),'Undeclared shader edit'
    slot.link='OBJECT';slot.material=clone
    rows.append({'slot':i,'original':original.name,'candidate':clone.name,
      'faces':sum(p.material_index==i for p in ob.data.polygons),'tone_before':old,
      'tone_after':[list(e.color) for e in ramp.color_ramp.elements],
      'original_shader_hash':shader(original),'candidate_shader_hash':shader(clone)})
assert all(r['faces']>0 for r in rows)
assert snapshot()==base and motion()==base_motion
dest=W/'Cataphract_Helmet_Steel_R107.blend';assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
candidate_sha=c.sha(dest)
bpy.ops.wm.open_mainfile(filepath=str(dest))
assert snapshot()==base and motion()==base_motion,'Native preservation drift after reopen'
for row in rows:
    slot=bpy.data.objects[case['helmet_object']].material_slots[row['slot']]
    assert slot.link=='OBJECT' and slot.material.name==row['candidate']
    assert shader(slot.material)==row['candidate_shader_hash']
assert c.sha(source)==case['source_sha256']
receipt={'source':case['source'],'source_sha256':case['source_sha256'],
 'scene':dest.relative_to(R).as_posix(),'scene_sha256':candidate_sha,
 'helmet_object':case['helmet_object'],
 'linear_albedo_multiplier':1.30,'materials':rows,'native_reopened':True,
 'preserved':{'mesh_uv_weights_shapes':len(base['meshes']),'original_materials':len(base['original_materials']),
   'original_images':len(base['images']),'all_actions':len(base['actions']),'all_object_and_attachment_states':True,
   'rigs':len(base['rigs']),'sampled_motion_phases':len(base_motion)},
 'scope':'Two private OBJECT slots; only native worn-steel tone ramp RGB altered. Original albedo/normal/wear, metal/roughness, team colors and all model/action data unchanged.',
 'status':'PROPOSED; author review pending; no export/install'}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
(H/'saved_checks.json').write_text(json.dumps({'source_sha256':case['source_sha256'],'candidate_sha256':candidate_sha,'faults':[],
 'native_reopened':True,'protected_source_unchanged':True,'preserved':receipt['preserved'],
 'native_slot_graphs_verified':True,'ramp_aware_fingerprints':True,
 'limits':'Material-only preservation check and 11 native pose samples; not a new anatomy/contact or full-action approval. Previous R106 motion evidence preserved.'},indent=2)+'\n',encoding='utf8')
print('## R107 native helmet candidate saved/reopened; two tone-only shader changes',flush=True)
