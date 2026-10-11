"""Preserve F render failure; correct source E metadata references, no model change."""
import json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_idle_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert json.loads((O/'progress_f.json').read_text())['state']=='FAILED';folder=H/'failed_f_helpers';folder.mkdir(exist_ok=False)
for n in ['proof_f.py','check_f.py']:shutil.copy2(H/n,folder/n)
paths=[O/'candidate_f.blend',O/'build_receipt_f.json',O/'prekey_shoulder_f.json',O/'proof_f.log',O/'proof_f.err',O/'proof_f_worker.json',O/'progress_f.json']+list((O/'proof_f').glob('*.png'))+list(folder.glob('*.py'))
(H/'FAILED_F_HELPERS.json').write_text(json.dumps({'state':'MISSING_SOURCE_METADATA_AFTER7_PROOF_IMAGES','candidate_sha256':sha(O/'candidate_f.blend'),'error':'Global suffix change e to f in scoped generator also renamed the approved fitting source manifest_e reference. Actual source E path must remain unchanged. Native model source/guard are correct, all181 pre-key shoulder tests zero; no file/scene/source deleted or changed.','correction':'Fix only exact source S.parent manifest path and full approved source hardware metadata path. New proof_f2/check_f2 logs/receipts; complete rerender, same immutable candidate.','evidence':{p.relative_to(R).as_posix():sha(p) for p in paths}},indent=2)+'\n')
s=(H/'proof_f.py').read_text();a="R/'art/varangian/review/left_arm_connection_r1/manifest_f.json'";assert s.count(a)==1;s=s.replace(a,"R/'art/varangian/review/left_arm_connection_r1/manifest_e.json'").replace("folder=O/'proof_f'","folder=O/'proof_f2'").replace('proof_receipt_f.json','proof_receipt_f2.json');(H/'proof_f2.py').write_text(s)
s=(H/'check_f.py').read_text();a="read(S.parent/'manifest_f.json')";assert s.count(a)==1;s=s.replace(a,"read(S.parent/'manifest_e.json')").replace('source_preservation_f.json','source_preservation_f2.json').replace("(O/'manifest_f.json')","(O/'manifest_f2.json')");(H/'check_f2.py').write_text(s)
for n in ['render_f.py','package_f.py','encode_f.py']:
 s=(H/n).read_text().replace("O/'manifest_f.json'","O/'manifest_f2.json'").replace('PHASE_VISUAL_F.json','PHASE_VISUAL_F2.json');(H/n).write_text(s)
s=(H/'launch_f.py').read_text().replace('progress_f.json','progress_f2.json').replace("['build_f','proof_f','check_f'","['proof_f2','check_f2'").replace('PHASE_VISUAL_F.json','PHASE_VISUAL_F2.json');(H/'launch_f2.py').write_text(s)
s=(H/'live_banks_f.py').read_text().replace("O/'manifest_f.json'","O/'manifest_f2.json'");(H/'live_banks_f.py').write_text(s)
print('F_NATIVE_UNCHANGED_SOURCE_METADATA_REPAIRED')
