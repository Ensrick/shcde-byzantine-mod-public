"""Preserve failure dependencies and prepare the narrow chest/sleeve selection repair."""
import json,hashlib,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert not (H/'FAILED_FITTING_SELECTION_B.json').exists()
files=[H/n for n in ['geometry.py','arm_controls.py','guard_style.py','armpit_fit_v2.py','build_h.py','check_b.py']]+[O/'forearm_audit_b.json']
(H/'FAILED_FITTING_SELECTION_B.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'failure':'16 BG forearm crossings against six chest-panel triangles. Their arm weights are entirely clavicle weights .063..209, not upperarm/lowerarm/hand sleeve weights. All six were incorrectly selected as sleeve.','files':{p.relative_to(R).as_posix():sha(p) for p in files},'correction':'Classify sleeve by upperarm/lowerarm/hand weights; clavicle-only region is chest panel. Same spatial support and52/45mm wardrobe bounds; unchanged arm pose/limits. Include clavicle chest in disjoint elbow surface checks.'},indent=2)+'\n')
(H/'geometry_v1.py').write_bytes((H/'geometry.py').read_bytes())
s=(H/'armpit_fit_v2.py').read_text().replace("geometry.armweight(w[i],'r')","geometry.deform_armweight(w[i],'r')").replace("geometry.armweight(w[i],'l')","geometry.deform_armweight(w[i],'l')")
(H/'armpit_fit_v3.py').write_text(s)
s=(H/'geometry.py').read_text();s=s.replace('def elbow_report(rig):',"def deform_armweight(w,side):return sum(v for n,v in w.items() if n.endswith('_'+side) and n.startswith(('upperarm','lowerarm','hand')))\n\ndef elbow_report(rig):")
s=s.replace("max(armweight(tw[i],'r')+armweight(tw[i],'l') for i in t)<=.01","max(deform_armweight(tw[i],'r')+deform_armweight(tw[i],'l') for i in t)<=.01")
(H/'geometry.py').write_text(s)
s=(H/'build_h.py').read_text().replace('armpit_fit_v2','armpit_fit_v3').replace('candidate_b.blend','candidate_c.blend').replace('PROFILE_B.json','PROFILE_C.json').replace('armpit_fit_h.json','armpit_fit_i.json').replace('prekey_b.json','prekey_c.json').replace('build_receipt_b.json','build_receipt_c.json')
(H/'build_i.py').write_text(s)
for name in ['check','regression','proof','render','package','encode','live_banks']:
 s=(H/(name+'_b.py')).read_text()
 for a,b in [('candidate_b.blend','candidate_c.blend'),('build_receipt_b.json','build_receipt_c.json'),('manifest_b.json','manifest_c.json'),('regression_b.json','regression_c.json'),('source_preservation_b.json','source_preservation_c.json'),('proof_b','proof_c'),('proof_receipt_b','proof_receipt_c'),('frames_b','frames_c'),('render_receipt_b','render_receipt_c'),('PHASE_VISUAL_B','PHASE_VISUAL_C'),('media_receipt_b','media_receipt_c'),('video_inputs_b','video_inputs_c'),('video_receipt_b','video_receipt_c'),('alert_{view}_b.mp4','alert_{view}_c.mp4'),("{view}_bank_","{view}_c_bank_")]:s=s.replace(a,b)
 (H/(name+'_c.py')).write_text(s)
with (H/'DESIGN.md').open('a') as f:f.write('\nSaved B check correctly rejected16 forearm/chest pairs. Exact primitive audit\nshows six clavicle-only chest triangles were wrongly treated as sleeve by the\nwardrobe support. New selection excludes clavicle from sleeve deformation\nweights and admits that adjoining chest margin to the original45mm underarm\nregion. Limb limits and52/45mm garment caps unchanged. Elbow chest partition\nnow includes clavicle-only chest triangles; saved forearm gate remains unchanged.\nFailed B scene, manifest, helpers and logs remain frozen before this repair.\n')
print('SELECTION_REPAIR_PREPARED')
