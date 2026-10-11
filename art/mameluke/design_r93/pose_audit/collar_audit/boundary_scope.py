"""Dense actual source-cut checks against all native collar-envelope sectors.

Consumes the actual evaluated native receipt, independently checks the convex
edge half-planes and 34 physical cut edges. No recipe or native edit.
"""
from pathlib import Path
import json,numpy as np
H=Path(__file__).resolve().parent;R=json.loads((H/'trial_v1_receipt.json').read_text());S=json.loads((H/'lower_neck_selection.json').read_text());Q=json.loads((H/'actual_opening.json').read_text());lip=np.array(R['collar_lip_ordered_head_local']);center=np.array(R['collar_center_local']);frame=np.array(S['head_frame']);iv=np.linalg.inv(frame);base=set(S['base_ids']);world={r['id']:np.array(r['after']) for r in R['world_displacements']};cut=Q['head_boundaries'][0]
def cross(a,b):return float(a[0]*b[1]-a[1]*b[0])
def actual_lip_z(p):
 d=p[:2]-center;L=np.linalg.norm(d);d=d/L;hits=[]
 for i in range(len(lip)):
  a,b=lip[i],lip[(i+1)%len(lip)];e=b[:2]-a[:2];den=cross(d,e)
  if abs(den)<1e-10:continue
  q=a[:2]-center;t=cross(q,e)/den;u=cross(q,d)/den
  if t>0 and -1e-7<=u<=1+1e-7:hits.append((t,float(a[2]+u*(b[2]-a[2])),i,u))
 assert hits;return min(hits,key=lambda q:q[0])
rows=[]
for edge,e in enumerate(cut['boundary_edges']):
 aa=sorted(set(e['raw_a'])&base);bb=sorted(set(e['raw_b'])&base);assert aa and bb;a,b=world[aa[0]],world[bb[0]]
 for f in np.linspace(0,1,9):
  p=iv[:3,:3]@(a*(1-f)+b*f)+iv[:3,3];dist=[]
  for i in range(len(lip)):
   u,v=lip[i,:2],lip[(i+1)%len(lip),:2];dist.append(cross(v-u,p[:2]-u)/np.linalg.norm(v-u))
  radius,zlip,lipedge,lipfraction=actual_lip_z(p);d=p[:2]-center;angle=float(np.arctan2(d[1],d[0]));sector=int(np.floor((angle+np.pi)/(np.pi/4)))%8
  rows.append(dict(actual_cut_edge=edge,raw_endpoints=[aa[0],bb[0]],edge_fraction=float(f),sector=sector,actual_point_head_local=p.tolist(),all_half_plane_signed_distances_m=dist,min_signed_interior_distance_m=min(dist),depth_under_lip_m=zlip-p[2],lip_correspondence=[lipedge,lipfraction],radial_inset_m=radius-np.linalg.norm(d)))
assert len(rows)==34*9;assert min(r['min_signed_interior_distance_m'] for r in rows)>.003
assert min(r['depth_under_lip_m'] for r in rows)>.005 and max(r['depth_under_lip_m'] for r in rows)<.011
result=dict(actual_cut_edges=34,dense_sample_count=len(rows),min_signed_opening_interior_distance_m=min(r['min_signed_interior_distance_m'] for r in rows),min_depth_under_lip_m=min(r['depth_under_lip_m'] for r in rows),max_depth_under_lip_m=max(r['depth_under_lip_m'] for r in rows),sectors=[dict(sector=s,samples=len([r for r in rows if r['sector']==s]),min_interior_m=min(r['min_signed_interior_distance_m'] for r in rows if r['sector']==s),min_depth_m=min(r['depth_under_lip_m'] for r in rows if r['sector']==s),max_depth_m=max(r['depth_under_lip_m'] for r in rows if r['sector']==s)) for s in range(8)],rows=rows,scope='Actual static fitted native cut boundary sampled across all34edges/all8radial sectors. Inside convexnative14edgeopening byindependenthalf-plane test; depthreferencedtoactualnonplanarlip interpolation. Doesnotcertifyallmotionorallinteriorskin/collartriangles.')
(H/'dense_boundary_receipt.json').write_text(json.dumps(result,separators=(',',':')));print({k:v for k,v in result.items() if k not in ['rows','sectors']})
