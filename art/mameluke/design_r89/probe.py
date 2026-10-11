from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r88'));import guard as g
I=json.loads((H/'intake.json').read_text());assert g.sha(I['source_scene'])==I['source_sha256']
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);bpy.context.scene.frame_set(1)
objects=['Mameluke_R88_Cataphract_R83_Full_Original_Torso','Mameluke_R88_Cataphract_R83_Full_Original_boots','Mameluke_Lower_Helmet_R14','Mameluke_Seljuk_Eagle_Shield_R28','Cataphract_R6_Front_Quarter_Armor','Cataphract_R10_Hind_Leather_Hem','Mameluke_Sabre_Roll_Corrected_R10','Mameluke_R38_Matching_Sabre_Scabbard']
rows={}
for name in objects:
 o=bpy.data.objects[name];ms=[]
 for sl in o.material_slots:
  m=sl.material;nodes=[]
  for n in m.node_tree.nodes:
   nodes.append(dict(name=n.name,type=n.type,image=n.image.name if n.type=='TEX_IMAGE' and n.image else None,inputs=[dict(name=s.name,value=g.value(getattr(s,'default_value',None)),source=[(l.from_node.name,l.from_socket.name) for l in s.links]) for s in n.inputs]))
  ms.append(dict(name=m.name,nodes=nodes))
 rows[name]=dict(materials=ms,attributes=[a.name for a in o.data.attributes],world=[list(v) for v in o.matrix_world],bounds=[list(v) for v in o.bound_box])
(H/'probe.json').write_text(json.dumps(rows,indent=2));print('## R89 material regions inspected',len(rows),flush=True)
