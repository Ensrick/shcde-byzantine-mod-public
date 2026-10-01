"""Bind the helmet's unchanged brushed-steel recipe to the approved buckle."""
import sys,json,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent/'actions'),str(HERE.parent/'gear')]
import b1_common as b1,b2_common as b2,b3_common,beard_variant,helmet_metal
BUCKLE='Shared_Humanoid_Rectangular_Buckle'
MATERIAL='Hoplite_Buckle_Helmet_Matched_Steel'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mesh_digest(o):
 rows=[list(map(list,o.matrix_world)),[list(v.co) for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons],[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],[list(d.uv) for u in o.data.uv_layers for d in u.data]]
 return hashlib.sha256(json.dumps(rows).encode('utf-8')).hexdigest()
def main():
 c=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8'));base=Path(c['source'])
 assert Path(bpy.data.filepath).resolve()==base and sha(base)==c['source_sha256']
 obj=bpy.data.objects[BUCKLE];assert len(obj.data.vertices)==88 and len(obj.data.polygons)==86 and len(obj.material_slots)==1
 protected=[o for o in bpy.data.objects if o!=obj];digest=beard_variant.protected_digest(protected);mesh=mesh_digest(obj)
 spec=helmet_metal.load_preset();spec['material_name']=MATERIAL
 maps={key:sha(helmet_metal.HERE/spec['set']['folder']/file) for key,file in spec['maps'].items()}
 before=obj.material_slots[0].material.name
 mat,report=helmet_metal.build_material(spec)
 for node in mat.node_tree.nodes:
  if node.type=='TEX_IMAGE':node.image.pack()
 obj.material_slots[0].material=mat
 assert mesh_digest(obj)==mesh and beard_variant.protected_digest(protected)==digest
 candidate=HERE/'hoplite_buckle_metal.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
 old=json.loads((base.parent/'manifest.json').read_text(encoding='utf-8'))
 manifest={'object':beard_variant.OBJECT,'variant':'black_beard','source':str(base),'source_sha256':sha(base),'candidate':str(candidate),'candidate_sha256':sha(candidate),'protected_object_sha256':digest,'buckle_mesh_sha256':mesh,'slot':{'object':BUCKLE,'index':0,'faces':86,'vertices':88,'before':before,'after':MATERIAL},'material':report,'texture_sha256':maps,'helmet_preset_sha256':sha(helmet_metal.PRESET),'actions':old['actions'],'builder_sha256':sha(HERE/'build.py'),'status':'Approved waist geometry retained; buckle uses the exact helmet steel recipe. Material appearance review pending. No atlas/install.'}
 (HERE/'manifest.json').write_bytes(json.dumps(manifest,indent=2).encode('utf-8'))
 print('## Buckle slot 0: same Metal009 maps, metallic 0.9 / roughness mean 0.30 as helmet; geometry exact',flush=True)
if __name__=='__main__':main()
