"""Memory-aware sequential use of the existing complete single-pattern renderer.

Only RESOURCE GATE exits may wait/retry. Unexpected failures abort. Every
complete source/PNG/mask record is verified before reuse; no game writes.
"""
import argparse,datetime,hashlib,json,shutil,subprocess,sys,time
from pathlib import Path
from PIL import Image
import resources

H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--blender',required=True);a=ap.parse_args()
plan=json.loads(a.plan.read_text(encoding='utf-8'));O=Path(plan['output']);logs=O/'logs'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def inputs(group):
    for path,digest in plan['script_hashes'].items():assert sha(R/path)==digest,('provider changed',path)
    assert sha(group['scene'])==group['sha256'].lower(),('source changed',group['name'])

def complete(folder,group,finished=False):
    receipt=folder/'frames.json'
    if not receipt.exists():return False
    record=json.loads(receipt.read_text(encoding='utf-8'))
    if record['source']!=group or len(record['frames'])!=len(group['samples'])*8:return False
    if finished:assert json.loads((folder/'clipping.json').read_text())==[]
    for row in record['frames']:
        if finished:assert row['team_on_shadow_only']==0 and row['shadow_only_pixels']>0
        for key in ('image','mask' if finished else 'raw_mask'):
            with Image.open(folder/row[key]) as im:im.verify()
        if not finished:assert (folder/row['shadow']).is_file()
    return True

def capacity(commit,disk):
    stable=0
    needed=3 if commit>=8*2**30 else 1
    while True:
        s=resources.snapshot(O)
        if s['availableCommitBytes']>=commit and s['diskFreeBytes']>=disk:
            stable+=1
            if stable==needed:return s
            time.sleep(10);continue
        stable=0
        print('WAIT capacity',s,flush=True);time.sleep(30)

assert json.loads((O/'coverage_equivalence.json').read_text())['passed']
for group in plan['groups']:
    inputs(group)
    for pattern in plan['patterns']:
        key=pattern['key'];raw=O/'raw'/key/group['name'];done=O/'frames'/key/group['name']
        if complete(done,group,True):print('REUSED finished',group['name'],key,flush=True);continue
        while not complete(raw,group):
            # Partial image files are checked before the renderer may skip them.
            for file in raw.glob('*.png'):
                with Image.open(file) as im:im.verify()
            inputs(group);print('START render',group['name'],key,capacity(20*2**30,4*2**30),flush=True)
            log=logs/(group['name']+'_'+key+'_render_single.log')
            with log.open('w',encoding='utf-8') as stream:
                result=subprocess.run([a.blender,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',str(H/'render.py'),'--','--plan',str(a.plan),'--group',group['name'],'--patterns',key],cwd=R,stdout=stream,stderr=subprocess.STDOUT)
            if result.returncode:
                stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');failure=O/('failure_single_'+stamp);failure.mkdir()
                shutil.copy2(log,failure/log.name)
                with log.open('rb') as stream:stream.seek(max(0,log.stat().st_size-16000));tail=stream.read().decode(errors='replace')
                evidence={'group':group['name'],'pattern':key,'exit':result.returncode,'logSha256':sha(log),'resources':resources.snapshot(O),'resourceGate':'RuntimeError: RESOURCE GATE refuses new work:' in tail}
                (failure/'receipt.json').write_text(json.dumps(evidence,indent=2)+'\n')
                if not evidence['resourceGate']:raise RuntimeError('Unexpected renderer failure; retained '+str(failure))
                print('RESOURCE pause; preserved partial bank',group['name'],key,flush=True);time.sleep(30)
            else:assert complete(raw,group),'renderer did not produce a complete bank'
        print('START finish',group['name'],key,capacity(3*2**30,2*2**30),flush=True)
        with (logs/(key+'_'+group['name']+'_finish.log')).open('w',encoding='utf-8') as stream:
            result=subprocess.run([sys.executable,'-X','utf8',str(H/'finish.py'),'--raw',str(raw.parent),'--out',str(done.parent),'--groups',group['name']],cwd=R,stdout=stream,stderr=subprocess.STDOUT)
        assert result.returncode==0,('finisher failed',group['name'],key)
        assert complete(done,group,True);inputs(group);print('FINISHED',group['name'],key,flush=True)
    print('ALL9 PATTERNS COMPLETE',group['name'],flush=True)
print('ALL12 GROUPS9 PATTERNS EXPORTED',flush=True)
