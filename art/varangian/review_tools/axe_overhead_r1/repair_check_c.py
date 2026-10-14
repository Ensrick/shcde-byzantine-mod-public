import shutil,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/check_c_import';F.mkdir(parents=True,exist_ok=False)
for p in [H/'check_c.py']+[O/n for n in ['check_c.log','check_c.err','check_c_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'cause':'Checker omitted installed art/tools import root; failed before reading candidate.','files':{p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
s=(H/'check_c.py').read_text().replace("sys.path[:0]=[str(H),","sys.path[:0]=[str(R/'art/tools'),str(H),");(H/'check_d.py').write_text(s)
