"""Bind seven exact existing jobs plus seven fresh small R47 jobs."""
from pathlib import Path
import argparse,json
from contracts import PLAN,KINDS,EXISTING_PLAN_SHA,sha,verify,reference,validate_existing
OWN=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser();p.add_argument('--existing-plan',type=Path,required=True);p.add_argument('--existing-plan-sha256',required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--helper-sha256',required=True);a=p.parse_args()
    assert not a.root.exists() and a.existing_plan_sha256==EXISTING_PLAN_SHA
    old=reference(dict(path=str(a.existing_plan),sha256=a.existing_plan_sha256))
    assert old['schema']=='lord_r46_native_chunk_plan/1';verify(old['authorities'])
    rows=[];existing_authorities={str(a.existing_plan.resolve()):a.existing_plan_sha256}
    for index,row in enumerate(old['chunks'][:7]):
        assert row['kind']==('existing_r45' if index<3 else 'new_r46')
        row=dict(row,kind=KINDS[index]);assert row['chunk']==PLAN[index]
        checked=validate_existing(row);rows.append(row)
        for path,digest in ((row['freeze']['path'],row['freeze']['sha256']),(checked['path'],checked['sha256'])):
            existing_authorities[str(Path(path).resolve())]=digest
        resource=Path(row['resource_work'])/'COMPLETE.json';existing_authorities[str(resource.resolve())]=sha(resource)
    base=reference(rows[3]['freeze']);assert len(base['sha256'])==665
    assert all(reference(row['freeze'])['sha256']==base['sha256'] for row in rows[3:])
    assert all(all(base['sha256'].get(k)==v for k,v in reference(row['freeze'])['sha256'].items()) for row in rows[:3])
    helper=OWN/'contact_separation.py';assert sha(helper)==a.helper_sha256
    dependencies=dict(base['sha256']);dependencies.update(existing_authorities);dependencies[str(helper.resolve())]=a.helper_sha256
    dependencies.update({str((OWN/name).resolve()):sha(OWN/name) for name in ('build_chunk.py','capture_chunk.py','contracts.py','run_chunk.py','prepare_chunks.py')})
    verify(dependencies);a.root.mkdir(parents=True)
    for chunk in PLAN[7:]:
        folder=a.root/f"chunk_{chunk['index']:02}";folder.mkdir()
        spec={k:v for k,v in base.items() if k not in ('resume_manifest','retry_provenance')}
        spec.update(schema='lord_r47_native_chunk_freeze/1',kind='new_r47',separation_helper=dict(path=str(helper.resolve()),sha256=a.helper_sha256),sha256=dependencies,chunk=chunk,out=str(folder/'output'),resource_work=str(folder/'resource'),runner=str((OWN/'run_chunk.py').resolve()),runner_sha256=sha(OWN/'run_chunk.py'),scope='Fresh small original physical/source/temporal validation with preceding actual context; no source/model/key/save changes or failed witness reuse.')
        freeze=folder/'FREEZE.json';freeze.write_text(json.dumps(spec,indent=2)+'\n')
        rows.append(dict(kind='new_r47',chunk=chunk,freeze=dict(path=str(freeze.resolve()),sha256=sha(freeze)),out=spec['out'],resource_work=spec['resource_work']))
    assert [row['chunk'] for row in rows]==list(PLAN) and [row['kind'] for row in rows]==list(KINDS)
    plan=dict(schema='lord_r47_native_chunk_plan/1',source=old['source'],candidate=old['candidate'],stage1_receipt=old['stage1_receipt'],stage1_resource=old['stage1_resource'],existing_r46_plan=dict(path=str(a.existing_plan.resolve()),sha256=a.existing_plan_sha256),chunks=rows,unique_owned_samples=565,actual_native_samples=578,duplicate_contexts=13,clean_native_jobs=14,failed_witness_reuse=0,authorities=dependencies)
    path=a.root/'PLAN.json';path.write_text(json.dumps(plan,indent=2)+'\n');verify(dependencies)
    print(json.dumps(dict(plan=str(path.resolve()),sha256=sha(path),existing_jobs=7,new_jobs=7,unique_owned_samples=565,actual_native_samples=578)))
if __name__=='__main__':main()
