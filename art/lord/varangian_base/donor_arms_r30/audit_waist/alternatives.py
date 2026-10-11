"""Read-only actual-native-matrix comparison of original and shared waist fields."""
import bpy,sys,hashlib,json
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
from evidence import write_evidence
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
src=Path(bpy.data.filepath);assert hashlib.sha256(src.read_bytes()).hexdigest()=='d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d'
authpath=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json');orig=json.loads(authpath.read_text())['state']
names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt'];skname=names[-1]
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s=bpy.context.scene;bns=['pelvis','spine_01','spine_02']
def smooth(a,b,z):
 t=np.clip((z-a)/(b-a),0,1);return t*t*(3-2*t)
def blend(w,t,target):
 return {n:(1-t)*w.get(n,0)+t*target.get(n,0) for n in set(w)|set(target)}
raw={};weights={};edges={};Ws={};coords={};bone_names=[b.name for b in rig.data.bones]
for n in names:
 o=bpy.data.objects[n];raw[n]=np.array([v.co[:] for v in o.data.vertices]);edges[n]=np.array([e.vertices[:] for e in o.data.edges]);weights[n]=[{o.vertex_groups[g.group].name:float(g.weight) for g in v.groups} for v in o.data.vertices];coords[n]=np.c_[raw[n],np.ones(len(raw[n]))]
q=raw[skname];knots=[];bins=[]
for a,b in [(.80,.85),(.85,.90),(.90,.95),(.95,1.0)]:
 ids=np.where((q[:,2]>=a)&(q[:,2]<b))[0];rows=np.array([[orig['weights'][i].get(k,0) for k in bns] for i in ids]);vals=rows.mean(0);vals/=sum(vals);z=float(q[ids,2].mean());knots.append((z,vals.tolist()));bins.append(dict(zbin=[a,b],source_vertices=len(ids),height_mean=z,restricted_mean=vals.tolist()))
extended=knots.copy();upper_bins=[]
for a,b in [(.99,1.025),(1.025,1.05),(1.05,1.08),(1.08,1.12)]:
 tq=raw[names[2]];ids=np.where((tq[:,2]>=a)&(tq[:,2]<b))[0];rows=np.array([[weights[names[2]][i].get(k,0) for k in bns] for i in ids]);vals=rows.mean(0);vals/=sum(vals);z=float(tq[ids,2].mean());extended.append((z,vals.tolist()));upper_bins.append(dict(zbin=[a,b],source_vertices=len(ids),height_mean=z,restricted_mean=vals.tolist(),source='actual R29 torso, unchanged from R27'))
def interpolate(k,z):
 if z<=k[0][0]:return dict(zip(bns,k[0][1]))
 if z>=k[-1][0]:return dict(zip(bns,k[-1][1]))
 for (a,x),(b,y) in zip(k,k[1:]):
  if a<=z<=b:
   t=smooth(a,b,z);return dict(zip(bns,(1-t)*np.array(x)+t*np.array(y)))
def derived(z):return interpolate(knots,z)
def derived_extended(z):return interpolate(extended,z)
band_lo=float(raw[names[0]][:,2].min());band_hi=float(raw[names[0]][:,2].max());band_weights=derived((band_lo+band_hi)/2);band_value=[band_weights[b] for b in bns]
plateau=knots[:3]+[(band_lo,band_value),(band_hi,band_value)]+[k for k in extended[4:] if k[0]>band_hi]
def derived_belt_plateau(z):return interpolate(plateau,z)
torso_name=names[2];torso=bpy.data.objects[torso_name];tq=raw[torso_name];torso.data.calc_loop_triangles();tri=np.array([t.vertices[:] for t in torso.data.loop_triangles]);centroids=tq[tri].mean(1);areas=np.linalg.norm(np.cross(tq[tri[:,1]]-tq[tri[:,0]],tq[tri[:,2]]-tq[tri[:,0]]),axis=1)/2;band_ids=np.where((tq[:,2]>=band_lo)&(tq[:,2]<=band_hi))[0];torso_w=np.array([[weights[torso_name][i].get(b,0) for b in bns] for i in range(len(tq))]);vertex_value=torso_w[band_ids].mean(0);vertex_value/=sum(vertex_value);tri_ids=np.where((centroids[:,2]>=band_lo)&(centroids[:,2]<=band_hi)&(areas>1e-12))[0];area_value=np.average(torso_w[tri[tri_ids]].mean(1),axis=0,weights=areas[tri_ids]);area_value/=sum(area_value)
def coherent(v):return knots[:2]+[(band_lo,v.tolist()),(band_hi,v.tolist())]+[k for k in extended[4:] if k[0]>1.05]
coherent_vertex_knots=coherent(vertex_value);coherent_area_knots=coherent(area_value)
def coherent_vertex(z):return interpolate(coherent_vertex_knots,z)
def coherent_area(z):return interpolate(coherent_area_knots,z)
pad_lo=float(raw[names[1]][:,2].min())
constant_pad_vertex=[(pad_lo,vertex_value.tolist()),(band_hi,vertex_value.tolist())]+[k for k in extended[4:] if k[0]>1.05]
constant_pad_area=[(pad_lo,area_value.tolist()),(band_hi,area_value.tolist())]+[k for k in extended[4:] if k[0]>1.05]
def constant_padding_vertex(z):return interpolate(constant_pad_vertex,z)
def constant_padding_area(z):return interpolate(constant_pad_area,z)
native_root_receipt=Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30/waist_v1/waist.json');native_root=json.loads(native_root_receipt.read_text());native_root_knots=native_root['knots']
def native_root_field(z):return interpolate(native_root_knots,z)
profiles={
 'original_source_all_skirt':('original',derived),
 'original_source_skirt_shared_waist':('original',derived),
 'derived_field_mount_end087':(.87,derived),
 'derived_field_mount_end090':(.90,derived),
 'original_skirt_torso_extended_shared_waist':('original',derived_extended),
 'derived_extended_mount_end087':(.87,derived_extended),
 'derived_extended_mount_end090':(.90,derived_extended),
 'original_skirt_shared_belt_plateau':('original',derived_belt_plateau),
 'derived_belt_plateau_mount_end087':(.87,derived_belt_plateau),
 'derived_belt_plateau_mount_end090':(.90,derived_belt_plateau),
 'coherent_torso_vertex_band_original_skirt':('original',coherent_vertex),
 'coherent_torso_vertex_band_mount087':(.87,coherent_vertex),
 'coherent_torso_area_band_original_skirt':('original',coherent_area),
 'coherent_torso_area_band_mount087':(.87,coherent_area),
 'actual_root_waist_v1':('original',native_root_field),
 'constant_padding_vertex_original_skirt':('original',constant_padding_vertex),
 'constant_padding_vertex_mount087':(.87,constant_padding_vertex),
 'constant_padding_area_original_skirt':('original',constant_padding_area),
 'constant_padding_area_mount087':(.87,constant_padding_area),
 'near_pelvis95_mount_end087':(.87,lambda z:dict(pelvis=.95,spine_01=.05,spine_02=0)),
 'near_pelvis85_mount_end087':(.87,lambda z:dict(pelvis=.85,spine_01=.15,spine_02=0)),
 'pure_pelvis_mount_end087':(.87,lambda z:dict(pelvis=1.,spine_01=0,spine_02=0)),
 'current_R29':('current',derived),
}
if out.name.startswith('pad_constant'):
 profiles={k:v for k,v in profiles.items() if k.startswith('constant_padding') or k in ['actual_root_waist_v1','current_R29']}
variants={}
for label,(end,field) in profiles.items():
 ws={}
 for n in names:
  ws[n]=[]
  for i,co in enumerate(raw[n]):
   z=co[2];w=weights[n][i];f=field(z)
   if label=='current_R29':nw=w
   elif 'Skirt' in n:
    w=orig['weights'][i];nw=w if end=='original' else blend(w,smooth(.80,end,z),f)
   elif label=='original_source_all_skirt':nw=w
   elif 'Torso' in n:nw=blend(w,1-smooth(1.08,1.12,z),f)
   else:nw=f
   ws[n].append(nw)
  Ws[(label,n)]=np.array([[w.get(b,0) for b in bone_names] for w in ws[n]])
 variants[label]=ws
def skin(n,w,mats):
 p=np.einsum('bij,vj->bvi',mats,coords[n]);return np.einsum('vb,bvi->vi',w,p)[:,:3]
def metrics(q,e,V,lumbar_inv):
 L0=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1);L=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1);rat=L/(L0+1e-14);pl=np.c_[V,np.ones(len(V))]@lumbar_inv.T;d=pl[:,:3]-q;rad=np.linalg.norm(pl[:,:2],axis=1)-np.linalg.norm(q[:,:2],axis=1);rows=[]
 for a,b in [(.73,.80),(.80,.87),(.87,.945),(.945,1.025),(1.025,1.08)]:
  ids=np.where((q[e,2].mean(1)>=a)&(q[e,2].mean(1)<b)&(L0>1e-4))[0];vi=np.where((q[:,2]>=a)&(q[:,2]<b))[0]
  if not len(ids) or not len(vi):continue
  imax=ids[np.argmax(rat[ids])];long=ids[L0[ids]>.005]
  rows.append(dict(z=[a,b],max_stretch=float(rat[ids].max()),max_stretch_edge=int(imax),max_stretch_original_length=float(L0[imax]),min_stretch=float(rat[ids].min()),rms_edge_distortion=float(np.sqrt(np.mean((L[ids]-L0[ids])**2))),max_lumbar_relative_displacement=float(np.max(np.linalg.norm(d[vi],axis=1))),max_radial_out=float(rad[vi].max()),long_edges=dict(count=len(long),max_stretch=float(rat[long].max()),min_stretch=float(rat[long].min()),rms_edge_distortion=float(np.sqrt(np.mean((L[long]-L0[long])**2)))) if len(long) else None))
 return rows
report=dict(status='READ-ONLY ANALYTIC ALTERNATIVES; NO MODEL SAVES OR VISUAL CERTIFICATION',source=str(src),original_weights_authority=str(authpath),original_weights_authority_sha256=hashlib.sha256(authpath.read_bytes()).hexdigest(),derived_source_bins=bins,knots=knots,torso_upper_extension_bins=upper_bins,extended_knots=extended,belt_geometry_driven_plateau=dict(bounds=[band_lo,band_hi],weights=band_weights,knots=plateau),coherent_torso_band=dict(bounds=[band_lo,band_hi],vertex_ids=band_ids.tolist(),vertex_mean=vertex_value.tolist(),triangle_count=len(tri_ids),selected_surface_area=float(areas[tri_ids].sum()),area_mean=area_value.tolist(),vertex_field_knots=coherent_vertex_knots,area_field_knots=coherent_area_knots),constant_padding_fields=dict(lower_raw_height=pad_lo,vertex_knots=constant_pad_vertex,area_knots=constant_pad_area),root_native_candidate=dict(path=native_root['candidate'],sha256=native_root['candidate_sha256'],receipt=str(native_root_receipt),knots=native_root_knots),field_owner_bones=bns,torso_original_blend_region=[1.08,1.12],variants={k:dict(frames=[],max_protected_lower_motion_error=0) for k in variants})
error=0;lower=np.where(q[:,2]<=.80)[0]
for f in range(240,361,5):
 s.frame_set(f);bpy.context.view_layer.update();mats=np.array([np.array(rig.matrix_world@rig.pose.bones[b].matrix@rig.data.bones[b].matrix_local.inverted()@rig.matrix_world.inverted()) for b in bone_names]);lumbar_inv=np.linalg.inv(mats[bone_names.index('spine_01')]);native=np.array(gk.world_mesh(bpy.data.objects[skname])[0])
 for k,ws in variants.items():
  r=dict(frame=f,objects={})
  for n in names:
   V=skin(n,Ws[(k,n)],mats);r['objects'][n]=metrics(raw[n],edges[n],V,lumbar_inv)
   if n==skname:
    report['variants'][k]['max_protected_lower_motion_error']=max(report['variants'][k]['max_protected_lower_motion_error'],float(np.max(np.linalg.norm(native[lower]-V[lower],axis=1))))
    if k=='current_R29':error=max(error,float(np.max(np.linalg.norm(native-V,axis=1))))
  report['variants'][k]['frames'].append(r)
report['max_native_R29_analytic_reproduction_error']=error
write_evidence(out/'alternatives.json',report)
print('## alternative waist analytical comparison saved',str(out/'alternatives.json'),flush=True)
