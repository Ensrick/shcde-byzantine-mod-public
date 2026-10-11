"""Analytic skin-field probe only. No Blender object/mesh/pose edits or save."""
import bpy,sys,hashlib,json
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
from evidence import write_evidence
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
src=Path(bpy.data.filepath);assert hashlib.sha256(src.read_bytes()).hexdigest()=='d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d'
orig=json.loads(Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json').read_text())['state']
names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s=bpy.context.scene;bns=['pelvis','spine_01','spine_02']
knots=[(.80,[.90,.10,0]),(.90,[.65,.35,0]),(.98,[.35,.58,.07]),(1.025,[.10,.75,.15]),(1.12,[0,.10,.90])]
def smooth(a,b,z):
 t=np.clip((z-a)/(b-a),0,1);return t*t*(3-2*t)
def field(z):
 if z<=knots[0][0]:return dict(zip(bns,knots[0][1]))
 if z>=knots[-1][0]:return dict(zip(bns,knots[-1][1]))
 for (a,x),(b,y) in zip(knots,knots[1:]):
  if a<=z<=b:
   t=smooth(a,b,z);return dict(zip(bns,(1-t)*np.array(x)+t*np.array(y)))
def blend(w,t,target):
 return {n:(1-t)*w.get(n,0)+t*target.get(n,0) for n in set(w)|set(target)}
raw={};weights={};edges={}
for n in names:
 o=bpy.data.objects[n];raw[n]=np.array([v.co[:] for v in o.data.vertices]);edges[n]=np.array([e.vertices[:] for e in o.data.edges]);weights[n]=[{o.vertex_groups[g.group].name:float(g.weight) for g in v.groups} for v in o.data.vertices]
def skin(n,w,mats):
 o=bpy.data.objects[n];q=raw[n];V=[]
 for co,wi in zip(q,w):
  p=np.r_[co,1.];total=np.zeros(4)
  for bn,amount in wi.items():
   if bn in mats:total+=amount*(mats[bn]@p)
  V.append(total[:3])
 return np.array(V)
def metric(q,e,V):
 L0=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1);L=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1);rat=L/(L0+1e-14);rows=[]
 for a,b in [(.73,.80),(.80,.87),(.87,.945),(.945,1.025)]:
  ids=np.where((q[e,2].mean(1)>=a)&(q[e,2].mean(1)<b)&(L0>1e-4))[0]
  if not len(ids):continue
  rows.append(dict(z=[a,b],max_stretch=float(rat[ids].max()),min_stretch=float(rat[ids].min()),rms_edge_distortion=float(np.sqrt(np.mean((L[ids]-L0[ids])**2)))))
 return rows
variants={}
for end in [.87,.90,.92,.94]:
 ws={}
 for n in names:
  ws[n]=[]
  for i,co in enumerate(raw[n]):
   z=co[2];w=weights[n][i];f=field(z)
   if 'Skirt' in n:
    w=orig['weights'][i];t=smooth(.80,end,z);nw=blend(w,t,f)
   elif 'Torso' in n:
    t=1-smooth(1.04,1.12,z);nw=blend(w,t,f)
   else:nw=f
   ws[n].append(nw)
 variants[str(end)]=ws
report=dict(status='ANALYTIC FIELD PROBE; NO MODEL EDIT; NOT VISUAL ACCEPTANCE',source=str(src),knots=knots,skin_mode='Linear skinning matrices; belt/pad expected to switch DQ to linear for shared-field implementation. Current rigid native DQ is identical to linear.',variants={k:dict(frames=[],max_native_skirt_reproduction_error=0,max_protected_lower_motion_error=0) for k in variants})
for f in range(240,361,5):
 s.frame_set(f);bpy.context.view_layer.update();mats={b.name:np.array(rig.matrix_world@rig.pose.bones[b.name].matrix@b.matrix_local.inverted()@rig.matrix_world.inverted()) for b in rig.data.bones}
 native_sk=np.array(gk.world_mesh(bpy.data.objects[names[-1]])[0]);reproduced=skin(names[-1],weights[names[-1]],mats)
 lower=np.where(raw[names[-1]][:,2]<=.80)[0]
 for k,ws in variants.items():
  r=dict(frame=f,objects={})
  for n in names:
   V=skin(n,ws[n],mats);r['objects'][n]=metric(raw[n],edges[n],V)
   if 'Skirt' in n:
    report['variants'][k]['max_native_skirt_reproduction_error']=max(report['variants'][k]['max_native_skirt_reproduction_error'],float(np.max(np.linalg.norm(native_sk-reproduced,axis=1))))
    report['variants'][k]['max_protected_lower_motion_error']=max(report['variants'][k]['max_protected_lower_motion_error'],float(np.max(np.linalg.norm(native_sk[lower]-V[lower],axis=1))))
  report['variants'][k]['frames'].append(r)
write_evidence(out/'field_probe.json',report)
print('## analytic shared waist field probe saved',flush=True)
