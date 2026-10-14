"""Fresh native clasp readback, complete quarter-frame contacts and whole-action views."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/native_review_C';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
rec=n.read(H/'candidate_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'] and n.sha(R/rec['source'])==rec['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();after=n.protected()
for key,values in rec['source_protected'].items():assert all(after[key].get(name)==value for name,value in values.items()),key
assert set(after['actions'])-set(rec['source_protected']['actions'])=={rec['action']}
states=[]
for name,val in rec['source_object_states'].items():
 if name==rec['clasp']:continue
 actual=n.c.state(bpy.data.objects[name]);states.append({'name':name,'raw_equal':actual==val,'canonical_equal':n.c.digest(actual)==n.c.digest(val),'raw_differing_fields':[k for k,v in actual.items() if v!=val[k]],'canonical_differing_fields':[k for k,v in actual.items() if n.c.digest(v)!=n.c.digest(val[k])]})
(H/'state_readback.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'objects':states,'coverage':'Actual saved attachment/state fields, with tuple/list JSON representation canonicalized only'},indent=2)+'\n',encoding='utf8');assert all(x['canonical_equal'] for x in states),[x for x in states if not x['canonical_equal']]
ob=bpy.data.objects[rec['clasp']];torso=next(o for o in s.objects if not o.hide_render and o.name.endswith('Full_Original_Torso'));baseline=np.load(H.parent/'shoulder_follow/_work/candidate_torso.npz')['q'];assert baseline.shape==(201,len(torso.data.vertices),3)
local=np.array([v.co[:] for v in ob.data.vertices]);bottom=local[np.abs(local[:,2]-local[:,2].min())<1e-6];assert len(bottom)>=16;sample=np.vstack([bottom,bottom.mean(0)])
results=[];fidelity=0.;body_error=0.;max_crossings=0
for fi in range(401):
 f=fi*.25;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();q,t=n.gk.world_mesh(torso);cq,ct=n.gk.world_mesh(ob);bodytree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True);clasp_tree=BVHTree.FromPolygons(cq.tolist(),ct.tolist(),all_triangles=True);cross=len(bodytree.overlap(clasp_tree));max_crossings=max(max_crossings,cross);M=np.array(ob.matrix_world);normal=M[:3,2].copy();normal/=np.linalg.norm(normal);gaps=[]
 for point in sample:
  back=(M@np.r_[point,1])[:3];hit=bodytree.ray_cast(Vector(back+normal*.12),Vector(-normal),.24);assert hit[0] is not None;gaps.append(float((back-np.array(hit[0]))@normal))
 if fi%2==0:
  fidelity=max(fidelity,float(np.max(np.abs(M-np.array(rec['expected'][fi//2]['world'])))));body_error=max(body_error,float(np.max(np.abs(q-baseline[fi//2]))))
 results.append({'frame':f,'actual_back_samples':len(sample),'min_gap_m':min(gaps),'max_gap_m':max(gaps),'actual_clasp_torso_triangle_pairs':cross})
 if fi%80==0:print('## Clasp saved contact',f,results[-1],flush=True)
out={'status':'MEASURED; gates below','scene_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],'sample_count':401,'actual_back_vertices_plus_center':len(sample),'samples':results,'world_transform_fidelity_max':fidelity,'unchanged_F_torso_error_m':body_error,'maximum_actual_triangle_crossings':max_crossings,'mesh_uv_materials_hands_cuffs_original_actions_physics_and_attachments_preserved':True,'scope':'Complete native source quarter frames; finite surface/triangle samples, not continuous collision proof. Author verdict and game installation pending.'}
(H/'checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');assert fidelity<5e-6 and body_error<1e-6;assert max_crossings==0,('Actual clasp crosses armor',max_crossings);assert min(x['min_gap_m'] for x in results)>0
out['status']='PASS saved401-quarter-phase source/contact/preservation checks; author review pending';(H/'checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json');rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('Clasp saved C native material review');views={'close':((-.15,-.31,2.0),(0,1,-.12),.45,(448,448)), 'quarter':((-.15,-.31,2.0),(.65,1,-.12),.55,(448,448)), 'whole':((0,-.3,1.85),(0,1,-.12),1.25,(608,608))};rows=[]
for f in range(0,101,2):
 s.frame_set(f);bpy.context.view_layer.update()
 for name,(center,direction,ortho,size) in views.items():
  n.gk.aim_camera(cam,center,direction,ortho);dest=W/name/f'{f:03d}.png';dest.parent.mkdir(exist_ok=True);assert not dest.exists();n.gk.render_png(cam,dest,size);rows.append({'frame':f,'view':name,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
 if f%20==0:print('## Clasp saved full review',f,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'rows':rows,'source_fps':40,'review_fps':20,'duration_seconds':2.5,'scope':'Fresh saved candidate entire native action with original appearance/physics; only clasp seating/depth changes, author pending'},indent=2)+'\n',encoding='utf8');assert n.sha(path)==rec['scene_sha256']
