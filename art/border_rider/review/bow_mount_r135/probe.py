"""Measure visible saddle gap and bounded inward/aft fits on the actual gallop."""
import bpy,sys,json,numpy as np,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world,fit
SOURCE=json.loads((R/'art/border_rider/review/lance_length_r134/riding_receipt.json').read_text())
src=R/SOURCE['candidate'];assert hashlib.sha256(src.read_bytes()).hexdigest()==SOURCE['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
CASE='BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case'
BOW='BR_R89_Display_R133_BR_R122_Cased_Cavalry_Bow'
PARTS=[CASE,BOW,'R133_Extra_Bow_Case_Rolled_Lip','R133_Extra_BR_Braced_Bowstring']
TARGETS=['BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Warrior_Part_Leg_L_R44_Live','BR_R89_Display_Warrior_Part_Skirt_L_R44_Live','BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth']
def polys(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();ts=[list(t.vertices) for t in me.loop_triangles];ev.to_mesh_clear();return ts
def tree(a,ts):return BVHTree.FromPolygons(a,ts,all_triangles=True)
sc.frame_set(sc.frame_start);ref=world(bpy.data.objects[CASE]);tri={n:polys(bpy.data.objects[n]) for n in PARTS+TARGETS}
samples=[]
for phase in (0,6,12,18,24):
 sc.frame_set(sc.frame_start+phase);q,t,e=fit(ref,world(bpy.data.objects[CASE]))
 samples.append({'phase':phase,'q':q,'parts':{n:world(bpy.data.objects[n]) for n in PARTS},'targets':{n:tree(world(bpy.data.objects[n]),tri[n]) for n in TARGETS}})
def check(delta):
 rows=[]
 for s in samples:
  d=s['q']@delta;counts={};gap=[]
  for n,a in s['parts'].items():
   b=a+d;bt=tree(b,tri[n])
   counts[n]={t:len(bt.overlap(tt)) for t,tt in s['targets'].items()}
   if n==CASE:
    ht=s['targets'][TARGETS[0]];gap=[float(ht.find_nearest(v)[3]) for v in b[::6]]
  rows.append({'phase':s['phase'],'contacts':counts,'case_horse_min_gap_m':min(gap)})
 return {'offset_first_world_m':list(map(float,delta)),'max_contacts':max(v for r in rows for c in r['contacts'].values() for v in c.values()),'max_min_gap_m':max(r['case_horse_min_gap_m'] for r in rows),'samples':rows}
baseline=check(np.zeros(3));trials=[]
for x in (-.12,-.14,-.16,-.18,-.20,-.22):
 for y in (0.,.04,.08,.12,.16,.20,.24):
  c=check(np.array([x,y,0.]));trials.append(c)
clear=[t for t in trials if t['max_contacts']==0];clear.sort(key=lambda t:t['max_min_gap_m'])
out={'source':SOURCE['candidate'],'source_sha256':SOURCE['candidate_sha256'],'baseline':baseline,'trials':trials,'clear_ranked':clear,'scope':'Five actual whole-gallop poses, original four case/bow surfaces versus horse, left leg/skirt, upper body and cape. No continuous/contact quality or actual saddle endpoint proof.'}
(O/'fit_probe.json').write_text(json.dumps(out,indent=2)+'\n')
print('## R135 original case/horse min gap',baseline['max_min_gap_m'],'clear bounded fits',len(clear),flush=True)
for t in clear[:5]:print('## FIT',t['offset_first_world_m'],'gap',t['max_min_gap_m'],flush=True)
