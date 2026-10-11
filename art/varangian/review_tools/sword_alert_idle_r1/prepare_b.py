"""Preserve A and repair specifically identified selection/camera/posture defects."""
import json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_idle_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert json.loads((O/'proof_a_worker.json').read_text())['state']=='COMPLETE';assert json.loads((O/'check_a_worker.json').read_text())['state']=='FAILED';folder=H/'failed_a';folder.mkdir(exist_ok=False)
for n in ['build_a.py','proof_a.py','check_a.py','setup_check.py']:shutil.copy2(H/n,folder/n)
paths=[O/'candidate_a.blend',O/'build_receipt_a.json',O/'proof_receipt_a.json']+list(O.glob('*_a.log'))+list(O.glob('*_a.err'))+list(O.glob('*_a_worker.json'))+list((O/'proof_a').glob('*.png'))+list(folder.glob('*.py'))
(H/'FAILED_A.json').write_text(json.dumps({'state':'FAILED_INTERNAL_POSE_REVIEW_AND_CHECK_SELECTION','candidate_sha256':sha(O/'candidate_a.blend'),'observed':'Equipped sword is too nearly horizontal in the quarter view and overlaps shield silhouette. Actual physical collision has not yet been established. Diagnostic board hiding left its painted face child visible. Native forearm contact checker selected the exposed hand mesh: only17 left/4 right cuff triangles instead of actual armored forearms. No author preview, sprites or install.','causal_selection':'Native anatomy_probe.json finds actual armored forearms on Varangian_Armour_BG:1202/1201 triangles. Keep >100 minimum and include both real armored forearm and exposed cuff subsets rather than weaken it.','correction':'B raises sword using shoulder/elbow only; wrists/fingers/prop local orientation remain original. Proper equipped inner-arm camera and complete board/paint-child render-only occluder selection.','evidence':{p.relative_to(R).as_posix():sha(p) for p in paths},'review':'Self audit under ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md; no independent reviewer.'},indent=2)+'\n')
s=(H/'build_a.py').read_text();changes=[('candidate_a.blend','candidate_b.blend'),('donor_samples.json','donor_samples_b.json'),('build_receipt_a.json','build_receipt_b.json'),("(1,0,0),-20);rotate('upperarm_r'","(1,0,0),-10);rotate('upperarm_r'"),("flex('r',45)","flex('r',70)")]
for a,b in changes:assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
(H/'build_b.py').write_text(s)
s=(H/'check_a.py').read_text();old="lowergroups={g.index for g in arms.vertex_groups if g.name=='lowerarm_'+side};ids={i for i,weights in enumerate(w) if sum(weights.get(g,0) for g in lowergroups)>.75};tris=[tri for tri in t if all(i in ids for i in tri)];assert len(tris)>100,(side,len(tris));tree=BVHTree.FromPolygons(v,tris,all_triangles=True);record['forearm_body'][side]={n:len(tree.overlap(trees[n])) for n in ['Varangian_Armour_Torso','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']}"
new="""fv=[];ft=[]
  for objname in ['Male_Peasant_Arms','Varangian_Armour_BG']:
   obj=bpy.data.objects[objname];ov,ot,ow=surf[objname];lowergroups={g.index for g in obj.vertex_groups if g.name=='lowerarm_'+side};ids={i for i,weights in enumerate(ow) if sum(weights.get(g,0) for g in lowergroups)>.75};tris=[tri for tri in ot if all(i in ids for i in tri)];offset=len(fv);fv+=ov;ft += [tuple(i+offset for i in tri) for tri in tris]
  assert len(ft)>100,(side,len(ft));tree=BVHTree.FromPolygons(fv,ft,all_triangles=True);record['forearm_body'][side]={n:len(tree.overlap(trees[n])) for n in ['Varangian_Armour_Torso','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']}"""
assert s.count(old)==1;s=s.replace(old,new).replace('source_preservation_a.json','source_preservation_a2.json').replace('manifest_a.json','manifest_a2.json');(H/'check_a2.py').write_text(s)
s=s.replace('build_receipt_a.json','build_receipt_b.json').replace('source_preservation_a2.json','source_preservation_b.json').replace('manifest_a2.json','manifest_b.json');(H/'check_b.py').write_text(s)
s=(H/'proof_a.py').read_text().replace('build_receipt_a.json','build_receipt_b.json').replace("folder=O/'proof_a'","folder=O/'proof_b'").replace('proof_receipt_a.json','proof_receipt_b.json')
old="hide=['Varangian_Core_sword_shield_Shield'] if name=='inner_shield_arm' else ['Varangian_Core_sword_shield_Shield','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']"
new="""board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];hardware=json.loads((R/'art/varangian/review/left_arm_connection_r1/manifest_e.json').read_text())['new_hardware'];decor=[o.name for o in board.children_recursive if o.type=='MESH' and o.name not in hardware]
    hide=[] if name=='inner_shield_arm' else [board.name]+decor+['Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']
    if name=='inner_shield_arm':
     normal=board.matrix_world.to_3x3().col[1].normalized();side=board.matrix_world.to_3x3().col[0].normalized();up=board.matrix_world.to_3x3().col[2].normalized();d=-normal+.45*side+.2*up"""
assert s.count(old)==1;s=s.replace(old,new);(H/'proof_b.py').write_text(s)
for src,dst in [('render_a.py','render_b.py'),('encode_a.py','encode_b.py')]:
 s=(H/src).read_text().replace('manifest_a.json','manifest_b.json').replace('PHASE_VISUAL_A.json','PHASE_VISUAL_B.json').replace('frames_a','frames_b').replace('receipt_a.json','receipt_b.json').replace('video_inputs_a','video_inputs_b').replace('_a.mp4','_b.mp4');(H/dst).write_text(s)
s=(H/'package.py').read_text().replace('manifest_a.json','manifest_b.json').replace('receipt_a.json','receipt_b.json').replace('frames_a','frames_b').replace('video_inputs_a','video_inputs_b');(H/'package_b.py').write_text(s)
print('A_FROZEN_SCOPED_B_READY')
