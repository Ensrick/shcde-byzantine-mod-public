"""Freeze first saved-check failure, then identify its exact native primitives."""
import bpy, json, sys, hashlib, datetime
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4'
sys.path.insert(0,str(H));import geometry
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
manifest=json.loads((O/'manifest_b.json').read_text());assert manifest['failures']==['Contact increase /forearm_true_body/r']
failed=H/'FAILED_NATIVE_B.json';assert not failed.exists()
files=[O/'candidate_b.blend',O/'manifest_b.json',O/'check_b.log',O/'check_b.err',O/'check_b_worker.json',H/'check_b.py',O/'source_preservation_b.json',O/'build_receipt_b.json',O/'armpit_fit_h.json']
failed.write_text(json.dumps({'state':'FROZEN_FAILED_NATIVE_CHECK','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'failure':manifest['failures'],'candidate_sha256':manifest['candidate_sha256'],'files':{p.relative_to(R).as_posix():sha(p) for p in files},'raw_logs':'Local ignored review folder; unchanged originals retained.'},indent=2)+'\n')
out={}
for label,path in [('source',R/manifest['source']),('candidate',O/manifest['candidate'])]:
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
 tv,tt,tw=geometry.surface('Varangian_Armour_Torso');fv=[];ft=[];origin=[]
 for n in ['Male_Peasant_Arms','Varangian_Armour_BG']:
  v,t,w=geometry.surface(n);ids={i for i,a in enumerate(w) if a.get('lowerarm_r',0)>.75};off=len(fv);fv+=v
  for tid,tri in enumerate(t):
   if all(i in ids for i in tri):ft.append(tuple(i+off for i in tri));origin.append({'object':n,'triangle_id':tid,'vertices':tri})
 body_ids=[j for j,tri in enumerate(tt) if min(geometry.armweight(tw[i],'r') for i in tri)<=.85];bt=[tt[j] for j in body_ids]
 pairs=BVHTree.FromPolygons(fv,ft,all_triangles=True).overlap(BVHTree.FromPolygons(tv,bt,all_triangles=True))
 rows=[]
 for a,b in pairs:
  tri=bt[b];rows.append({'forearm':origin[a],'torso_triangle_id':body_ids[b],'torso_vertices':tri,'torso_positions':[list(tv[i]) for i in tri],'torso_weights':[tw[i] for i in tri],'same_side_arm_weights':[geometry.armweight(tw[i],'r') for i in tri],'forearm_positions':[list(fv[i]) for i in ft[a]],'pure_body':max(geometry.armweight(tw[i],'r')+geometry.armweight(tw[i],'l') for i in tri)<=.01})
 out[label]={'sha256':sha(path),'pair_count':len(rows),'pure_body_pairs':sum(x['pure_body'] for x in rows),'rows':rows}
(O/'forearm_audit_b.json').write_text(json.dumps(out,indent=2)+'\n')
for label,x in out.items():print('FOREARM_AUDIT',label,x['pair_count'],x['pure_body_pairs'],sorted({(r['forearm']['object'],r['torso_triangle_id'],tuple(round(a,3) for a in r['same_side_arm_weights'])) for r in x['rows']}),flush=True)
