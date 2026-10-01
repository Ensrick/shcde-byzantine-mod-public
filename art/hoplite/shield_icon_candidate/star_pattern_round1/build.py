"""Paint-only star scene with a team-eligible darker border band."""
import sys,json,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent; HOPLITE=HERE.parents[1]
sys.path[:0]=[str(HERE),str(HOPLITE/'gear')]
import beard_variant
from decal import *
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def shield_digest(o):
    rows=[list(map(list,o.matrix_world)),[list(v.co) for v in o.data.vertices],[(list(p.vertices),p.material_index) for p in o.data.polygons],[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],[[list(d.uv) for d in u.data] for u in o.data.uv_layers],[(m.name,m.type) for m in o.modifiers]]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()
c=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8')); assert sha(c['base'])==c['base_sha256']
parent=json.loads((Path(c['base']).parent/'manifest.json').read_text(encoding='utf-8'))
selected=sys.argv[sys.argv.index('--pattern')+1] if '--pattern' in sys.argv else None
manifests=json.loads((HERE/'manifest.json').read_text(encoding='utf-8')) if selected else {}
for pattern in c['patterns']:
    if selected and pattern!=selected:continue
    bpy.ops.wm.open_mainfile(filepath=c['base']); obj=bpy.data.objects[c['target']['object']]; slot=obj.material_slots[0]; assert slot.material.name=='team_colour'
    faces=[p for p in obj.data.polygons if p.material_index==0]; assert len(faces)==384 and len({v for p in faces for v in p.vertices})==432
    protected=[o for o in bpy.data.objects if o!=obj];digest=beard_variant.protected_digest(protected);mesh=shield_digest(obj)
    old=slot.material;mat=old.copy();mat.name=MATERIAL;slot.material=mat;nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];field=bsdf.inputs['Base Color'].links[0].from_socket
    image=bpy.data.images.load(str(HERE/f'{pattern}.png'));image.name=IMAGE;image.pack();assert sha(HERE/f'{pattern}.png')==hashlib.sha256(image.packed_file.data).hexdigest()
    tone=bpy.data.images.load(str(HERE/'field_tone.png'));tone.name='Hoplite_Star_Field_Tone';tone.colorspace_settings.name='Non-Color';tone.pack()
    assert hashlib.sha256(tone.packed_file.data).hexdigest()==c['field_tone_sha256']
    uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap';tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Team_Band_Tone';tex.image=tone;tex.extension='CLIP';nt.links.new(uv.outputs['UV'],tex.inputs['Vector'])
    dark=nt.nodes.new('ShaderNodeMixRGB');dark.blend_type='MULTIPLY';dark.name='Field_Band_Shade';dark.inputs[0].default_value=1.;nt.links.new(field,dark.inputs[1]);nt.links.new(tex.outputs['Color'],dark.inputs[2]);field=dark.outputs[0]
    color,alpha=nodes(nt,image);mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='Reference_Pattern_Paint';nt.links.new(alpha,mix.inputs[0]);nt.links.new(field,mix.inputs[1]);nt.links.new(color,mix.inputs[2]);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color'])
    obj['hoplite_reference_pattern']=1.;obj['shield_pattern']=pattern
    assert beard_variant.protected_digest(protected)==digest and shield_digest(obj)==mesh
    folder=HERE/pattern;folder.mkdir(exist_ok=True)
    candidate=folder/f'hoplite_{pattern}.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    manifests[pattern]={'object':obj.name,'variant':pattern,'pattern':pattern,'source':c['base'],'source_sha256':c['base_sha256'],'candidate':str(candidate),'candidate_sha256':sha(candidate),'protected_object_sha256':digest,'shield_geometry_uv_sha256':mesh,'slot':{'object':obj.name,'index':0,'before':old.name,'after':mat.name,'faces':384,'vertices':432},'artwork_sha256':sha(HERE/f'{pattern}.png'),'vector_sha256':sha(HERE/f'{pattern}.svg'),'field_tone_sha256':sha(HERE/'field_tone.png'),'actions':parent['actions'],'status':'paint appearance pending review; earlier variants unchanged'}
    (folder/'manifest.json').write_bytes((json.dumps(manifests[pattern],indent=2)+'\n').encode('utf-8'))
(HERE/'manifest.json').write_bytes((json.dumps(manifests,indent=2)+'\n').encode('utf-8'))
print('Saved star pattern; source geometry/rig/UVs exact.',flush=True)
