from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
def portable_image_path(n):
 if n.type!='TEX_IMAGE' or not n.image:return None
 if n.image.filepath.startswith('//'):return n.image.filepath
 p=Path(n.image.filepath)
 if p.is_absolute():
  try:return p.relative_to(R).as_posix()
  except ValueError:return p.name
 return n.image.filepath
rec=json.loads((R/'art/cataphract/review/helmet_seat_r87/scene_receipt.json').read_text(encoding='utf-8'));result={}
for key,ref in rec['variants'].items():
 p=R/ref['scene'];assert c.sha(p)==ref['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));rows=[]
 for name in ['Cataphract_Helmet','Cataphract_Varangian_Torso_R1','Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_Boots']:
  o=bpy.data.objects.get(name)
  if not o:continue
  mats=[]
  for m in o.data.materials:
   if not m:continue
   nodes=[]
   for n in m.node_tree.nodes:
    nodes.append({'name':n.name,'type':n.type,'image':portable_image_path(n),'inputs':{i.name:list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value for i in n.inputs if hasattr(i,'default_value') and i.type in ['VALUE','RGBA','VECTOR']},'links':[(l.from_node.name,l.from_socket.name,l.to_socket.name) for i in n.inputs for l in i.links]})
   mats.append({'name':m.name,'nodes':nodes,'faces':sum(f.material_index==list(o.data.materials).index(m) for f in o.data.polygons)})
  rows.append({'object':name,'materials':mats})
 result[key]=rows
(H/'material_inventory.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('## MATERIAL INVENTORY SAVED',flush=True)
