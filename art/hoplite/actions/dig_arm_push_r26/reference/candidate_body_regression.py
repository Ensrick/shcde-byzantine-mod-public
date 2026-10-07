import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix
H=Path(__file__).resolve().parents[1];R=H.parents[3]
p=argparse.ArgumentParser(description='Read-only source-held body regression on an actual saved native action.')
p.add_argument('--expected',choices=('pass','fail'),required=True);p.add_argument('--out',required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
kpath=R/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json';key=json.loads(kpath.read_text())
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s=bpy.context.scene
names=['pelvis','spine_01','spine_02','spine_03']+[n for n in key['basis'] if n.lower()=='root']
maximum={'value':0,'frame':None,'bone':None};samples=0
for i in range(2*(s.frame_end-s.frame_start)+1):
 f=s.frame_start+i*.5;s.frame_set(math.floor(f),subframe=f-math.floor(f));bpy.context.view_layer.update();samples+=1
 for n in names:
  now=rig.pose.bones[n].matrix_basis;before=Matrix(key['basis'][n]);err=max(abs(now[r][c]-before[r][c]) for r in range(4) for c in range(4))
  if err>maximum['value']:maximum={'value':err,'frame':f,'bone':n}
passed=maximum['value']<=2e-5;file=Path(bpy.data.filepath).resolve()
result={'schema':'hoplite_held_body_regression/1','candidate':file.relative_to(R).as_posix(),'candidate_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'source_key':kpath.relative_to(R).as_posix(),'source_key_sha256':hashlib.sha256(kpath.read_bytes()).hexdigest(),'samples':samples,'bones':names,'maximum_basis_error':maximum,'tolerance':2e-5,'body_held_passed':passed,'expected':a.expected,'expected_outcome_observed':passed==(a.expected=='pass'),'scope':'Actual saved native full/half frames, compared with exact source local matrices. This tests body carriage only; other contact/anatomy/mesh and author review remain separate.'}
pout=Path(a.out).resolve();assert pout.is_relative_to((H/'out').resolve());assert not pout.exists();pout.write_text(json.dumps(result,indent=2)+'\n',newline='\n')
print('BODY_REGRESSION',json.dumps(result),flush=True)
if not result['expected_outcome_observed']:raise RuntimeError('Held-body regression unexpected outcome')
