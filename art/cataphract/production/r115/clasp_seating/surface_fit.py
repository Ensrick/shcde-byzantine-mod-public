"""Rigid clasp follows fixed barycentric armor anchors, with unchanged disk geometry."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/surface_B';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
p=n.read(H/'probe.json');fit=n.read(H/'fit_probe.json')['candidates'][0];path=R/p['source'];assert n.sha(path)==p['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();clasp=bpy.data.objects[p['clasp']];torso=bpy.data.objects[p['torso']];oldbasis=clasp.matrix_basis.copy();meshhash=n.c.mesh_hash(clasp)
q,t=n.gk.world_mesh(torso);tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True);N=np.array(fit['normal']);B=np.array(fit['basis']);P=np.array(fit['point']);disk=[np.array([0.,0.])]
for rr in [.5,.95]:
 for angle in np.linspace(0,2*np.pi,24,endpoint=False):disk.append(.032*rr*np.array([np.cos(angle),np.sin(angle)]))
disk=np.array(disk);bindings=[];reference=[]
for xy in disk:
 hit=tree.ray_cast(Vector(P+B[:,:2]@xy+N*.12),Vector(-N),.24);assert hit[0] is not None;tri=t[hit[2]];a=q[tri];st=np.linalg.lstsq(np.column_stack([a[1]-a[0],a[2]-a[0]]),np.array(hit[0])-a[0],rcond=None)[0];bar=np.r_[1-st.sum(),st];assert bar.min()>-1e-4;bindings.append({'vertices':tri.tolist(),'barycentric':bar.tolist()});reference.append(bar@a)
reference=np.array(reference);tri_ids=np.array([x['vertices'] for x in bindings]);bar=np.array([x['barycentric'] for x in bindings]);source=reference-reference.mean(0);frames=[];worlds=[];records=[];previous=None
for fi in range(201):
 f=fi*.5;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();q,t=n.gk.world_mesh(torso);tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True);anchors=np.einsum('ij,ijk->ik',bar,q[tri_ids]);target=anchors-anchors.mean(0);u,_,vh=np.linalg.svd(source.T@target);rot=vh.T@u.T
 if np.linalg.det(rot)<0:vh[-1]*=-1;rot=vh.T@u.T
 _,_,vh=np.linalg.svd(target);normal=vh[-1];normal*=1 if np.dot(normal,rot@N)>0 else -1;axis=rot@B[:,0];axis-=normal*np.dot(axis,normal);axis/=np.linalg.norm(axis);basis=np.column_stack([axis,np.cross(normal,axis),normal]);base=anchors[0];height=float(((anchors-base)@normal).max());center=base+normal*(height+.0015+.006)
 # The fixed anchor plane is stable; actual rays catch embossing/neighboring
 # surface changes instead of assuming those anchors certify the entire disk.
 gaps=[]
 for xy in disk:
  back=center+basis[:,:2]@xy-normal*.006;hit=tree.ray_cast(Vector(back+normal*.12),Vector(-normal),.24);assert hit[0] is not None;gaps.append(float(np.dot(back-np.array(hit[0]),normal)))
 raise_by=max(0,.0015-min(gaps));center+=normal*raise_by;gaps=np.array(gaps)+raise_by
 world=np.eye(4);world[:3,:3]=basis;world[:3,3]=center;clasp.matrix_world=Matrix(world);bpy.context.view_layer.update();local=clasp.matrix_basis.copy();frames.append((f,local));worlds.append(world)
 angle=0 if previous is None else float(np.degrees(np.arccos(np.clip((np.trace(previous[:3,:3].T@world[:3,:3])-1)/2,-1,1))));previous=world
 records.append({'frame':f,'valid_rays':len(gaps),'minimum_gap_m':float(gaps.min()),'maximum_gap_m':float(gaps.max()),'rms_gap_m':float(np.sqrt(np.mean(gaps*gaps))),'normal_step_deg':angle,'surface_correction_m':raise_by})
 if fi%40==0:print('## Clasp surface phase',f,records[-1],flush=True)
assert n.c.mesh_hash(clasp)==meshhash
out={'source':p['source'],'source_sha256':p['source_sha256'],'clasp':clasp.name,'torso':torso.name,'clasp_mesh_sha256':meshhash,'bindings':bindings,'samples':records,'worlds':[m.tolist() for m in worlds],'local_matrices':[n.c.matrix(m) for f,m in frames],'frames':[f for f,m in frames], 'scope':'Rigid49-anchor actual native-armor surface fit,201 half-phase finite rays; geometry/UV/materials and original actions/cloth untouched. Complete source preview and saved-readback gate pending.'}
(H/'surface_fit.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
# Complete fitted action close review without saving/mutating the native source.
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json');rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('Clasp actual armor surface fit B');rows=[]
views={'close':((-.15,-.31,2.0),(0,1,-.12),.45,(448,448)), 'quarter':((-.15,-.31,2.0),(.65,1,-.12),.55,(448,448)), 'whole':((0,-.3,1.85),(0,1,-.12),1.25,(608,608))}
for f in range(0,101,2):
 s.frame_set(f);bpy.context.view_layer.update();clasp.matrix_basis=frames[f*2][1];bpy.context.view_layer.update()
 for name,(center,direction,ortho,size) in views.items():
  n.gk.aim_camera(cam,center,direction,ortho);dest=W/name/f'{f:03d}.png';dest.parent.mkdir(exist_ok=True);assert not dest.exists();n.gk.render_png(cam,dest,size);rows.append({'frame':f,'view':name,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
 if f%20==0:print('## Clasp surface full review',f,flush=True)
(H/'surface_render.json').write_text(json.dumps({'source_sha256':p['source_sha256'],'fit_sha256':n.sha(H/'surface_fit.json'),'rows':rows,'source_fps':40,'review_fps':20,'duration_seconds':2.5,'scope':'Complete native evaluation with explicit fitted rigid clasp transforms, not yet a saved candidate or author approval'},indent=2)+'\n',encoding='utf8');assert n.sha(path)==p['source_sha256']
