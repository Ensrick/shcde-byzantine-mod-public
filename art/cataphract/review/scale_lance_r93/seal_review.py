"""Run only after manual inspection of all four complete decoded temporal sheets."""
from pathlib import Path
import json,sys,hashlib,ast,shutil
H=Path(__file__).resolve().parent;R=H.parents[3];assert '--visually-reviewed' in sys.argv
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((H/'scene_receipt.json').read_text());assert sha(R/rec['scene'])==rec['scene_sha256'];assert sha(Path(rec['motion_source']))==rec['motion_sha256'];assert sha(R/rec['appearance_source'])==rec['appearance_sha256'];render=json.loads((H/'render_receipt.json').read_text());assert render['scene_sha256']==rec['scene_sha256'];assert len(render['frames'])==200
for x in render['frames']:assert sha(R/x['path'])==x['sha256']
media=json.loads((H/'media_receipt.json').read_text());assert len(media['clips'])==4
for x in media['clips']:
 assert x['decoded_frames']==50
 for p,v in x['sha256'].items():assert sha(H/p)==v
assert sha(H/'lance_steel_gold.gif')==media['comparison_sha256']
for p in H.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
checks=json.loads((H/'checks.json').read_text());assert checks['fidelity_integer_samples']==101;assert not any(any(x['lance_contacts'].values()) for x in checks['contacts']);assert all(x['cape_contacts']['Cataphract_R13_Upper_Tail_Lamellar_Closure']==x['inherited_source_tail_contacts'] for x in checks['contacts'])
assert rec['late_imported_sleeve_bind']['max_total_weight_error']<1e-6
fractional=json.loads((H/'fractional_checks.json').read_text());assert fractional['scene_sha256']==rec['scene_sha256'];assert fractional['samples']==201 and not fractional['fault_frames']
close=json.loads((H/'close_receipt.json').read_text());assert close['scene_sha256']==rec['scene_sha256'] and len(close['frames'])==12
for x in close['frames']:assert sha(R/x['path'])==x['sha256']
sheets=[H/'_work/audit'/(x['key']+'_all.jpg') for x in media['clips']];assert all(x.exists() for x in sheets)
review={'status':'PROPOSED author review','reviewer':'Sol (ChatGPT Codex), self-review, not independent','date':'2026-10-10','scene_sha256':rec['scene_sha256'],'decoded_frames_visually_inspected':200,'complete_sheets':[x.relative_to(R).as_posix() for x in sheets],'native_checks':{'fidelity_phases':101,'lance_guard_integer_half_phases':201,'surface_report_phases':51},'findings':'Complete native quarter/side/rear steel and quarter gold motion inspected through entry, thrust and recovery. Original full motion/grip/wrist/fist retained; late-imported sleeve now follows existing guarded forearm twist skin route. Source cape/tail contacts unchanged and retained, not a clearance pass.','limits':rec['limits']}
(H/'self_review.json').write_text(json.dumps(review,indent=2)+'\n')
review['additional_closeups_visually_inspected']=12;review['closeup_review']='grip_closeups.jpg: ready0, native fractional29.5, delivery40; front/right/quarter plus unsaved shield/cape cutaways.';(H/'self_review.json').write_text(json.dumps(review,indent=2)+'\n')
# Preserve prior checkpoint and make a distinct final hash-verified native copy.
p=R/rec['scene'];dest=Path('C:/CodexArtBackups/cataphract/scale_lance_r93')/rec['scene_sha256'][:16]/p.name;dest.parent.mkdir(parents=True,exist_ok=True)
if not dest.exists():shutil.copy2(p,dest)
assert sha(dest)==rec['scene_sha256'];old=json.loads((H/'native_backup_manifest.json').read_text());new={'scene':rec['scene'],'sha256':rec['scene_sha256'],'separate_copy_verified':True,'prior_checkpoint':old,'limits':'Native checkpoint only; original texture/source dependencies retained, not a portable distribution.'};(H/'native_backup_manifest.json').write_text(json.dumps(new,indent=2)+'\n');(H/'_work/final_native_backup_location.json').write_text(json.dumps({'path':str(dest),'sha256':rec['scene_sha256']},indent=2)+'\n');print('200 decoded frames reviewed; native/media/source hashes and separate final checkpoint verified')
