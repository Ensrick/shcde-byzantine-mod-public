"""Freeze checked source, recipes and actual visual evidence, pending verdict."""
import json,hashlib,shutil
from pathlib import Path
own=Path(__file__).resolve().parent;root=Path('C:/CodexArtBackups/lord-varangian/elbow_join_r21');dest=Path('C:/Users/danjo/Downloads/Lord_Elbow_Join_R21')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((root/'audit_v1/audit.json').read_text());v=json.loads((own/'VISUAL_INSPECTION.json').read_text())
assert len(v['contact_pages'])==4
assert all(sha(p)==h for p,h in v['contact_pages'].items())
assert max(a['baseline_mask_cut_edges_near_elbow'].values())>0 and max(a['candidate_mask_cut_edges_near_elbow'].values())==0
assert a['whole_bone_error']==0 and a['weapon_cape_exact'] and a['arm_cape_contacts_max']==0
assert sha(a['candidate'])==a['candidate_sha256'] and sha(a['source'])==a['source_sha256']
assert sha(root/'failed_r20/Lord_Upperarms_R20_Sleeves.blend')==a['source_sha256']
for name,p in [('SAVED_AUDIT.json',root/'audit_v1/audit.json'),('SELECTION.json',root/'candidate_v1/report.json'),('TRANSPORT.json',root/'motion_v1/packaged/transport.json')]:shutil.copy2(p,own/name)
r=dict(a,date='2026-10-10',author_verdict=None,installed=False,visual_review=v,preview_directory=str(dest),preview_files={p.name:sha(p) for p in sorted(dest.iterdir()) if p.is_file() and p.name!='Review.json'},recipes={p.name:sha(p) for p in sorted(own.glob('*.py'))},scope='Elbow/forearm continuity restored in3D; original model geometry, body action, fists, grip and cape preserved. Only current walk checked; other action propagation pending approval.')
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');(dest/'Review.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
print('Proposed elbow repair evidence frozen; author verdict pending, no install.')
