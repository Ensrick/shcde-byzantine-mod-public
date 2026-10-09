import bpy,json,math,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes());rows=[]
for a in bank['actions']:
 if a['id'] not in ['medium','high','low']:continue
 p=R/a['candidate'];assert hashlib.sha256(p.read_bytes()).hexdigest()==a['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
 spear=next(o for o in sc.objects if not o.hide_render and o.type=='MESH' and 'Display_BR_Spear' in o.name);tips=[]
 for frame in a['source_phases']:
  sc.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update();ev=spear.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();tips.append(min((ev.matrix_world@v.co).y for v in me.vertices));ev.to_mesh_clear()
 rows.append(dict(action=a['id'],candidate_sha256=a['candidate_sha256'],furthest_forward_sample=min(range(len(tips)),key=lambda i:tips[i]),tip_forward_y_m=tips))
(O/'evidence/attack-contact.json').write_text(json.dumps(dict(schema=1,coverage='Actual saved spear tip furthest-forward sample, not damage or sound observation',actions=rows),indent=2)+'\n')
