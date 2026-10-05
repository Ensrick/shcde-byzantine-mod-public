"""Measure complete equipped prop clearance against the fixed review ground."""
import bpy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);rows=[]
for i in range(81):
 f=1+i*.5;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();heights={}
 for n in ('Vanguard_Sword','Vanguard_Kite_Shield'):
  co,_=h.c.ac.world_mesh(bpy.data.objects[n]);heights[n]=float(co[:,2].min())
 rows.append(dict(frame=f,min_world_z=heights))
report=dict(sha256=m['sha256'],samples=81,minimums={n:min(r['min_world_z'][n] for r in rows) for n in heights},rows=rows,scope='Equipped prop vertices versus z=0 review floor, not physical contact dynamics.')
(HERE/'ground_clearance.json').write_text(json.dumps(report,indent=2)+'\n');print('## Prop ground clearance',report['minimums'],flush=True)
assert min(report['minimums'].values())>=-.005,report['minimums']
