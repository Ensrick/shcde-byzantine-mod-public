"""The original A is an upward cut; audition original descending B with recovery."""
import subprocess,sys,os
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_overhead_r1';cmd=[sys.executable,'-X','utf8',str(R/'art/reference_workflow/renderer/render_reference.py'),'--blender','C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--source',str(R/'art/shared_humanoid/assets/UAL2_Standard.glb'),'--actions','Sword_Regular_B','Sword_Regular_B_Rec','--out',str(O/'human_b_native'),'--sample-fps','30','--size','320','--views','front','right','quarter','--threads','4']
with (O/'human_b.log').open('xb') as log:r=subprocess.run(cmd,cwd=R,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
assert r.returncode==0;print('HUMAN_B_NATIVE_READY',flush=True)
