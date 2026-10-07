"""Reversible cloth-only texture layers on the protected R15 material bank."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import selection
source,maps,out=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='51906e32868e06c847045e05319c804ad5c790efc860743a3caeaaba5f6c0261'
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
receipt=json.loads((maps/'repair_receipt.json').read_text())
bank=json.loads(scene['r12_bank']);scene['r16_rollback_bank']=scene['r12_bank']
targets={bank['copies'][key] for key in ('Hospitaller R11 | rider body','Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape')}
derived={};images={};mask_images={}


def packed(name,data,colorspace):
    assert data.shape==(4096,4096,4) and np.isfinite(data).all()
    image=bpy.data.images.new(name,4096,4096,alpha=True,float_buffer=True)
    image.colorspace_settings.name=colorspace
    image.pixels.foreach_set(data.ravel());image.pack();image.use_fake_user=True
    return image


for entry in receipt['images']:
    data=np.load(maps/entry['file'])
    assert hashlib.sha256(data.tobytes()).hexdigest()==entry['pixel_sha256']
    images[entry['role']]=packed('R16 clean '+entry['role']+' | derived cloth',data,entry['colorspace'])
    mask=np.load(maps/entry['mask']);rgba=np.ones((4096,4096,4),np.float32);rgba[:,:,:3]=mask[:,:,None]
    mask_images[entry['role']]=packed('R16 repair mask | '+entry['role'],rgba,'Non-Color')


def layer(mat,role,cloth):
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    original=nodes['Image Texture' if role=='diffuse' else 'Image Texture.001']
    destinations=[l.to_socket for l in original.outputs['Color'].links]
    assert destinations and original.inputs['Vector'].is_linked
    vector=original.inputs['Vector'].links[0].from_socket
    clean=nodes.new('ShaderNodeTexImage');clean.name='R16 clean '+role;clean.image=images[role]
    mask=nodes.new('ShaderNodeTexImage');mask.name='R16 mask '+role;mask.image=mask_images[role]
    for texture in (clean,mask):
        texture.extension=original.extension;texture.interpolation=original.interpolation
        links.new(vector,texture.inputs['Vector'])
    factor=nodes.new('ShaderNodeMath');factor.name='R16 cloth-only '+role;factor.operation='MULTIPLY'
    links.new(cloth,factor.inputs[0]);links.new(mask.outputs['Color'],factor.inputs[1])
    mix=nodes.new('ShaderNodeMixRGB');mix.name='R16 reversible '+role;mix.blend_type='MIX'
    links.new(factor.outputs[0],mix.inputs[0]);links.new(original.outputs['Color'],mix.inputs[1])
    links.new(clean.outputs['Color'],mix.inputs[2])
    for destination in destinations:
        links.new(mix.outputs[0],destination)
    return len(destinations)


for key,slots in bank['patterns'].items():
    for obj,materials in slots.items():
        if obj not in targets:
            continue
        for index,name in list(materials.items()):
            assert name not in derived
            original=bpy.data.materials[name];mat=original.copy();mat.name='R16 clean cloth | '+key+' | '+obj.split('|')[-1].strip()
            mat.use_fake_user=True
            nodes=mat.node_tree.nodes
            if obj==bank['copies']['Hospitaller R11 | rider body']:
                cloth=nodes['R14 exclude actual glove regions'].outputs[0]
            else:
                cloth=next(n.outputs['Color'] for n in nodes if n.type=='TEX_IMAGE' and n.image and 'cloth UV mask candidate' in n.image.name)
            counts={role:layer(mat,role,cloth) for role in ('diffuse','normal')}
            mat['r16_original_material']=name
            derived[name]=dict(material=mat.name,rewired_destinations=counts)
            materials[index]=mat.name
assert len(derived)==27
scene['r12_bank']=json.dumps(bank)
scene['r16_cleanup']=json.dumps(dict(repair_receipt_sha256=sha(maps/'repair_receipt.json'),materials=derived))
selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
candidate=out/'crusader_clean_cloth_r16.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
report=dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),repair_receipt_sha256=sha(maps/'repair_receipt.json'),
            derived_materials=derived,geometry_pose_uv_team_masks='unchanged; fresh-open verification required',installed=False)
(out/'build_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
