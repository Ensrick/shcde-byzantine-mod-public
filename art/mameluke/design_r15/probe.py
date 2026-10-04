"""Inventory source material fields and export unchanged packed atlas inputs."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;m=json.loads((H.parent/'design_r14/manifest.json').read_text());p=Path(m['candidate']);assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));out={};(H/'review').mkdir(exist_ok=True)
for name in ('Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Mameluke_Lower_Helmet_R14'):
 obj=bpy.data.objects[name];rows=[]
 for si,slot in enumerate(obj.material_slots):
  mat=slot.material;nt=mat.node_tree;imgs=[]
  if nt:
   for node in nt.nodes:
    if node.type!='TEX_IMAGE' or not node.image:continue
    im=node.image;record={'node':node.name,'name':im.name,'size':list(im.size),'colorspace':im.colorspace_settings.name,'packed':bool(im.packed_file)}
    if im.packed_file and obj.name!='Mameluke_Lower_Helmet_R14' and any(s in im.name.lower() for s in ('base','albedo','metallic')):
     dest=H/'review'/('input_'+im.name.replace('/','_').replace('\\','_')+'.png');dest.write_bytes(bytes(im.packed_file.data));record['export']=str(dest)
    imgs.append(record)
  rows.append({'material':mat.name,'slot':si,'faces':sum(p.material_index==si for p in obj.data.polygons),'images':imgs,'nodes':[{'name':n.name,'type':n.type} for n in nt.nodes] if nt else []})
 out[name]=rows
(H/'probe.json').write_text(json.dumps({'source_sha256':m['candidate_sha256'],'objects':out},indent=2));print('## armor materials',json.dumps(out),flush=True)
