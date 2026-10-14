"""Fresh original CC0 action/recovery after older raw source frames were pruned."""
import sys,subprocess,os,json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';D=O/'failures/reference_pack_a';D.mkdir(parents=True,exist_ok=False);p=H/'reference_pack.py';shutil.copy2(p,D/p.name)
(D/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'OLD_RAW_REFERENCE_CACHE_MISSING','cause':'Older source receipt/native videos persist but raw frame caches from2026-10-03 have been pruned. Pack refused before an image was written; never claim stale missing frames were inspected. Render original unchanged CC0 source afresh.','helper_sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'missing':'frames/Sword_Regular_A/front_0000.png','source_scene_modified':False},indent=2)+'\n')
cmd=[sys.executable,'-X','utf8',str(R/'art/reference_workflow/renderer/render_reference.py'),'--blender','C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--source',str(R/'art/shared_humanoid/assets/UAL2_Standard.glb'),'--actions','Sword_Regular_A','Sword_Regular_A_Rec','--out',str(O/'human_native'),'--sample-fps','30','--size','320','--views','front','right','quarter','--threads','4']
with (O/'human_render.log').open('xb') as log:
 result=subprocess.run(cmd,cwd=R,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
assert result.returncode==0,'Inspect human_render.log';s=p.read_text();s=s.replace("S=R/'art/reference_workflow/renderer/output/ual2_sword_a_full'","S=O/'human_native'").replace("folder=O/'human_reference'","folder=O/'human_reference_b'");(H/'reference_pack_b.py').write_text(s);print('FRESH_HUMAN_REFERENCE_COMPLETE',flush=True)
