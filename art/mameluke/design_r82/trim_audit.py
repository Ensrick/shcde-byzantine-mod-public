from pathlib import Path
import json
import bpy
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=S['scene']);report=[]
for n in ['Cataphract_R10_Hind_Leather_Hem','Cataphract_R10_Front_Leather_Hem','Cataphract_R15_Split_Front_Leather_Hem','Cataphract_R15_Open_Front_Seam_Leather']+S['new_display_objects']:
 o=bpy.data.objects[n];r=dict(name=n,color=list(o.color),properties={k:str(v) for k,v in o.items()},uvs=list(o.data.uv_layers.keys()),slots=[])
 for z in o.material_slots:
  m=z.material;r['slots'].append(dict(link=z.link,name=m.name,nodes=[dict(name=x.name,type=x.type,attribute=getattr(x,'attribute_name',None),image=x.image.filepath if x.type=='TEX_IMAGE' and x.image else None,inputs={p.name:list(p.default_value) if hasattr(p.default_value,'__iter__') else p.default_value for p in x.inputs if hasattr(p,'default_value') and p.name in ['Base Color','Metallic','Roughness','Color','Color1','Color2','Fac']}) for x in m.node_tree.nodes]))
 report.append(r)
(H/'trim_audit.json').write_text(json.dumps(report,indent=2));print('## trim shader source audit',[(r['name'],r['color'],[(z['name'],z['link']) for z in r['slots']]) for r in report],flush=True)
