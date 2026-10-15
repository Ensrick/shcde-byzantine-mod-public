"""Read the real64-phase pilot through production bank contracts, without installing.

Other tracks are historical fixtures only. No corrected-release marker is created;
this deliberately mixed test folder cannot activate the runtime or be deployed.
"""
import argparse,hashlib,json,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[2];ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=O/'_work/actual_atlas_fixture');args=ap.parse_args();out=args.out.resolve();sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
pilot=O/'pilot_assets';receipt=json.loads((pilot/'manifest.json').read_bytes())
for rel,h in receipt['files'].items():assert sha(pilot/rel)==h,rel
assert not out.exists();shutil.copytree(O.parent/'assets',out)
for layer in ('lower','upper'):
 src=pilot/'moving_aim_0'/layer;dst=out/'moving_aim_0'/layer
 for p in src.iterdir():
  if p.suffix=='.png' or p.name=='frames.tsv':shutil.copyfile(p,dst/p.name)
catalog=(out/'catalog.tsv').read_text();assert 'moving_aim_0\t32\t4.0' in catalog or 'moving_aim_0\t32\t4' in catalog
lines=[]
for line in catalog.splitlines():
 p=line.split('\t');lines.append('moving_aim_0\t64\t4' if p[0]=='moving_aim_0' else line)
(out/'catalog.tsv').write_text('\n'.join(lines)+'\n')
lines=[line for line in (out/'anchors.tsv').read_text().splitlines() if not line.startswith('moving_aim_0\t')]
lines.extend((pilot/'moving_aim_0/anchors.tsv').read_text().splitlines())
(out/'anchors.tsv').write_text('\n'.join(lines)+'\n')
(out/'sha256.tsv').write_text(''.join(sha(p)+'\t'+p.relative_to(out).as_posix()+'\n' for p in sorted(out.rglob('*')) if p.is_file() and p.name!='sha256.tsv'))
assert not (out/'layer-contract.tsv').exists()
print('Prepared real64-phase forward pilot + historical other-track fixture; not a releasable bank.')
