"""Transfer actual lamellar finish response to frozen fitted scale, material-only."""
from pathlib import Path
import bpy,json,sys,hashlib
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,preservation,palettes
S=json.loads((H.parent/'design_r95/scene_receipt.json').read_text())
A=json.loads((H/'lamellar_source_audit.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
before=preservation.snapshot();original_images={hashlib.sha256(bytes(im.packed_file.data)).hexdigest():im for im in bpy.data.images if im.packed_file}
registry=json.loads(json.dumps(S['registry']));changes=[];imports=[]

def add(m,kind,name):
    n=m.node_tree.nodes.new(kind);n.name='R96 '+name;n.label=n.name;return n
def math(m,op,a,b):
    n=add(m,'ShaderNodeMath',op);n.operation=op
    for s,v in zip(n.inputs,(a,b)):
        if isinstance(v,(int,float)):s.default_value=v
        else:m.node_tree.links.new(v,s)
    return n.outputs[0]
def blend(m,original,chosen,mask,label):
    n=add(m,'ShaderNodeMixRGB',label);nt=m.node_tree
    for socket,value in [(n.inputs[0],mask),(n.inputs[1],original),(n.inputs[2],chosen)]:
        if isinstance(value,(int,float)):socket.default_value=value
        else:nt.links.new(value,socket)
    return n.outputs[0]
def scalar_blend(m,original,chosen,mask):
    return math(m,'ADD',original,math(m,'MULTIPLY',mask,math(m,'SUBTRACT',chosen,original)))
def node_row(material,name):return next(n for n in material['nodes'] if n['name']==name)
def socket_value(material,name,index):return node_row(material,name)['inputs'][index]['value']
def rect(m,u,v,x0,x1,y0,y1):
    out=math(m,'MULTIPLY',math(m,'GREATER_THAN',u,x0),math(m,'LESS_THAN',u,x1))
    return math(m,'MULTIPLY',out,math(m,'MULTIPLY',math(m,'GREATER_THAN',v,y0),math(m,'LESS_THAN',v,y1)))
def trim_region(m,role,metal):
    uv=add(m,'ShaderNodeTexCoord','original scale UV');xy=add(m,'ShaderNodeSeparateXYZ','scale UV regions')
    m.node_tree.links.new(uv.outputs['UV'],xy.inputs[0]);u,v=xy.outputs['X'],xy.outputs['Y']
    if role=='body':
        # Actual original atlas islands: chest medallion and shoulder caps;
        # metallic selection excludes surrounding cloth. Engraved shoulder
        # bands use their own isolated long UV strips, as lamellar bindings do.
        boxes=[(.055,.255,.205,.4),(.355,.595,.195,.385),(.06,.89,.94,1.),(.725,.865,.755,.94)]
        mask=0.
        for box in boxes:mask=math(m,'MAXIMUM',mask,rect(m,u,v,*box))
        mask=math(m,'MULTIPLY',mask,metal)
        for box in [(.012,.066,.10,.59),(.921,.98,.02,.54)]:mask=math(m,'MAXIMUM',mask,rect(m,u,v,*box))
        return mask
    if role=='boots':return math(m,'MULTIPLY',math(m,'GREATER_THAN',u,.4),metal)
    return 0.

for key,entry in registry.items():
    actual=next(r for r in A['sources'] if r['key']==key)
    assert fit.g.sha(actual['scene'])==actual['sha256']
    body=actual['materials']['Mameluke_Dark_Metal_Lamellar_R8']
    horse=actual['materials']['Cataphract_R6_Front_Quarter_Armor']
    edging=actual['materials']['Cataphract_R10_Hind_Leather_Hem']
    low=socket_value(body,'Original_Plate_Detail_Helmet_Dark_Metal_R8',1)
    high=socket_value(body,'Original_Plate_Detail_Helmet_Dark_Metal_R8',2)
    body_map=node_row(body,'Map Range')
    body_trim=node_row(body,'Warm aged gold trim R15')
    body_trim_map=node_row(body,'Map Range.001')
    hb=next(n for n in horse['nodes'] if n['name']=='Principled BSDF')
    metal_value=next(s['value'] for s in hb['inputs'] if s['name']=='Metallic')
    rough_value=next(s['value'] for s in hb['inputs'] if s['name']=='Roughness')
    # Import exact approved helmet, shield and kit shaders. Their original
    # attributes and UVs still exist on the frozen current gear.
    direct={r['object']:actual['visible_bindings'][r['object']][r['slot']] for r in entry['bindings']
        if 'R88_Metal_Only_Original_Leather' not in bpy.data.materials[r['material']].node_tree.nodes}
    wanted=list(dict.fromkeys(direct.values()));base_images={im.as_pointer() for im in bpy.data.images}
    with bpy.data.libraries.load(actual['scene'],link=False) as (src,dst):dst.materials=list(wanted)
    loaded=dict(zip(wanted,dst.materials));assert all(loaded.values())
    for im in list(bpy.data.images):
        if im.as_pointer() in base_images or not im.packed_file:continue
        digest=hashlib.sha256(bytes(im.packed_file.data)).hexdigest()
        if digest in original_images:im.user_remap(original_images[digest]);bpy.data.images.remove(im)
        else:original_images[digest]=im
    for name,m in loaded.items():
        m.name='Mameluke_R96_actual_'+key+'_'+name;m.use_fake_user=True
        imports.append(dict(key=key,source_scene=actual['scene'],source_material=name,material=m.name,signature=fit.g.material(m)))
    derived={}
    for row in entry['bindings']:
        old=bpy.data.materials[row['material']]
        if 'R88_Metal_Only_Original_Leather' not in old.node_tree.nodes:
            row['material']=loaded[direct[row['object']]].name;continue
        if old.name not in derived:
            m=old.copy();m.name=old.name.replace('R95','R96');m.use_fake_user=True;nt=m.node_tree
            bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
            role='body' if 'Torso' in row['object'] else 'boots' if 'boots' in row['object'] else 'horse'
            raw=nt.nodes['Image Texture'].outputs['Color'];metal=nt.nodes['R95 metal region, not reflectance opacity'].outputs['Result']
            palette=nt.nodes['R89 Metal palette'];palette.inputs[1].default_value=low;palette.inputs[2].default_value=high
            level=nt.nodes['R89 Metal wear range']
            if role=='horse':
                nt.links.new(nt.nodes['R89 Metal original wear'].outputs[0],palette.inputs[0])
            else:
                for n in ['From Min','From Max','To Min','To Max']:
                    level.inputs[n].default_value=next(s['value'] for s in body_map['inputs'] if s['name']==n)
            base=blend(m,raw,palette.outputs[0],metal,'exact lamellar finish on scale metal')
            trim=trim_region(m,role,metal)
            trim_palette=add(m,'ShaderNodeMixRGB','actual lamellar body trim')
            trim_palette.inputs[1].default_value=body_trim['inputs'][1]['value'];trim_palette.inputs[2].default_value=body_trim['inputs'][2]['value']
            bw=add(m,'ShaderNodeRGBToBW','original ornament wear');nt.links.new(raw,bw.inputs[0])
            tr=add(m,'ShaderNodeMapRange','actual lamellar trim wear range');tr.clamp=True
            for n in ['From Min','From Max','To Min','To Max']:
                tr.inputs[n].default_value=next(s['value'] for s in body_trim_map['inputs'] if s['name']==n)
            nt.links.new(bw.outputs[0],tr.inputs['Value']);nt.links.new(tr.outputs[0],trim_palette.inputs[0])
            nt.links.new(blend(m,base,trim_palette.outputs[0],trim,'actual trim over original ornament regions'),bs.inputs['Base Color'])
            selected=math(m,'MAXIMUM',metal,trim)
            approved_roughness=rough_value
            if role!='horse':
                source_noise=node_row(body,'Dark_Metal_Roughness_Grain_R8')
                noise=add(m,'ShaderNodeTexNoise','actual lamellar metal roughness grain')
                for field,value in source_noise['settings'].items():setattr(noise,field,value)
                for socket in source_noise['inputs']:noise.inputs[socket['index']].default_value=socket['value']
                amplitude=socket_value(body,'Math.035',1);floor=socket_value(body,'Math.036',0)
                plate_roughness=math(m,'ADD',floor,math(m,'MULTIPLY',noise.outputs['Fac'],amplitude))
                trim_roughness=socket_value(body,'Math.075',0)
                approved_roughness=scalar_blend(m,plate_roughness,trim_roughness,trim)
            for field,val in [('Metallic',metal_value),('Roughness',approved_roughness),('Coat Weight',0.)]:
                source=bs.inputs[field].links[0].from_socket if bs.inputs[field].is_linked else float(bs.inputs[field].default_value)
                value=scalar_blend(m,source,val,selected);nt.links.new(value,bs.inputs[field])
            # Relief normal and source images stay exact. We deliberately match
            # the approved metal response instead of retaining rejected donor PBR.
            derived[old.name]=m.name
            changes.append(dict(key=key,material=m.name,role=role,source_material=old.name,
                actual_lamellar_scene=actual['scene'],actual_lamellar_sha256=actual['sha256'],
                plate_palette=[low,high],body_wear_range=body_map['inputs'][1:5],body_trim_palette=[body_trim['inputs'][1]['value'],body_trim['inputs'][2]['value']],
                metallic=metal_value,roughness=rough_value if role=='horse' else dict(plate_floor=floor,plate_amplitude=amplitude,trim=trim_roughness,source_noise=source_noise),coat=0.,original_normal_link_unchanged=True))
        row['material']=derived[old.name]
    entry['material_signatures']={r['material']:fit.g.material(bpy.data.materials[r['material']]) for r in entry['bindings']}
    print('## R96 actual lamellar transfer built',key,flush=True)
assert len(changes)==50
palettes.apply(registry,S['default'])
expected=json.loads(json.dumps(before))
for r in registry[S['default']]['bindings']:
    if bpy.data.objects[r['object']].type=='MESH':expected['states'][r['object']]['materials'][r['slot']]=['OBJECT',r['material']]
def verify():
    after=preservation.snapshot()
    for n,v in before['materials'].items():assert after['materials'][n]==v,('Original shader changed',n)
    for n,v in before['packed_images'].items():assert after['packed_images'][n]==v,('Original packed source changed',n)
    after['materials']=before['materials'];after['packed_images']=before['packed_images']
    assert after==expected,'Unscoped geometry, pose, grip, head/neck, motion or attachment change'
    for entry in registry.values():
        for n,v in entry['material_signatures'].items():assert fit.g.material(bpy.data.materials[n])==v
    return True
verify()
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r96');out.mkdir(parents=True,exist_ok=True)
dest=out/'Mameluke_R96_Actual_Lamellar_Finishes_On_Scale.blend';assert not dest.exists()
bpy.context.scene['Mameluke_R96_registry']=json.dumps(registry)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();verify()
assert fit.g.sha(S['scene'])==S['scene_sha256']
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(dest),scene_sha256=fit.g.sha(dest),source_scene=S['scene'],source_sha256=S['scene_sha256'],
    registry=registry,default=S['default'],changes=changes,actual_imported_materials=imports,protected=S['preserved'],
    original_geometry_poses_grips_head_neck_actions_textures_shield_mount_exact=True,saved_and_reopened=True,
    author_review='pending',installed=False),indent=2))
print('## R96 exact lamellar-reference transfer saved/reopened with all protected model data unchanged',flush=True)
