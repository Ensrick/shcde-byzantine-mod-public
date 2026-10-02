"""Stage validated delivery and the owned runtime art folder, with a source backup."""
from pathlib import Path
import argparse,hashlib,json,shutil
HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--destination',type=Path,required=True);a=ap.parse_args();repo=a.destination.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=HERE/'out/package';receipt=json.loads((source/'receipt.json').read_text(encoding='utf-8'))
assert receipt['runtime_checks']=='ALL CHECKS PASSED' and receipt['total_frames']==29540
files={p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file()}
out=repo/'art/hoplite/game_ready_r1/out';out.mkdir(parents=True,exist_ok=True)
target=out/'package'
if target.exists():raise RuntimeError('Existing delivery retained; choose a new revision folder.')
shutil.copytree(source,target)
assert files=={p.relative_to(target).as_posix():sha(p) for p in target.rglob('*') if p.is_file()}
archive=json.loads((HERE/'archive_checks.json').read_text(encoding='utf-8'))
for name in (archive['archive'],archive['archive']+'.sha256'):
    shutil.copy2(HERE/'out'/name,out/name)
assert sha(out/archive['archive'])==archive['sha256']
unit=repo/'runtime/preview/out/units/Hoplite';backup=out/'previous-runtime-Hoplite';failed=out/'failed-runtime-Hoplite'
for p in (unit,backup,failed):
    assert p.absolute()==p.resolve() and p.resolve().is_relative_to(repo),'Unexpected or redirected workspace move target'
assert not backup.exists() and not failed.exists(),'Prior source checkpoint retained'
if unit.exists():unit.rename(backup)
try:
    shutil.copytree(target/'units/Hoplite',unit)
    expected={p.relative_to(target/'units/Hoplite').as_posix():sha(p) for p in (target/'units/Hoplite').rglob('*') if p.is_file()}
    assert expected=={p.relative_to(unit).as_posix():sha(p) for p in unit.rglob('*') if p.is_file()}
except Exception:
    if unit.exists():unit.rename(failed)
    if backup.exists():backup.rename(unit)
    raise
record={'schema':'hoplite_delivery_stage/1','package':str(target),'every_copied_file_byte_identical':True,'files':len(files),'runtime_unit':str(unit),'previous_runtime_unit':str(backup),'archive_sha256':archive['sha256'],'game_folder_touched':False}
(HERE/'delivery_checks.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,indent=2))
