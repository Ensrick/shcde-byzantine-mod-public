from pathlib import Path
import shutil,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_combat_idle_r1';D=O/'failures/rigid_regression_1';D.mkdir()
paths=[H/'rigid_regression.py',H/'rigid_grip.py']+[O/n for n in ['rigid_regression.log','rigid_regression.err','rigid_regression_worker.json']]
for p in paths:shutil.copy2(p,D/p.name)
(D/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'NEGATIVE_FIXTURE_FAILED','files':{p.relative_to(R).as_posix():hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in paths},'cause':'Fixture wrote Euler x on quaternion-mode finger; evaluated finger was unchanged. Correct injection changes matrix_basis. No candidate or production checker edits.'},indent=2))
s=(H/'rigid_regression.py').read_text();assert s.count('pb.rotation_euler.x+=.15')==1;s=s.replace('pb.rotation_euler.x+=.15',"pb.matrix_basis=old@Matrix.Rotation(.15,4,'X')").replace('rigid_regression.json','rigid_regression_c.json');(H/'rigid_regression_c.py').write_text(s)
