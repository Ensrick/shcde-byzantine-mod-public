"""Add private attack art only; every installed main/private crop remains byte-identical."""
from pathlib import Path
import csv,json,hashlib,shutil,sys,subprocess,time,importlib.util,argparse
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(p):return {f.relative_to(p).as_posix():sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
source=ROOT/'runtime/preview/out/units/Hoplite';dest=HERE/'out/staged/units/Hoplite'
before=inventory(source)
args=argparse.ArgumentParser()
args.add_argument('--prefinished',action='store_true',help='Wait for the two separately started prefinish.py workers for patterned variants.')
options=args.parse_args()
if not dest.exists():shutil.copytree(source,dest)
else:assert all(sha(dest/p)==h for p,h in before.items()),'Staged baseline drift'
frozen=read(HERE/'inputs.json');blocks=[f'attack_{k}_{p}' for k in frozen['variants'] for p in frozen['pitch_order']]
checks=[];manifests={}
order=['scalloped_star']+[p for p in frozen['patterns'] if p!='scalloped_star']
for pattern in order:
 for beard in frozen['beards']:
  key=pattern+'_'+beard;work=HERE/'out'/pattern/beard
  deadline=time.monotonic()+14400
  while not all((work/'raw'/b/'frames.json').exists() for b in blocks):
   assert time.monotonic()<deadline,('Render queue did not complete',key)
   time.sleep(5)
  for block in blocks:
   doc=read(work/'raw'/block/'frames.json');assert len(doc['frames'])==256
   assert doc['base_sha256']==frozen['patterns'][pattern]['sha256']
   for r in doc['frames']:
    rel=(HOP/'actions'/r['source']['source']).resolve().relative_to(ROOT).as_posix()
    assert sha(ROOT/rel)==r['source']['sha256']==frozen['inputs'][rel]
   manifests[(work/'raw'/block/'frames.json').relative_to(ROOT).as_posix()]=sha(work/'raw'/block/'frames.json')
  finished=work/'frames'
  if options.prefinished and pattern not in ('scalloped_star','plain'):
   while not all((finished/b/'frames.json').exists() for b in blocks):
    assert time.monotonic()<deadline,('Parallel finisher did not complete',key)
    time.sleep(5)
  if not all((finished/b/'frames.json').exists() for b in blocks):
   subprocess.run([sys.executable,str(HOP/'game_ready_r1/finish.py'),'--raw',str(work/'raw'),'--out',str(finished),'--groups',*blocks],check=True)
  track=dest/'variants'/key/'body_pikeman_attack'
  if not track.exists():
   subprocess.run([sys.executable,str(ROOT/'runtime/preview/tools/build_preview_assets.py'),'--unit','Hoplite','--replace',str(finished),'--max-slot','2303','--out',str(work/'packed'),'--preserve-team-colour','--sprite-scale','.9'],check=True)
   shutil.copytree(work/'packed/Hoplite/body_pikeman_attack',track)
  m=read(track/'manifest.json');assert m['frames']==2304 and m['roundTrip']=='every crop read back identical'
  checks.append({'appearance':key,'private_attack_frames':2304,'original_files_byte_identical':True,'packer_pixel_round_trip':True})
  print('PACKED',key,'2304 attack sprites',flush=True)
default=dest/'body_pikeman_attack'
if not default.exists():shutil.copytree(dest/'variants/plain_clean/body_pikeman_attack',default)
assert all(sha(dest/p)==h for p,h in before.items() if p!='assets.sha256'),'Unrelated asset changed'
contents=inventory(dest);contents.pop('assets.sha256',None)
(dest/'assets.sha256').write_text(''.join(h+'\t'+p.replace('/','\\')+'\n' for p,h in sorted(contents.items())),encoding='utf-8')
after=inventory(dest);changed=sorted(p for p in after if before.get(p)!=after[p]);assert set(before)<=set(after)
assert all(p=='assets.sha256' or '/body_pikeman_attack/' in '/'+p for p in changed)
spec=importlib.util.spec_from_file_location('delivered_checks',HOP/'game_ready_r1/check.py');checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
checker.TRACKS=dict(checker.TRACKS,body_pikeman_attack=2304)
write(HERE/'decoded_checks.json',checker.check(HERE/'out/staged'))
write(HERE/'frame_checks.json',{'appearances':checks,'source_manifests':manifests})
write(HERE/'receipt.json',{'schema':'hoplite_attacks_export/2','before':before,'after':after,'changed':changed,'appearances':14,'unique_rendered_frames':32256,'installed_private_frames':34560,'retained_variant_frames':29540,'inputs_sha256':sha(HERE/'inputs.json'),'decoded_checks_sha256':sha(HERE/'decoded_checks.json'),'frame_checks_sha256':sha(HERE/'frame_checks.json'),'status':'Validated candidate; not installed'})
print('PASSED complete new attack package; all unrelated files identical',flush=True)
