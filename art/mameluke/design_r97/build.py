"""Material-only correction: original leather straps; armor-colored medallion with gold rim."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,preservation,palettes
S=json.loads((H.parent/'design_r96/scene_receipt_v2.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
before=preservation.snapshot();registry=json.loads(json.dumps(S['registry']));changes=[]

def add(m,typ,name):
    n=m.node_tree.nodes.new(typ);n.name='R97 '+name;n.label=n.name;return n
def math(m,op,a,b=0):
    n=add(m,'ShaderNodeMath',op);n.operation=op
    for s,v in zip(n.inputs,(a,b)):
        if isinstance(v,(int,float)):s.default_value=v
        else:m.node_tree.links.new(v,s)
    return n.outputs[0]
def blend(m,a,b,f,name):
    n=add(m,'ShaderNodeMixRGB',name)
    for s,v in zip(n.inputs,(f,a,b)):
        if isinstance(v,(int,float)):s.default_value=v
        else:m.node_tree.links.new(v,s)
    return n.outputs[0]
def rect(m,u,v,b):
    x0,x1,y0,y1=b
    return math(m,'MULTIPLY',math(m,'MULTIPLY',math(m,'GREATER_THAN',u,x0),math(m,'LESS_THAN',u,x1)),
        math(m,'MULTIPLY',math(m,'GREATER_THAN',v,y0),math(m,'LESS_THAN',v,y1)))

for key,entry in registry.items():
    row=next(r for r in entry['bindings'] if r['object']==fit.TORSO)
    old=bpy.data.materials[row['material']];m=old.copy();m.name=old.name.replace('R96','R97');m.use_fake_user=True
    nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    uv=add(m,'ShaderNodeTexCoord','source UV');xy=add(m,'ShaderNodeSeparateXYZ','source UV axes');nt.links.new(uv.outputs['UV'],xy.inputs[0])
    u,v=xy.outputs['X'],xy.outputs['Y']
    # The two engraved shoulder/belt straps are the original isolated narrow
    # atlas islands. Restore original leather texels; retain real metal fittings.
    band=math(m,'MAXIMUM',rect(m,u,v,(.012,.066,.10,.59)),rect(m,u,v,(.921,.98,.02,.54)))
    metal=nt.nodes['R95 metal region, not reflectance opacity'].outputs['Result']
    leather=math(m,'MULTIPLY',band,math(m,'SUBTRACT',1.,metal))
    raw=nt.nodes['Image Texture'].outputs['Color']
    color=blend(m,bs.inputs['Base Color'].links[0].from_socket,raw,leather,'original engraved leather straps')
    medallion=rect(m,u,v,(.055,.255,.205,.4))
    plate=nt.nodes['R89 Metal palette'].outputs[0]
    color=blend(m,color,plate,math(m,'MULTIPLY',medallion,metal),'medallion center follows armor finish')
    # Circle measured on the original atlas (no new raster mask or UV edit).
    # Outer relief rim retains its normal map; center engraving remains the
    # selected plate color. The author explicitly asks gold on this centerpiece,
    # including armor variants whose other edging is silver.
    cx,cy=.160,.304
    dx=math(m,'SUBTRACT',u,cx);dy=math(m,'SUBTRACT',v,cy)
    radius=math(m,'SQRT',math(m,'ADD',math(m,'MULTIPLY',dx,dx),math(m,'MULTIPLY',dy,dy)))
    rim=math(m,'MULTIPLY',math(m,'GREATER_THAN',radius,.074),math(m,'LESS_THAN',radius,.091))
    rim=math(m,'MULTIPLY',math(m,'MULTIPLY',rim,medallion),metal)
    color=blend(m,color,nt.nodes['R96 actual lamellar body trim'].outputs[0],rim,'gold chest rim in every finish')
    nt.links.new(color,bs.inputs['Base Color'])
    for field,rawnode in [('Metallic','Image Texture.001'),('Roughness','Image Texture.002')]:
        oldsocket=bs.inputs[field].links[0].from_socket
        out=blend(m,oldsocket,nt.nodes[rawnode].outputs['Color'],leather,'original leather '+field.lower())
        nt.links.new(out,bs.inputs[field])
    # Keep source relief linked identically, all non-body bindings identical.
    assert bs.inputs['Normal'].links[0].from_node.name=='Normal Map'
    row['material']=m.name
    entry['material_signatures']={r['material']:fit.g.material(bpy.data.materials[r['material']]) for r in entry['bindings']}
    changes.append(dict(key=key,source_material=old.name,material=m.name,leather_uv_boxes=[[.012,.066,.10,.59],[.921,.98,.02,.54]],
        leather_color_metallic_roughness='Original packed source albedo/metallic/roughness; actual metal fittings excluded.',
        medallion_uv_box=[.055,.255,.205,.4],medallion_center_uv=[cx,cy],gold_rim_radius_uv=[.074,.091],
        center_color='Existing selected actual lamellar plate finish',rim_color='Existing actual lamellar gold ramp, also on silver-edge outfits'))
    print('## R97 scoped leather and chest correction',key,flush=True)
assert len(changes)==10
palettes.apply(registry,S['default'])
expected=json.loads(json.dumps(before))
row=next(r for r in registry[S['default']]['bindings'] if r['object']==fit.TORSO)
expected['states'][row['object']]['materials'][row['slot']]=['OBJECT',row['material']]
def verify():
    after=preservation.snapshot()
    assert len(after['materials'])==len(before['materials'])+10
    for n,v in before['materials'].items():assert after['materials'][n]==v,('Original material changed',n)
    after['materials']=before['materials'];assert after==expected,'Unscoped mesh/UV/skin/pose/attachment/texture/action change'
    for k,e in registry.items():
        for n,v in e['material_signatures'].items():assert fit.g.material(bpy.data.materials[n])==v
        for r0,r1 in zip(S['registry'][k]['bindings'],e['bindings']):
            if r1['object']!=fit.TORSO:assert r0==r1
    return True
verify()
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r97');out.mkdir(parents=True,exist_ok=True)
dest=out/'Mameluke_R97_Leather_Straps_Armor_Center_Gold_Rim.blend';assert not dest.exists()
bpy.context.scene['Mameluke_R97_registry']=json.dumps(registry)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();verify()
assert fit.g.sha(S['scene'])==S['scene_sha256']
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(dest),scene_sha256=fit.g.sha(dest),source_scene=S['scene'],source_sha256=S['scene_sha256'],
    registry=registry,default=S['default'],changes=changes,author_request='The belts on the scale mail should remain leather, the centerpiece on the chest should have gold trim with the same armor color',
    preserved=dict(meshes=len(before['geometry']),objects=len(before['states']),rest_rigs=len(before['rest']),actions=len(before['actions']),original_materials=len(before['materials']),packed_images=len(before['packed_images'])),
    geometry_uv_skin_pose_actions_head_neck_shield_horse_team_cloth_original_materials_images_exact=True,
    saved_and_reopened=True,author_review='pending',installed=False),indent=2))
print('## R97 saved and reopened; ten body materials only, all protected source data exact',flush=True)
