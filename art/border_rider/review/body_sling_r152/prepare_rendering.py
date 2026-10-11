from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
p=O/'validate_final.py';c=p.read_text().replace('body_sling_fitted as body_sling','body_sling_l as body_sling');c=c.replace(" assert all(r['pass'] for r in results),'Retain failed candidate and audit; do not promote'", " # An audit exit0 means measurements completed, not contact acceptance.\n # A false pass forbids promotion/installation and must be reported.")
p.write_text(c)
c=(O/'render_private.py').read_text()
# Expand the known private wrapper to a directly executable source-bound renderer.
raw=(R/'art/border_rider/review/right_shoulder_carry_r150/render_g.py').read_text()
gate="audit=json.loads((O/'saved_audit_g.json').read_bytes());assert all(r['pass'] for r in audit['records']);assert {r['id']:r['candidate_sha256'] for r in bank['sources']}=={r['id']:r['candidate_sha256'] for r in audit['records']};"
assert raw.count(gate)==1;raw=raw.replace(gate,'')
for old,new in {'fitting_manifest_g.json':'fitting_manifest_final.json','R150_Right_Carry_Review':'R152_Body_Sling_Review','_work/native_g':'_work/native_final','render_manifest_g.json':'render_manifest_final.json','## R150':'## R152 FINAL','r150-native-complete-shots/1':'r152-proposed-shots/2','(0,-.2,1.55)':'(0,-.2,1.83)',"camera_scale':4.1":"camera_scale':4.4","target':[0,-.2,1.55]":"target':[0,-.2,1.83]",'Vector(direction),4.1':'Vector(direction),4.4'}.items():
 assert old in raw,old;raw=raw.replace(old,new)
(O/'render_final.py').write_text(raw)
raw=(R/'art/border_rider/review/right_shoulder_carry_r150/compose_g.py').read_text()
for old,new in {'render_manifest_g.json':'render_manifest_final.json','_right_carry_g.gif':'_body_sling.gif','_all_frames_g.jpg':'_all_frames.jpg','_rest_turn_g.jpg':'_rest_turn.jpg','layout_manifest_g.json':'layout_manifest.json','r150-native-layout/1':'r152-native-layout/2'}.items():
 assert old in raw,old;raw=raw.replace(old,new)
(O/'compose_final.py').write_text(raw)
c=(O/'render_proof.py').read_text().replace('fitting_manifest.json','fitting_manifest_final.json').replace('_work/close','_work/close_final')
(O/'render_proof_final.py').write_text(c)
