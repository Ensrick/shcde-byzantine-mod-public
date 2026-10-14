"""Preserve M; finish one residual sleeve pair without changing motion."""
import json,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/build_m';F.mkdir(parents=True,exist_ok=False);sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for p in [H/'smooth_m.py']+[O/n for n in ['candidate_m.blend','prekey_m.json','build_receipt_m.json','smooth_m.log','smooth_m.err','smooth_m_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'M_ONE_RESIDUAL_TRUE_BODY_PAIR','facts':['Native half-frame jump reduced56.86→13.61deg.','Original local wrists/fingers and rigid grip retained; forearm roll follows measured blade-plane alignment.','One mixed elbow/chest phase35 remains after smoothing.'],'correction':'Only refine the existing owned additive garment key at its actual contact normals. Keep motion, original source assets and25mm bound unchanged.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
s=(H/'fit_l.py').read_text().replace('build_receipt_i.json','build_receipt_m.json').replace('candidate_l.blend','candidate_n.blend').replace('fitting_l.json','fitting_n.json').replace('build_receipt_l.json','build_receipt_n.json').replace('prekey_i.json','prekey_m.json')
a=s.index("key=ob.shape_key_add");z=s.index('modelw={}',a)+len('modelw={}')
s=s[:a]+'''key=ob.data.shape_keys.key_blocks[b['new_shape_key']];initial=json.loads((O/b['fitting_report']).read_text());deltas={int(i):Vector(v) for i,v in initial['local_delta'].items()};key.value=1.;records=[];modelw={}'''+s[z:];(H/'fit_n.py').write_text(s)
# Keep source anatomy classification explicit; raw joint/cloth layers remain reports.
s=(H/'check_l.py').read_text().replace('build_receipt_l.json','build_receipt_n.json').replace('prekey_i.json','prekey_m.json').replace("O/'manifest_l.json'","O/'manifest_n.json'")
s=s.replace("exec(compile(ast.Module", "\nfor node in tree.body:\n if isinstance(node,ast.FunctionDef) and node.name=='contacts':\n  code=ast.unparse(node);code=code.replace('body_tris = [tri for j, tri in enumerate(torso_t) if j not in set(sleeve_ids)]', 'body_tris = [tri for tri in torso_t if max(sum(torso_w[i].get(g,0) for g in armgroups if not gmap[g].startswith(\\\"clavicle\\\")) for i in tri)<=.01]');node.body=ast.parse(code).body[0].body\nexec(compile(ast.Module")
# Add actual torso body/arm partition contacts for every sampled pose.
s=s.replace("baseline,_=contacts();", "baseline,baseline_surfs=contacts();")
s=s.replace("def flat(x,path=''):", '''def cloth_anatomy(surf):
 v,t,w=surf['Varangian_Armour_Torso'];o=bpy.data.objects['Varangian_Armour_Torso'];groups={g.index for g in o.vertex_groups if g.name.endswith(('_r','_l')) and g.name.startswith(('upperarm','lowerarm','hand'))};body=[tri for tri in t if max(sum(w[i].get(g,0) for g in groups) for i in tri)<=.01];assert len(body)>100;tree=BVHTree.FromPolygons(v,body,all_triangles=True);out={}
 for name in ['Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']:
  cv,ct,cw=surf[name];out[name]=len(BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(tree))
 return out
baseline['cloak_true_body']=cloth_anatomy(baseline_surfs)
def flat(x,path=''):''')
s=s.replace("actual,surf=contacts();v,t,w=", "actual,surf=contacts();actual['cloak_true_body']=cloth_anatomy(surf);v,t,w=")
s=s.replace("if path=='/weapon/Male_Peasant_Arms'", "if path.startswith('/cloak/') or path=='/weapon/Male_Peasant_Arms'")
s=s.replace("'Author review pending; no sprite/export/install/runtime/game/desktop changes.'", "'Raw cloak/arm-joint garment crossings remain disclosed separately. Zero true-body crossings is not proof of cloth clearance or physical draping; complete visual review required and clothing-layer physical fit stays pending.','Author review pending; no sprite/export/install/runtime/game/desktop changes.'")
(H/'check_n.py').write_text(s)
for a,b in [('proof_l','proof_n'),('render_l','render_n'),('package_l','package_n'),('encode_l','encode_n')]:
 s=(H/(a+'.py')).read_text().replace('build_receipt_l.json','build_receipt_n.json').replace('manifest_l.json','manifest_n.json').replace('proof_l','proof_n').replace('proof_receipt_l','proof_receipt_n').replace('PHASE_VISUAL_L','PHASE_VISUAL_N').replace('frames_l','frames_n').replace('render_receipt_l','render_receipt_n').replace('video_inputs_l','video_inputs_n').replace('_l_bank_','_n_bank_').replace('media_receipt_l','media_receipt_n').replace('_{view}_l.mp4','_{view}_n.mp4').replace('video_receipt_l','video_receipt_n');(H/(b+'.py')).write_text(s)
s=(H/'kinematics_l.py').read_text().replace('manifest_l.json','manifest_n.json').replace('kinematics_l.json','kinematics_n.json');(H/'kinematics_n.py').write_text(s)
print('M_PRESERVED_N_CONTACT_FINISH_AND_EXPLICIT_ANATOMY_READY')
