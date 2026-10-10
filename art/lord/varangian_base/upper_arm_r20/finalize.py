"""Freeze failed baseline, proposed correction and scoped review evidence."""
import json,hashlib,shutil,sys
from pathlib import Path
owned=Path(__file__).resolve().parent;root=Path('C:/CodexArtBackups/lord-varangian/upper_arm_r20');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
audit=json.loads((root/'audit_v1/audit.json').read_text());inspection=json.loads((owned/'VISUAL_INSPECTION.json').read_text());assert len(inspection['contact_pages'])==4
assert all(sha(p)==h for p,h in inspection['contact_pages'].items())
assert audit['coverage']['Male_Peasant_Arms']['baseline_min']==0 and audit['coverage']['Male_Peasant_Arms']['candidate_min']==921
assert audit['whole_bone_error']==0 and audit['cape_weapon_exact']
dest=Path('C:/Users/danjo/Downloads/Lord_Upperarms_R20');assert len(list(dest.glob('*.gif')))==2
failed=root/'failed_r19';failed.mkdir(exist_ok=True)
source=Path(audit['source']);backup=failed/source.name
if not backup.exists():shutil.copy2(source,backup)
assert sha(backup)==audit['source_sha256']
failed_media={}
for view in ['quarter','side']:
 path=Path('C:/Users/danjo/Downloads/Lord_Walk_R19')/f'Lord_Walk_R19_{view}.gif';target=failed/path.name
 if not target.exists():shutil.copy2(path,target)
 assert sha(target)==sha(path);failed_media[path.name]=sha(target)
rejection=dict(status='FAILED author 3D review - missing upper arms',date='2026-10-10',author_quote='His biceps are missing',failed_commit='796a82b72f',source=str(source),source_sha256=audit['source_sha256'],backup=str(backup),failed_media=failed_media,scope='Model coverage failure in R19 walk preview; earlier body/grip/source and scoped other approvals preserved. Not an in-game report; no installation exists.')
(owned.parent/'walk_cloak_r19/REJECTED_REVIEW.json').write_text(json.dumps(rejection,indent=2)+'\n')
receipt=dict(audit,author_verdict=None,date='2026-10-10',visual_review=inspection['summary'],preview_directory=str(dest),preview_files={p.name:sha(p) for p in sorted(dest.iterdir()) if p.is_file()},padded_material='Varangian_Padded_Team',allowed_changes=['Original padded sleeve keep-mask membership restored; original mask retained.','Original upper-arm keep-mask membership restored; original mask retained.','Only selected original upper-arm face materials assigned existing padded team shader.'],preview_clock='31 frames/view at15fps; source native60fps and all body keys unchanged. Complete two-second cycle; not a smoothness certification.',raw_scene_hash=sha(audit['candidate']),recipes={p.name:sha(p) for p in sorted(owned.glob('*.py'))},status='PROPOSED - restored original upper arms; author visual verdict pending',installed=False)
for rel,src in [('SAVED_AUDIT.json',root/'audit_v1/audit.json'),('BASELINE_INVENTORY.json',root/'baseline_v1/inventory.json'),('PADDING_SELECTION.json',root/'restored_v1/report.json'),('ARM_SELECTION.json',root/'restored_v3/report.json'),('TRANSPORT.json',root/'motion_v1/packaged/transport.json')]:shutil.copy2(src,owned/rel)
(owned/'PROPOSED_REVIEW.json').write_text(json.dumps(receipt,indent=2)+'\n');(dest/'Review.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Frozen failed R19 bytes; proposed R20 model and both reviewed motion views. Author acceptance pending.')
