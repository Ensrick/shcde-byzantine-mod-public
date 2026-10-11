import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo
old=R/'art/border_rider/review/gravity_sling_r153';row=json.loads((old/'standing_aim_0_build_D.json').read_bytes());p=R/row['candidate'];assert read.sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));samples=[];ids=json.loads((O/'saddle_inventory.json').read_bytes())['tack_components'][7]['vertices']
for f in (691,721,751,796,810):
 read.frame(f);p,t=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);mask=np.all(np.isin(t,ids),axis=1);tree=BVHTree.FromPolygons(p,t[mask],all_triangles=True);q,_=geo.world(bpy.data.objects['R153_Physical_Rigid_Lance_Guide']);hit=tree.find_nearest(Vector(q[0]));samples.append({'frame':f,'butt':q[0].tolist(),'butt_to_cantle_m':float(hit[3])})
report={'baseline_source_sha256':row['candidate_sha256'],'author_report':'Too, loose. It is not secured. The butt of the spear should be on the saddle. Get it closer in.','samples':samples,'old_saddle_butt_test_pass':all(x['butt_to_cantle_m']<.03 for x in samples),'installed':False,'scope':'Reproduces the lower contact defect in the actual saved rejected R153D forward source, not a live game test.'}
(O/'baseline_red.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('## BASELINE RED',json.dumps(report))
