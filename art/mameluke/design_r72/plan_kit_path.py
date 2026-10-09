"""Bounded collision-aware whole-assembly path; preserve original body and shape."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/cataphract/review/shield_collision_r71')]
import bulk_surface
from contact_geometry import crossing_pairs
S=json.loads((H/'scene_receipt_glove_contact_rejected.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
parts=[bpy.data.objects[n] for n in S['floor_fit']['objects'][:4]]
target_names=['Male_Peasant_Arms','Male_Peasant_Body','Male_Peasant_Legs','Male_Peasant_Feet','Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Mameluke_Fitted_Tapered_Sash_R4','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_BR_Riding_Quiver','Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Arabic_Lance_R42']
targets=[bpy.data.objects[n] for n in target_names if not bpy.data.objects[n].hide_render]
nodes=np.array([(0.,0.,0.)]+[(x/100,y/100,0.) for x in range(-6,7) for y in range(-6,7) if 0<x*x+y*y<=36])
phases=np.arange(45,73.1,.5);valid=[];counts=[]
for f in phases:
 s.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();mesh={o.name:bulk_surface.surface(o) for o in parts};body={}
 for o in targets:
  v,t=bulk_surface.surface(o);t=np.array(t);ids=np.unique(t);body[o.name]=(v,t,v[ids].min(0),v[ids].max(0),BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True))
 ok=[]
 for d in nodes:
  clear=True
  for name,(a,at) in mesh.items():
   at=np.array(at);q=a+d;used=np.unique(at);lo,hi=q[used].min(0),q[used].max(0);tree=None
   for n,(v,t,blo,bhi,bvh) in body.items():
    if np.any(hi<blo) or np.any(bhi<lo):continue
    if tree is None:tree=BVHTree.FromPolygons(q.tolist(),at.tolist(),all_triangles=True)
    if crossing_pairs(q,at,v,t,tree.overlap(bvh)):clear=False;break
   if not clear:break
  ok.append(clear)
 valid.append(ok);counts.append({'frame':float(f),'clear_candidates':sum(ok)})
 assert any(ok),('No bounded complete-kit placement',f)
 if int((f-45)*2)%8==0:print('## joint constrained kit phase',f,'clear nodes',sum(ok),flush=True)
valid=np.array(valid);dist=np.linalg.norm(nodes[:,None,:]-nodes[None,:,:],axis=2);edges=dist<=.01500001
cost=np.full(len(nodes),np.inf);cost[0]=0;history=[]
assert valid[0,0]
for k,ok in enumerate(valid):
 if k==0:history.append(np.full(len(nodes),-1));continue
 scores=cost[:,None]+100*dist*dist;scores[~edges]=np.inf
 previous=scores.argmin(0);cost=scores[previous,np.arange(len(nodes))]+np.sum(nodes*nodes,axis=1)
 cost[~ok]=np.inf;history.append(previous)
 assert np.isfinite(cost).any(),('No continuous bounded path',float(phases[k]))
index=int(cost.argmin());selected=[]
for k in range(len(phases)-1,-1,-1):selected.append(index);index=int(history[k][index])
selected=selected[::-1];track=nodes[selected];assert np.linalg.norm(track,axis=1).max()<=.060001
assert np.linalg.norm(np.diff(track,axis=0),axis=1).max()<=.015001
record={'source_scene':S['scene'],'source_sha256':S['sha256'],'method':'Native surface-crossing constrained grid with first-order minimum-travel dynamic programming; all kit obstacles checked jointly, no body/hand edits or new collision exemptions.',
 'max_planar_offset_m':float(np.linalg.norm(track,axis=1).max()),'max_half_phase_step_m':float(np.linalg.norm(np.diff(track,axis=0),axis=1).max()),
 'planned_phases':[{'frame':float(f),'offset':d.tolist()} for f,d in zip(phases,track)],'valid_candidate_counts':counts,'targets':[o.name for o in targets],
 'limits':'57 native half-phase geometric planning samples45..73; final whole action must be saved/reopened, checked and rendered. Grid path not a physical belt simulation or continuous collision certificate.'}
(H/'joint_kit_path.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print('## complete bounded kit path planned; maximum',record['max_planar_offset_m'],'final',track[-1].tolist(),flush=True)
