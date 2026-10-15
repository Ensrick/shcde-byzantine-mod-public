"""Freeze a closed failed native prefix; never relabel its resource outcome."""
from pathlib import Path
import argparse,datetime,hashlib,json
import numpy as np
def sha(p):
    with Path(p).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--failed-resource',type=Path,required=True);p.add_argument('--preserved',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert not a.out.exists();resource=json.loads(a.failed_resource.read_text());assert resource['status'].startswith('FAILED') and resource['native_launches']==1
    prior_freeze=Path(resource['frozen_capture']);assert sha(prior_freeze)==resource['frozen_capture_sha256'];spec=json.loads(prior_freeze.read_text())
    assert all(sha(x)==h for x,h in spec['sha256'].items())
    command=resource['command'];assert Path(command[-1]).resolve()==prior_freeze.resolve() and command[-2]=='--'
    writer=Path(command[command.index('--python')+1]);assert writer.parent.resolve()==Path(__file__).resolve().parent and writer.name in ('stage2.py','stage2_resume.py')
    assert spec['sha256'][str(writer)]==sha(writer) and any(Path(x).resolve()==Path(spec['candidate_scene']).resolve() for x in command if x.endswith('.blend'))
    assert resource['native_outcome']['exit_code']!=0 and not (Path(spec['out'])/'ACTOR.json').exists()
    p1=json.loads(Path(spec['stage1_receipt']['path']).read_text());assert sha(spec['stage1_receipt']['path'])==spec['stage1_receipt']['sha256']
    assert Path(p1['candidate']['path']).resolve()==Path(spec['candidate_scene']).resolve() and sha(spec['candidate_scene'])==p1['candidate']['sha256'] and p1['source']==dict(path=spec['source'],sha256=spec['source_sha256'])
    preserved=json.loads(a.preserved.read_text());assert not preserved['frozen_input_mismatches'];assert all(sha(x)==h for x,h in preserved['evidence'].items())
    assert preserved['evidence'][str(a.failed_resource)]==sha(a.failed_resource) and preserved['evidence'][str(prior_freeze)]==sha(prior_freeze)
    old=Path(spec['out']);prefix=json.loads((old/'geometry/COMPLETE_PREFIX.json').read_text());assert prefix['first']==0 and prefix['step']==.5 and prefix['keyed_action_sampling'] and 1<=prefix['observed_rows']<=565
    assert prefix['last']==(prefix['observed_rows']-1)/2
    count=prefix['observed_rows']-1;basis='Next durable row proves preceding callback returned; final unacknowledged row reruns'
    marker=old/'geometry/CALLBACK_COMPLETE_PREFIX.json'
    if marker.exists():
        m=json.loads(marker.read_text());assert m['schema']=='lord_r43_callback_complete_prefix/1' and m['half_quality_failures']==0 and m['completed_rows']<=prefix['observed_rows'] and m['manifest']==spec['resume_manifest'] and m['last']==(m['completed_rows']-1)/2;count=m['completed_rows'];basis='Producer marker written after full callback and zero temporal quality'
        assert writer.name=='stage2_resume.py' and m['step']==.5 and sha(spec['resume_manifest']['path'])==spec['resume_manifest']['sha256']
        previous=json.loads(Path(spec['resume_manifest']['path']).read_text());reused=previous['completed_callbacks']
        assert m['reused_completed_critical_witnesses']==min(count,reused) and m['fresh_critical_callbacks']==max(0,count-reused)
    assert 0<count<565,'Use a complete-capture recovery for an already complete domain'
    poses=(old/'geometry/POSES_NATIVE.jsonl').read_text().splitlines();contacts=(old/'geometry/CONTACTS_NATIVE.jsonl').read_text().splitlines();assert len(poses)>=count and len(contacts)>=count
    authorities=dict(spec['sha256']);authorities.update(preserved['evidence'])
    if 'resume_manifest' in spec:
        ref=spec['resume_manifest'];assert sha(ref['path'])==ref['sha256'];prior=json.loads(Path(ref['path']).read_text());assert all(sha(x)==h for x,h in prior['authorities'].items());authorities.update(prior['authorities']);authorities[ref['path']]=ref['sha256']
    files=[a.failed_resource,a.preserved,prior_freeze,old/'geometry/COMPLETE_PREFIX.json',old/'geometry/DURABLE_BANK_LAYOUT.json',old/'geometry/POSES_NATIVE.jsonl',old/'geometry/CONTACTS_NATIVE.jsonl']
    if marker.exists():files.append(marker)
    layout=json.loads((old/'geometry/DURABLE_BANK_LAYOUT.json').read_text())
    for name,row in layout.items():
        path=Path(row['path']);assert path.resolve().is_relative_to((old/'geometry/durable_surface_rows').resolve());buf=np.load(path,mmap_mode='r',allow_pickle=False);assert list(buf.shape)==row['shape'] and buf.shape[0]==565 and buf.shape[2]==3 and buf.dtype==np.float64;buf._mmap.close();files.append(path)
    for i in range(count):
        q=old/f'critical_checks/phase_{i:03}.json';r=json.loads(q.read_text());assert r['frame']==i/2 and not r['violations'] and r['original_palm_threshold']==.90;assert json.loads(poses[i])['frame']==i/2 and json.loads(contacts[i])['frame']==i/2;files.append(q)
    authorities.update({str(x.resolve()):sha(x) for x in files});assert all(sha(x)==h for x,h in authorities.items())
    result=dict(schema='lord_r43_failed_prefix_manifest/1',collected_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),old_output=str(old.resolve()),old_freeze=dict(path=str(prior_freeze.resolve()),sha256=sha(prior_freeze)),failed_resource=dict(path=str(a.failed_resource.resolve()),sha256=sha(a.failed_resource),status=resource['status'],native_outcome=resource['native_outcome']),preserved=dict(path=str(a.preserved.resolve()),sha256=sha(a.preserved)),stage1_receipt=spec['stage1_receipt'],stage1_resource=spec['stage1_resource'],completed_callbacks=count,resume_index=count,discarded_unacknowledged_rows=prefix['observed_rows']-count,completion_basis=basis,authorities=authorities,limits='Witness-reuse proposal only; new exact full geometry/joint prefix parity and all guards/temporal checks required before reuse. Failed producer remains FAILED.')
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(path=str(a.out),sha256=sha(a.out),completed_callbacks=count,resume_index=count,authorities=len(authorities))))
if __name__=='__main__':main()
