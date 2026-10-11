"""Actual saved shader links and source-metal image coverage, never edited texels."""
from pathlib import Path
import bpy, json, sys, numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r93'))
import fit
S=json.loads((H/'scene_receipt.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene'])
maps={};checked=[]
def links(nt,without):
    return sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
                  for l in nt.links if l.from_node.name not in without and l.to_node.name not in without)
for change in S['material_correction']['materials']:
    old=bpy.data.materials[change['source']];new=bpy.data.materials[change['candidate']]
    nt=new.node_tree;selection=nt.nodes['R95 metal region, not reflectance opacity']
    assert selection.data_type=='FLOAT' and selection.interpolation_type=='SMOOTHSTEP' and selection.clamp
    for name,expected in [('From Min',.08),('From Max',.28),('To Min',0.),('To Max',1.)]:
        assert abs(selection.inputs[name].default_value-expected)<1e-7
    fac=nt.nodes['R88_Metal_Only_Original_Leather'].inputs[0]
    assert fac.is_linked and fac.links[0].from_node==selection
    original=old.node_tree.nodes['R88_Metal_Only_Original_Leather'].inputs[0].links[0].from_socket
    actual=selection.inputs['Value'].links[0].from_socket
    assert actual.node.name==original.node.name and actual.identifier==original.identifier
    # Every other graph edge, especially metallic/roughness/normals, is exact.
    ignored={'R95 metal region, not reflectance opacity'}
    before=links(old.node_tree,ignored)
    removed=(original.node.name,original.identifier,'R88_Metal_Only_Original_Leather',fac.identifier)
    before.remove(removed)
    assert before==links(nt,ignored)
    im=actual.node.image
    if im.name not in maps:
        data=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(data)
        pixels=data.reshape(-1,im.channels);values=pixels[:,0].copy()
        assert im.colorspace_settings.name=='Non-Color'
        assert np.max(np.abs(pixels[:,:3]-values[:,None]))<1e-6, 'Mask is not grayscale'
        del data,pixels
        t=np.clip((values-.08)/(.28-.08),0.,1.);mask=t*t*(3-2*t)
        metal=values>=.28
        assert metal.any() and np.any(values<=.08)
        baseline_remaining=float(np.mean(1.-values[metal]))
        candidate_remaining=float(np.mean(1.-mask[metal]))
        assert baseline_remaining>.05 and candidate_remaining<1e-7
        assert np.all(mask[values<=.08]==0.)
        maps[im.name]=dict(size=list(im.size),metal_region_threshold=.28,
            image_pixels=int(len(values)),metal_pixels=int(np.sum(metal)),
            baseline_original_albedo_remaining_mean_on_metal=baseline_remaining,
            candidate_original_albedo_remaining_mean_on_metal=candidate_remaining,
            full_palette_metal_region=True,zero_and_low_metal_original_leather_preserved=True,
            baseline_requirement_met=False,candidate_shader_requirement_met=True)
        del values,mask,t
    checked.append(change['candidate'])
assert len(checked)==50
assert fit.g.sha(S['scene'])==S['scene_sha256']
p=H/'coverage_receipt.json';assert not p.exists()
p.write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],derived_materials_checked=checked,
    image_maps=maps,saved=False,
    scope='Actual full source image pixels, unweighted by UV visibility. Static graph/coverage check; not a visual approval or frame/UV-specific pixel verdict.'),indent=2))
print('## R95 actual saved graph/source-image coverage baseline RED, candidate GREEN; all50 derived links and low-metal leather protected',flush=True)
