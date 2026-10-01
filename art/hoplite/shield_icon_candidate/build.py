"""Paint-only Chi-Rho variant; no UV, geometry, attachment or motion edits."""
import sys,json,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'gear'),str(HERE.parent/'actions')]
import beard_variant
MATERIAL='Hoplite_Shield_Chi_Rho_Paint'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def shield_digest(o):
 rows=[list(map(list,o.matrix_world)),[list(v.co) for v in o.data.vertices],[(list(p.vertices),p.material_index) for p in o.data.polygons],[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],[[list(d.uv) for d in u.data] for u in o.data.uv_layers],[(m.name,m.type) for m in o.modifiers]]
 return hashlib.sha256(json.dumps(rows).encode()).hexdigest()
c=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8'));assert sha(bpy.data.filepath)==c['base_sha256'] and sha(c['icon'])==c['icon_sha256']
obj=bpy.data.objects[c['target']['object']];slot=obj.material_slots[0];assert slot.material.name=='team_colour'
faces=[p for p in obj.data.polygons if p.material_index==0];assert len(faces)==384 and len({v for p in faces for v in p.vertices})==432
protected=[o for o in bpy.data.objects if o!=obj];digest=beard_variant.protected_digest(protected);mesh=shield_digest(obj)
old=slot.material;mat=old.copy();mat.name=MATERIAL;slot.material=mat
nt=mat.node_tree;bsdf=nt.nodes.get('Principled BSDF');src=bsdf.inputs['Base Color'].links[0].from_socket
mask=bpy.data.images.load(str(HERE/'chi_rho_paint_mask.png'),check_existing=True);mask.name='Hoplite_Chi_Rho_Paint_Mask';mask.colorspace_settings.name='Non-Color';mask.pack()
uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap'
tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Chi_Rho_Mask';tex.image=mask;tex.extension='CLIP';nt.links.new(uv.outputs['UV'],tex.inputs['Vector'])
mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='Chi_Rho_Pale_Paint';mix.inputs['Color2'].default_value=c['ivory_linear'];nt.links.new(tex.outputs['Color'],mix.inputs[0]);nt.links.new(src,mix.inputs['Color1']);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color'])
obj['hoplite_chi_rho']=1.;obj['shield_pattern']='chi_rho'
assert beard_variant.protected_digest(protected)==digest and shield_digest(obj)==mesh
candidate=HERE/'hoplite_chi_rho.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
parent=json.loads((Path(c['base']).parent/'manifest.json').read_text(encoding='utf-8'))
m={'object':beard_variant.OBJECT,'variant':'black_beard','source':c['base'],'source_sha256':c['base_sha256'],'candidate':str(candidate),'candidate_sha256':sha(candidate),'protected_object_sha256':digest,'shield_geometry_uv_sha256':mesh,'slot':{'object':obj.name,'index':0,'before':old.name,'after':mat.name,'faces':384,'vertices':432},'icon_sha256':c['icon_sha256'],'paint_mask_sha256':sha(HERE/'chi_rho_paint_mask.png'),'actions':parent['actions'],'status':'Chi-Rho paint variant pending author review; original plain shield remains immutable'}
(HERE/'manifest.json').write_bytes(json.dumps(m,indent=2).encode());print('## Chi-Rho saved; 384 paint faces; geometry/UV/rig exact',flush=True)
