"""Bounded smooth prop-only clearance fit on raw dynamics; original fall unchanged."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np,math
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(R/'art/cataphract/review/shield_collision_r71'))
from contact_geometry import crossing_pairs
import gear_kit as gk
assert sha(SOURCE)==CASE['source_sha256']
raw=np.load(W/'native_drop.npz')['world'];bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
mace=bpy.data.objects['Cataphract_Mace'];mace.parent=None;mace.animation_data_clear()
center=42.25;radius=6.;start=center-radius;end=center+radius
def weight(f):return math.cos((f-center)/radius*math.pi/2)**2 if start<f<end else 0.
def world(f):
 i=int(f)-1;a=Matrix(raw[i])
 if f==int(f):return a
 la,qa,sa=a.decompose();lb,qb,sb=Matrix(raw[i+1]).decompose();qb.make_compatible(qa);q=qa*(1-(f%1))+qb*(f%1);q.normalize();return Matrix.LocRotScale(la.lerp(lb,f%1),q,sa.lerp(sb,f%1))
phases=np.arange(start,end+.125,.25);samples=[]
for f in phases:
 frame(float(f));mace.matrix_world=world(float(f));bpy.context.view_layer.update();v,t=gk.world_mesh(mace);bv,bt=gk.world_mesh(bpy.data.objects['Cataphract_R7_Hind_Quarter_Armor']);tree=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True);samples.append((float(f),v,t,bv,bt,tree))
def crosses(sample,offset):
 f,v,t,bv,bt,tree=sample;v=v+offset*weight(f)
 if np.any(v.max(0)<bv.min(0)) or np.any(bv.max(0)<v.min(0)):return 0
 return crossing_pairs(v,t,bv,bt,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(tree))
mid=samples[len(samples)//2];nearest=mid[5].find_nearest(Vector(mid[1].mean(0)));normal=np.array(nearest[1]);normal/=np.linalg.norm(normal)
directions=[normal,-normal,*np.eye(3),*-np.eye(3)]
for a in [-1,1]:
 for b in [-1,1]:directions.append(np.array([a,b,0.])/math.sqrt(2))
raw_failures=[{'frame':s[0],'crossings':crosses(s,np.zeros(3))} for s in samples];raw_failures=[s for s in raw_failures if s['crossings']]
chosen=np.zeros(3) if not raw_failures else None;tries=[]
for distance in ([] if chosen is not None else np.arange(.005,.0801,.005)):
 for direction in directions:
  offset=direction*distance
  if crosses(mid,offset):continue
  failed=next((s[0] for s in samples if crosses(s,offset)),None);tries.append({'offset_m':offset.tolist(),'first_failed_phase':failed})
  if failed is None:chosen=offset;break
 if chosen is not None:break
assert chosen is not None,('No clearance within80mm bound; do not modify body/limits',tries)
track=raw.copy()
for i in range(len(track)):track[i,:3,3]+=chosen*weight(i+1)
np.savez_compressed(W/'fitted_drop.npz',world=track)
report={'native_cache_sha256':sha(W/'native_drop.npz'),'fitted_cache_sha256':sha(W/'fitted_drop.npz'),'correction':'Explicit collision-fit display translation on raw native dynamics. No rotation/scale edits, original track exact outside support; no body or mesh edits. Not raw Bullet-only motion.','support_frames':[start,end],'peak_frame':center,'peak_offset_m':chosen.tolist(),'peak_offset_length_m':float(np.linalg.norm(chosen)),'bound_m':.08,'shape':'Cosine-squared, zero value and slope at both support endpoints.','actual_quarter_phase_samples':len(samples),'raw_contact_failures':raw_failures,'fitted_contact_failures':[],'trials':tries,'status':'Rear-armor fitting check only; all body/shields/saved action and visual review pending.'}
(H/'contact_fit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('## bounded rear contact fitting',chosen.tolist(),'quarter samples',len(samples),flush=True)
