"""Bind final eighteen-bank packaging to actual completed source render receipts."""
import argparse,hashlib,json,subprocess
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--dig',type=Path,required=True)
ap.add_argument('--triangle',type=Path,required=True);ap.add_argument('--runtime',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
base,dig,tri=map(read,[a.base,a.dig,a.triangle]);rebase=read(a.runtime/'rebase.json')
cache_proof=read('C:/CodexArtWork/vanguard-r138-cache-correction-20261010/full_bank_frozen/pixel_equivalence.json')
assert cache_proof['passed'] and cache_proof['actualFrames']==256 and cache_proof['identicalPNGFiles']==512
assert cache_proof['wrapperSHA256']==sha(H/'finish_isolated.py')
assert base['patterns']==dig['patterns']==tri['patterns'] and len(base['groups'])==12 and len(dig['groups'])==1
groups=base['groups']+dig['groups'];assert {g['name'] for g in groups}=={g['name'] for g in tri['groups']}
assert all(next(t for t in tri['groups'] if t['name']==g['name'])==g for g in groups)
assert sha(Path(base['plugin'])/'ByzantineUnits.dll')==rebase['baselineDLLSHA256'],'Actual shared runtime advanced: rebase'
assert sha(a.runtime/'ByzantineUnits.dll')==rebase['candidateSHA256']
count=0
for plan in [base,dig,tri]:
 for rel,digest in plan['script_hashes'].items():assert sha(R/rel)==digest,('Provider changed',rel)
 for group in plan['groups']:
  assert sha(group['scene'])==group['sha256']
  for pattern in plan['patterns']:
   folder=Path(plan['output'])/'frames'/pattern['key']/group['name'];record=read(folder/'frames.json')
   assert record['source']==group and len(record['frames'])==8*len(group['samples'])
   assert read(folder/'clipping.json')==[]
   if plan is tri:assert record['shield_shape']=='triangular'
   for f in record['frames']:
    assert f['team_on_shadow_only']==0 and f['shadow_only_pixels']>0
    for field in ['image','mask']:
     with Image.open(folder/f[field]) as im:im.verify()
   count+=1
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
p={**base,'output':str(out),'groups':groups,'retained_r135_output':base['output'],'dig_output':dig['output'],'triangle_output':tri['output'],
 'baseline_dll_sha256':rebase['baselineDLLSHA256'],'baseline_version':'0.1.60.3','inputPlanHashes':dict(zip(['base','dig','triangle'],map(sha,[a.base,a.dig,a.triangle]))),
 'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'renderBanksVerified':count,
 'script_hashes':{**base['script_hashes'],**dig['script_hashes'],**tri['script_hashes']},'promotionReady':False}
assert count==234
for name in ['pack_triangle.py','prepare_final.py','finish_isolated.py','commit_budget.py','bounded_blender.py','export_bounded.py']:
 rel='art/vanguard/game_ready_r138/'+name;p['script_hashes'][rel]=sha(R/rel)
(out/'plan.json').write_text(json.dumps(p,indent=2)+'\n')
b={'sourceCommit':rebase['sourceCommit'],'priorVanguardSource':rebase['priorVanguardSource'],'sentinelSource':rebase['sentinelSource'],
 'version':rebase['version'],'dll':str(a.runtime/'ByzantineUnits.dll'),'dllSha256':rebase['candidateSHA256'],
 'info':str(a.runtime/'info.json'),'infoSha256':sha(a.runtime/'info.json'),'rebaseReceiptSha256':sha(a.runtime/'rebase.json')}
(out/'build.json').write_text(json.dumps(b,indent=2)+'\n');print('Verified234 actual banks; prepared final package only. NO INSTALL',out)
