"""Read actual equipped R53 blade motion; no source scene writes."""
import bpy, importlib.util, json, math
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent; UNIT=HERE.parents[1]
ROOT=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71')
sp=importlib.util.spec_from_file_location('r71_base',UNIT/'game_ready_r66/render.py')
m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
actor=m.Approved('sweep');s=actor.sen;rig=s.rig;action=actor.action
rig.animation_data.action=action
if action.slots:rig.animation_data.action_slot=action.slots[0]
mod=m.mod('r71_sweep',UNIT/'review/axe_sweep_r53/r53.py')
head,count=mod.bit_point(s)
lo,hi=action.frame_range
rows=[]
for i in range(round((hi-lo)*8)+1):
    t=lo+i/8
    bpy.context.scene.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
    p=s.rig.pose.bones['hand_r'].matrix@ s.axe_mount@head
    rows.append({'frame':t,'blade':list(p)})
data={'source':str(actor.source),'sha256':actor.source_sha,'action':action.name,
      'frame_range':[lo,hi],'fps':bpy.context.scene.render.fps,'blade_local':list(head),'selected_bit_vertices':count,'samples':rows}
(ROOT/'source_trajectory.json').write_text(json.dumps(data,indent=1)+'\n')
print('Trajectory:',action.name,lo,hi,len(rows),flush=True)
