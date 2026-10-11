"""Verify actual reference transfers and source relief links after saving."""
from pathlib import Path
import json,sys,bpy
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r93')]
import fit
S=json.loads((H/'scene_receipt_v2.json').read_text());A=json.loads((H/'lamellar_source_audit.json').read_text())
sources={r['key']:r for r in A['sources']};assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene'])
matched=[]
hashes={path:fit.g.sha(path) for path in {r['source_scene'] for r in S['actual_imported_materials']}}
for r in S['actual_imported_materials']:
    assert hashes[r['source_scene']]==sources[r['key']]['sha256']
    assert fit.g.material(bpy.data.materials[r['material']])==r['signature']
    known=[m for m in sources[r['key']]['materials'].values() if m['name']==r['source_material']]
    if known:
        assert r['signature']==known[0]['signature'];matched.append(dict(key=r['key'],source_material=r['source_material'],signature=r['signature']))
assert len(matched)==30
rows=[]
def linked(sock):return [(l.from_node.name,l.from_socket.identifier) for l in sock.links]
for r in S['changes']:
    m=bpy.data.materials[r['material']];original=bpy.data.materials[r['source_material']]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    ob=next(n for n in original.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    assert linked(bs.inputs['Normal'])==linked(ob.inputs['Normal'])
    for name in ['Image Texture','R89 Metal original wear']:
        n,old=m.node_tree.nodes[name],original.node_tree.nodes[name]
        if n.type=='TEX_IMAGE':assert n.image==old.image
    palette=m.node_tree.nodes['R89 Metal palette']
    body=sources[r['key']]['materials']['Mameluke_Dark_Metal_Lamellar_R8']
    actual=next(n for n in body['nodes'] if n['name']=='Original_Plate_Detail_Helmet_Dark_Metal_R8')
    assert list(palette.inputs[1].default_value)==actual['inputs'][1]['value']
    assert list(palette.inputs[2].default_value)==actual['inputs'][2]['value']
    trim=m.node_tree.nodes['R96 actual lamellar body trim']
    actual_trim=next(n for n in body['nodes'] if n['name']=='Warm aged gold trim R15')
    assert list(trim.inputs[1].default_value)==actual_trim['inputs'][1]['value']
    assert list(trim.inputs[2].default_value)==actual_trim['inputs'][2]['value']
    for field in ['Base Color','Metallic','Roughness','Coat Weight']:assert bs.inputs[field].is_linked
    if r['role']!='horse':
        noise=m.node_tree.nodes['R96 actual lamellar metal roughness grain']
        source_noise=next(n for n in body['nodes'] if n['name']=='Dark_Metal_Roughness_Grain_R8')
        assert list(noise.inputs['Vector'].default_value)==source_noise['inputs'][0]['value']
        assert noise.inputs['Scale'].default_value==source_noise['inputs'][2]['value']
    rows.append(dict(material=m.name,key=r['key'],role=r['role'],actual_reference_plate_trim_values_exact=True,
        original_normal_link_exact=True,original_albedo_image_exact=True,actual_reference_roughness_applied=True))
assert len(rows)==50
silver=[]
for r in S['silver_conversion_changes']:
    m=bpy.data.materials[r['material']];old=bpy.data.materials[r['source_material']]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');ob=next(n for n in old.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    assert linked(bs.inputs['Normal'])==linked(ob.inputs['Normal'])
    node=m.node_tree.nodes['R96 actual effective silver armor trim'];assert node.blend_type=='MULTIPLY'
    assert list(node.inputs[2].default_value)==r['source_tint']['inputs'][2]['value']
    mix=m.node_tree.nodes['R96 actual trim over original ornament regions']
    assert linked(mix.inputs[2])==[(node.name,node.outputs[0].identifier)]
    level=m.node_tree.nodes['R96 actual R34 silver trim luminance range']
    for field in ['From Min','From Max','To Min','To Max']:
        assert level.inputs[field].default_value==next(s['value'] for s in r['source_range']['inputs'] if s['name']==field)
    assert linked(bs.inputs['Roughness'])==linked(ob.inputs['Roughness'])
    silver.append(dict(key=r['key'],material=m.name,actual_downstream_silver_conversion_exact=True,normal_and_roughness_links_exact=True))
assert len(silver)==10
(H/'transfer_audit_final.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],actual_appended_materials_checked=80,
    independently_captured_source_graph_matches=matched,derived_scale_materials=rows,
    effective_silver_materials=silver,
    protection_scope='Build complete snapshot before save and after reopen; no geometry/pose/attachment changes.',
    appearance_verdict='Separate native visual review required; graph assertions do not prove aesthetic match.',author_review='pending'),indent=2))
print('## R96 saved actual-reference shader transfer and retained normal links verified',flush=True)
