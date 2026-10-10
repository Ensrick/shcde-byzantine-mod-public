"""Full actual bank comparison after isolating only the finisher's cache path."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--expected',type=Path,required=True)
ap.add_argument('--group',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
a.out.mkdir(parents=True,exist_ok=False);dest=a.out/'finished'
wrapper_sha=sha(H/'finish_isolated.py');provider_sha=sha(H.parent/'game_ready_r135/finish.py')
command=[sys.executable,'-X','utf8',str(H/'finish_isolated.py'),'--raw',str(a.raw),'--out',str(dest),'--groups',a.group]
with (a.out/'finish.log').open('w') as log:
    result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
assert result.returncode==0,'Retained isolated finisher failure'
assert sha(H/'finish_isolated.py')==wrapper_sha and sha(H.parent/'game_ready_r135/finish.py')==provider_sha,'Finisher producer changed during proof'
before=a.expected/a.group;after=dest/a.group
expected=json.loads((before/'frames.json').read_text());actual=json.loads((after/'frames.json').read_text())
assert expected==actual,'Finished source/mask/shadow/frame metadata changed'
assert len(actual['frames'])==256
pairs=[]
for f in actual['frames']:
    for field in ['image','mask']:
        rel=f[field];assert sha(before/rel)==sha(after/rel),('Finished bytes changed',rel)
        pairs.append({'path':rel,'sha256':sha(after/rel)})
assert json.loads((before/'clipping.json').read_text())==json.loads((after/'clipping.json').read_text())==[]
record={'passed':True,'actualFrames':256,'identicalPNGFiles':512,'metadataIdentical':True,'zeroEdgeClipping':True,
        'wrapperSHA256':wrapper_sha,'providerSHA256':provider_sha,
        'pairs':pairs,'scope':'Full actual triangular-shield movement bank,8 facings/32 phases, byte-identical beauty/model-mask/shadow and metadata. Cache path only.'}
(a.out/'pixel_equivalence.json').write_text(json.dumps(record,indent=2)+'\n')
print('PASS full256-frame actual bank:512 byte-identical PNGs, identical metadata and zero edge clipping.')
