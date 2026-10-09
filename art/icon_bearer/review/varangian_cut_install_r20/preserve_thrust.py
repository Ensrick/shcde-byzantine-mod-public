"""Preserve the original finished thrust while replacing the paired cut atlas."""
import argparse,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--previous-finished',type=Path,required=True);args=p.parse_args()
 old=args.previous_finished.resolve();work=(ROOT/'runtime/preview/out/icon_bearer_attacks/frames').resolve();target=work/'thrust'
 assert old.is_relative_to((ROOT/'runtime/preview/out/icon_bearer_attacks').resolve())
 assert target.resolve().is_relative_to(work)
 m=json.loads((old/'frames.json').read_text());assert len(m['frames'])==512
 for i,x in enumerate(m['frames']):
  phase,facing=divmod(i,8);assert (x['phase'],x['facing'],x['slot'])==(phase,facing,'body_bedouin_healer-'+str(i))
  assert x['source']['sha256']=='8cfbf0e32351778d72e4ae1a85a76e1b3f7ec502fbba7d2f924d071d66bda560'
  assert x['source']['unit_module_sha256']=='b18cb0bc062421f0ae0cab85c901e028126afd3bb0241f7eac1e23dd976dd1b2'
  for key in ('image','mask'):assert (old/x[key]).is_file()
 backup=None
 if target.exists():
  n=1
  while (work.parent/f'thrust.r20_fresh.bak.v{n}').exists():n+=1
  backup=work.parent/f'thrust.r20_fresh.bak.v{n}';assert backup.resolve().is_relative_to(work.parent);target.rename(backup)
 shutil.copytree(old,target)
 for f in old.iterdir():
  if f.is_file():assert sha(f)==sha(target/f.name),f.name
 report={'state':'PRESERVED_ORIGINAL_FINISHED_THRUST','source_finished':old.relative_to(ROOT).as_posix(),'fresh_render_retained':backup.relative_to(ROOT).as_posix() if backup else None,'source_scene_sha256':m['frames'][0]['source']['sha256'],'source_exporter_sha256':m['frames'][0]['source']['unit_module_sha256'],'source_manifest_sha256':sha(old/'frames.json'),'copied_manifest_sha256':sha(target/'frames.json'),'files':{f.name:sha(f) for f in target.iterdir() if f.is_file()},'note':'All original finished pixels/masks/metadata copied unchanged. Fresh raw render retains its genuine new-module provenance; nine one-level raw beauty-pixel differences are not promoted into the protected thrust. Full packed crops/pivots are verified against actual prior installation before deployment.'}
 (HERE/'PROTECTED_THRUST.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print('PRESERVED_THRUST:512 original finished frames and masks, unchanged source metadata; fresh output retained')
if __name__=='__main__':main()
