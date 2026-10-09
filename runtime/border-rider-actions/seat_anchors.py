"""Read saved lower-leg hip rings, never rebuild or save the approved scenes."""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]; O=Path(__file__).resolve().parent/'evidence'
bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
result={}; checks=[]
for a in bank['actions']:
 if not a['id'].startswith(('standing_aim_','moving_aim_')) and a['id']!='bow_riding':continue
 path=R/a['candidate'];assert hashlib.sha256(path.read_bytes()).hexdigest()==a['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(path)); sc=bpy.context.scene
 obs=[o for o in sc.objects if not o.hide_render and 'Display_Warrior_Part_Leg_' in o.name];assert len(obs)==2
 sc.frame_set(int(a['source_phases'][0]));bpy.context.view_layer.update()
 def points(o):
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();v=np.array([ev.matrix_world@p.co for p in me.vertices]);ev.to_mesh_clear();return v
 selected=[]
 for o in obs:
  v=points(o);ids=np.where(v[:,2]>v[:,2].max()-.04)[0];assert len(ids)>=3;selected.append(ids)
 rows=[];arrows=[]
 for frame in a['source_phases']:
  sc.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update()
  p=np.mean(np.vstack([points(o)[ids] for o,ids in zip(obs,selected)]),axis=0)
  rows.append([round(float(x),9) for x in p])
  arrows.append(any(not o.hide_render and 'Shooting_Arrow' in o.name and o.name.startswith('BR_R89_Display_') for o in sc.objects))
 result[a['id']]=rows;checks.append(dict(action=a['id'],candidate_sha256=a['candidate_sha256'],selected_vertices=[len(ids) for ids in selected],visible_arrow_samples=[i for i,x in enumerate(arrows) if x]))
O.mkdir(parents=True,exist_ok=True)
(O/'seat-anchors.json').write_text(json.dumps(dict(schema=1,anchors=result,checks=checks,coverage='Saved visible leg hip rings at every exported shot phase; translation only, not a resimulation'),indent=2)+'\n')
