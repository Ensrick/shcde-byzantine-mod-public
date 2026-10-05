"""Bounded native blade/case seating audit, no mesh edits or scene saves."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r41'));import common as c
m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['variants'][0]['candidate'])
sword=bpy.data.objects[c.SWORD];case=bpy.data.objects[c.CASE];tree=c.gk.world_bvh(case);world=case.matrix_world.copy();trials=[]
for x in (-.028,-.024,-.020,-.016,-.012,-.008,0):
 for z in (0,.002,-.002,.004,-.004,.006,-.006):
  sword.matrix_world=world@Matrix.Translation(Vector((x,0,z)));bpy.context.view_layer.update()
  pairs=c.gk.world_bvh(sword).overlap(tree)
  co,tri=c.gk.world_mesh(sword);inv=sword.matrix_world.inverted()
  points=[inv@Vector(p) for p in co[tri[sorted({i for i,_ in pairs})].flatten()]] if pairs else []
  bounds=[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]] if points else None
  trials.append({'x':x,'z':z,'pairs':len(pairs),'sword_local_contact_bounds':bounds})
(H/'sheath_fit_trials.json').write_text(json.dumps(trials,indent=2)+'\n')
print('## best native sheath fits',json.dumps(sorted(trials,key=lambda t:t['pairs'])[:12]),flush=True)
