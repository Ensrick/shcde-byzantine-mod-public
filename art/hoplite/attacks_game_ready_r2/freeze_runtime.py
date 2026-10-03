"""Recover the installed source inventory; apply only four attack-routing changes in a private build."""
from pathlib import Path
import json,subprocess,hashlib,shutil,difflib,itertools
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SNAP=HERE/'out/runtime_snapshot'
def sha(data):return hashlib.sha256(data).hexdigest().upper()
def git(path,ref='53f0b1b^'):return subprocess.check_output(['git','show',ref+':'+path],cwd=ROOT)
receipt=json.loads((ROOT/'runtime/preview/border_rider_voice_install.json').read_text(encoding='utf-8-sig'))
changed={'runtime/preview/src/HopliteAppearanceArt.cs','runtime/preview/src/HoplitePlacement.cs','runtime/preview/src/SpriteSwap.cs'}
proof=[]
for row in receipt['previewSourceHashes']:
 path=row['path'].replace('\\','/');data=(ROOT/path).read_bytes()
 if sha(data)!=row['sha256']:
  assert path in changed,path
  # Git normalizes line endings; reverse just our edit while retaining the
  # installed file's mixed physical newlines. Check the recovered bytes.
  old=git(path).splitlines(keepends=True);current=data.splitlines(keepends=True)
  ops=difflib.SequenceMatcher(None,[x.rstrip(b'\r\n') for x in old],[x.rstrip(b'\r\n') for x in current],autojunk=False).get_opcodes()
  replacements=[o for o in ops if o[0]!='equal' and o[1]!=o[2]]
  recovered=None
  for endings in itertools.product((b'\r\n',b'\n'),repeat=len(replacements)):
   parts=[];e=iter(endings)
   for tag,i,j,k,l in ops:
    if tag=='equal':parts.extend(current[k:l])
    elif i!=j:
     ending=next(e);parts.extend(x.rstrip(b'\r\n')+ending for x in old[i:j])
   candidate=b''.join(parts)
   if sha(candidate)==row['sha256']:recovered=candidate;break
  if recovered is not None:
   data=recovered
  else:
   data=None
  commits=subprocess.check_output(['git','log','--all','--format=%H','--',path],cwd=ROOT,text=True).splitlines()
  for commit in commits if data is None else []:
   raw=git(path,commit);lf=raw.replace(b'\r\n',b'\n');choices=[raw,lf,lf.replace(b'\n',b'\r\n')]
   choices += [b'\xef\xbb\xbf'+d for d in choices]
   data=next((d for d in choices if sha(d)==row['sha256']),None)
   if data is not None:break
  assert data is not None,('Cannot recover installed source',path)
 target=SNAP/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 proof.append({'path':path,'installed_source_sha256':sha(data),'matches_installed_receipt':True})
for path in ['runtime/preview/ByzantinePreview.csproj','runtime/preview/info.json','runtime/shared/HorseCoatState.cs']:
 target=SNAP/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(subprocess.check_output(['git','show','53f0b1b:'+path],cwd=ROOT))
for p in (ROOT/'runtime/preview/checks').glob('*'):
 if p.suffix in ('.cs','.csproj'):
  target=SNAP/'runtime/preview/checks'/p.name;target.parent.mkdir(exist_ok=True);target.write_bytes(p.read_bytes())
baseline=HERE/'out/baseline_sources';baseline.mkdir(exist_ok=True)
for row in proof:
 p=SNAP/row['path'];shutil.copy2(p,baseline/p.name)
for path in [*sorted(changed),'runtime/preview/src/HopliteAttackSequence.cs']:
 p=SNAP/path;p.write_bytes((ROOT/path).read_bytes())
protected=[r for r in proof if r['path'] not in changed]
assert all(sha((SNAP/r['path']).read_bytes())==r['installed_source_sha256'] for r in protected)
(HERE/'runtime_source_proof.json').write_text(json.dumps({'baseline_receipt_sha256':sha((ROOT/'runtime/preview/border_rider_voice_install.json').read_bytes()),'installed_dll_sha256':'887D229A79C73E483274426F38333991D7D184D944BF753372DC56DD49892325','baseline_sources':proof,'changed_existing_sources':sorted(changed),'added_source':'runtime/preview/src/HopliteAttackSequence.cs','protected_source_files_identical':len(protected),'candidate_sources':{p.name:sha(p.read_bytes()) for p in (SNAP/'runtime/preview/src').glob('*.cs')},'snapshot':str(SNAP)},indent=2)+'\n',encoding='utf-8')
print('Frozen exact installed source with three changed files and one added file;',len(protected),'protected sources identical')
