from pathlib import Path
import hashlib,shutil
HERE=Path(__file__).resolve().parent;dest=HERE/'_source/baseline.blend'
expected='a871fd8e9af78b76be129f16fbfc0e4ac942b94f8b14c5d1b1619fa2e8873f41'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
dest.parent.mkdir(exist_ok=True);(HERE/'_work').mkdir(exist_ok=True)
if not dest.exists():
 source=HERE.parent/'design_r2/_work/Mameluke_Scale_Leather_R2.blend';assert sha(source)==expected;shutil.copy2(source,dest)
assert sha(dest)==expected;print('Verified frozen R2; original Cataphract armor is retained inside it.')
