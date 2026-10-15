from pathlib import Path
import sys,ast
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
z=read('design_r111/scale_articulated_cuff_receipt.json');bpy.ops.wm.open_mainfile(filepath=z['scene']);presets=json.loads(bpy.context.scene['Mameluke_R111_presets']);ob=bpy.data.objects[a.TORSO]
ids=read('design_r111/scale_recovery_region_probe.json')['contacted_original_vertex_ids']
text=(H.parent/'design_r100/fit_cuff.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='skin_world_matrix');env={'np':np,'bpy':bpy};exec(compile(ast.get_source_segment(text,node),'native_lbs','exec'),env);skin=env['skin_world_matrix']
report={'modifiers':[{'name':m.name,'type':m.type,'visible':m.show_viewport,'render':m.show_render,'group':getattr(m,'vertex_group',None),'target':getattr(getattr(m,'object',None),'name',None),'node':getattr(getattr(m,'node_group',None),'name',None)} for m in ob.modifiers],'material_slots':[s.material.name if s.material else None for s in ob.material_slots],'phases':[]}
for key,f in [('scale_saber_downward',1),('scale_lance_medium',91)]:
    p=presets[key];activate(p);a.frame(f);r=bpy.data.objects[a.ACTOR];wrist=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);elbow=np.array((r.matrix_world@r.pose.bones['lowerarm_r'].matrix).translation)
    points={i:(skin(ob,ob.data.vertices[i])@np.r_[ob.data.vertices[i].co[:],1])[:3] for i in ids}
    faces=[{'id':p.index,'material_slot':p.material_index,'vertices':list(p.vertices)} for p in ob.data.polygons if set(p.vertices)<=set(ids)]
    report['phases'].append({'case':key,'frame':f,'wrist_world':wrist.tolist(),'elbow_world':elbow.tolist(),'source_vertices':[{'id':i,'world':v.tolist(),'wrist_distance_m':float(np.linalg.norm(v-wrist)),'elbow_distance_m':float(np.linalg.norm(v-elbow))} for i,v in points.items()],'faces':faces})
write('scale_lining_probe.json',report);print(report,flush=True)
