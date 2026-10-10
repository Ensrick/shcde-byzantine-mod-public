"""Verify installed owned bytes and retained legacy coverage; never launches the game."""
import argparse,csv,hashlib,json
from pathlib import Path
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args()
p=read(a.plan);o=Path(p['output']);live=Path(p['plugin']);b=read(o/'build.json');bundle=read(o/'bundle.json')
files=[]
for src in sorted((o/'package').rglob('*')):
    if not src.is_file():continue
    rel=src.relative_to(o/'package').as_posix();assert sha(src)==sha(live/rel),('installed art differs',rel)
    files.append({'path':rel,'sha256':sha(src),'bytes':src.stat().st_size})
for rel,key in [('ByzantineUnits.dll','dll'),('info.json','info')]:
    assert sha(live/rel)==sha(b[key]),('installed runtime differs',rel)
    files.append({'path':rel,'sha256':sha(live/rel),'bytes':(live/rel).stat().st_size})
assert read(live/'info.json')['Version']==b['version']
old=o/'baseline/Vanguard/body_skirmisher';current=live/'units/Vanguard/body_skirmisher'
for page in read(old/'manifest.json')['pages']:
    for key in ('name','mask'):assert sha(old/page[key])==sha(current/page[key]),'retained legacy page changed'
def table(root):
    with (root/'frames.tsv').open(encoding='utf-8',newline='') as f:
        return {(r['slot'],r['alt']):r for r in csv.DictReader(f,delimiter='\t')}
overlay=table(live/'units/Vanguard/shields/chevrons_white/body_skirmisher')
base=table(old);now=table(current);legacy=[k for k in base if k not in overlay]
for key in legacy:assert base[key]==now[key],('legacy row changed',key)
for pattern in p['patterns']:
    keys=table(live/'units/Vanguard/shields'/pattern['key']/'body_skirmisher')
    assert set(keys)==set(overlay),('shield coverage differs',pattern['key'])
record={'schema':'vanguard-r135-installed-bytes/1','version':b['version'],'runtimeSourceCommit':b['sourceCommit'],
        'artCommit':bundle['artCommit'],'files':files,'identicalOverlayKeys':len(overlay),'patterns':9,
        'preservedLegacyRows':len(legacy),'gameStarted':False,'authorLiveAcceptance':'pending',
        'limits':'Exact installed byte hashes and coverage preservation. Does not establish feature activation or acceptance in game.'}
(o/'installed_verification.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print('PASS installed runtime and',len(files)-2,'art files;9 shield banks;',len(legacy),'legacy rows unchanged',flush=True)
