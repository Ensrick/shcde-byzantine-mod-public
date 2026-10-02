"""Anatomy/cloth input diagnostics, not a replacement for visual review."""
import json,sys
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from candidate_scene import build,show,OUT
p,armor,torso,cfg,fit,protected,poses=build();show(p,armor,1)
verts,tris=p.cc.hc.ac.world_mesh(torso)
tree=BVHTree.FromPolygons(verts,tris,all_triangles=True)
cape=np.array([list(p.cloak.obj.matrix_world@v.co) for v in p.cloak.obj.data.vertices])
pins=[]
for i,x in enumerate(cape[:15]):
 hit=tree.find_nearest(x);pins.append({'index':i,'position':x.tolist(),'nearest_torso_distance':float(hit[3]),'nearest_torso_point':list(hit[0]),'normal':list(hit[1])})
visible=[o for o in p.st.objects()+armor.objects+[torso,p.shield.obj] if o.type=='MESH' and not o.hide_render]
report={'fit':fit,'pins':pins,'cape_bounds':[cape.min(0).tolist(),cape.max(0).tolist()],
 'visible_geometry':[{ 'name':o.name,'vertices':len(p.cc.hc.ac.world_mesh(o)[0]),'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]} for o in visible]}
(OUT/'_work/cloth_input_probe.json').write_text(json.dumps(report,indent=2))
print('## cloth input anatomy',report,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/torso_forearm_fit.blend'))
