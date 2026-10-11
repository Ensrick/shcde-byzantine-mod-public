"""Carry the actual lamellar's later R34 silver conversion onto scale trim."""
from pathlib import Path
import json,sys,bpy
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,preservation,palettes
S=json.loads((H/'scene_receipt.json').read_text());A=json.loads((H/'lamellar_source_audit.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
before=preservation.snapshot();registry=json.loads(json.dumps(S['registry']));changes=[]
for key,entry in registry.items():
    if not key.endswith('_silver'):continue
    actual=next(r for r in A['sources'] if r['key']==key)
    body=actual['materials']['Mameluke_Dark_Metal_Lamellar_R8']
    nodes={n['name']:n for n in body['nodes']}
    source_range=nodes['Existing metal decoration silver luminance R34']
    source_tint=nodes['Existing metal decoration silver R34']
    assert source_tint['settings']['blend_type']=='MULTIPLY'
    derived={}
    for row in entry['bindings']:
        previous=next((r for r in S['changes'] if r['key']==key and r['material']==row['material']),None)
        if previous is None or previous['role']=='horse':continue
        old=row['material']
        if old not in derived:
            m=bpy.data.materials[old].copy();m.name=old+'_EffectiveSilver';m.use_fake_user=True;nt=m.node_tree
            bw=nt.nodes.new('ShaderNodeRGBToBW');bw.name='R96 actual R34 silver original trim luminance'
            nt.links.new(nt.nodes['R96 actual lamellar body trim'].outputs[0],bw.inputs[0])
            level=nt.nodes.new('ShaderNodeMapRange');level.name='R96 actual R34 silver trim luminance range'
            for field,val in source_range['settings'].items():setattr(level,field,val)
            for field in ['From Min','From Max','To Min','To Max']:
                level.inputs[field].default_value=next(s['value'] for s in source_range['inputs'] if s['name']==field)
            nt.links.new(bw.outputs[0],level.inputs['Value'])
            mul=nt.nodes.new('ShaderNodeMixRGB');mul.name='R96 actual effective silver armor trim';mul.blend_type='MULTIPLY'
            mul.inputs[0].default_value=source_tint['inputs'][0]['value'];mul.inputs[2].default_value=source_tint['inputs'][2]['value']
            nt.links.new(level.outputs[0],mul.inputs[1])
            nt.links.new(mul.outputs[0],nt.nodes['R96 actual trim over original ornament regions'].inputs[2])
            derived[old]=m.name
            changes.append(dict(key=key,role=previous['role'],source_material=old,material=m.name,
                actual_source_scene=actual['scene'],source_range=source_range,source_tint=source_tint,
                correction='Actual downstream silver conversion on selected trim only; source plate/gold graphs intact.'))
        row['material']=derived[old]
    entry['material_signatures']={r['material']:fit.g.material(bpy.data.materials[r['material']]) for r in entry['bindings']}
    print('## R96 actual downstream silver conversion',key,flush=True)
assert len(changes)==10
palettes.apply(registry,S['default'])
def verify():
    after=preservation.snapshot()
    for name,sig in before['materials'].items():assert after['materials'][name]==sig
    after['materials']=before['materials'];assert after==before,'Silver-only candidate changed frozen model/default state'
    for key,entry in registry.items():
        if key.endswith('_gold'):assert entry==S['registry'][key],'Gold variant changed'
        for name,sig in entry['material_signatures'].items():assert fit.g.material(bpy.data.materials[name])==sig
verify()
dest=Path(S['scene']).parent/'Mameluke_R96_Actual_Lamellar_Finishes_On_Scale_v2.blend';assert not dest.exists()
bpy.context.scene['Mameluke_R96_registry']=json.dumps(registry)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();verify()
receipt=dict(S);receipt.update(scene=str(dest),scene_sha256=fit.g.sha(dest),registry=registry,
    first_transfer_scene=S['scene'],first_transfer_sha256=S['scene_sha256'],silver_conversion_changes=changes,
    gold_variant_all_material_graphs_and_bindings_identical=True,second_candidate_all_geometry_pose_grip_attachment_texture_action_state_exact=True)
(H/'scene_receipt_v2.json').write_text(json.dumps(receipt,indent=2))
print('## R96 actual effective gold/silver finishes saved/reopened with frozen anatomy and all gold variants exact',flush=True)
