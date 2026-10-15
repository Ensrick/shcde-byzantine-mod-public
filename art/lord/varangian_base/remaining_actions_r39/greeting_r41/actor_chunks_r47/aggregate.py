"""Stream fourteen clean native chunks into the complete existing565 proof domain."""
from pathlib import Path
import argparse,json,shutil
import numpy as np
from contracts import PLAN,NAMES,KINDS,sha,verify,validate_chunk,validate_existing,validate_plan,sampled_indices
OWN=Path(__file__).resolve().parent

def write(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def same(a,b):
    if isinstance(a,dict):return isinstance(b,dict) and a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    return np.array_equal(np.asarray(a),np.asarray(b))

def load_chunks(plan):
    existing=validate_plan(plan);loaded=[]
    for expected,row in zip(PLAN,plan['chunks']):
        assert row['chunk']==expected and row['kind']==KINDS[expected['index']] and sha(row['freeze']['path'])==row['freeze']['sha256']
        spec=json.loads(Path(row['freeze']['path']).read_text());assert spec['chunk']==expected and spec['out']==row['out'] and spec['resource_work']==row['resource_work']
        checked=(existing[expected['index']] if row['kind'] in ('existing_r45','existing_r46') else validate_chunk(spec,row['freeze'],resource_required=True));receipt=json.loads(Path(checked['path']).read_text())
        assert receipt['source']==plan['source'] and receipt['candidate']==plan['candidate'] and receipt['stage1_receipt']==plan['stage1_receipt'] and receipt['stage1_resource']==plan['stage1_resource']
        loaded.append(dict(spec=spec,row=row,receipt=receipt,checked=checked,root=Path(spec['out'])))
    return loaded

def boundary_checks(chunks):
    proofs=[]
    for left,right in zip(chunks,chunks[1:]):
        index=left['spec']['chunk']['end'];assert right['spec']['chunk']['context']==index
        a=json.loads((left['root']/'geometry/BOUNDARIES.json').read_text())['rows'][str(index)]
        b=json.loads((right['root']/'geometry/BOUNDARIES.json').read_text())['rows'][str(index)]
        assert same(a,b),('Four-rig/basis/action/mace boundary differs',index)
        for filename in ('POSES_NATIVE.jsonl','CONTACTS_NATIVE.jsonl'):
            prior=json.loads((left['root']/'geometry'/filename).read_text().splitlines()[-1])
            context=json.loads((right['root']/'geometry'/filename).read_text().splitlines()[0])
            assert same(prior,context),('Actual joint/contact context differs',index,filename)
        a=json.loads((left['root']/f'critical_checks/phase_{index:03}.json').read_text())
        b=json.loads((right['root']/f'critical_checks/phase_{index:03}.json').read_text());assert same(a,b),('Physical boundary witness differs',index)
        proofs.append(dict(global_index=index,frame=index/2,four_rig_pose_basis_mace_actions_exact=True,original_pose_contact_critical_exact=True,all_surface_topology_exact_pending=True))
    return proofs

def assemble_bank(name,chunks,destination,raw_destination):
    """One object and at most one bounded source bank in RAM; no concatenate."""
    target=None;triangles=None;previous=None;owned=0
    try:
        for chunk in chunks:
            spec=chunk['spec'];indices=sampled_indices(spec['chunk']);source=chunk['root']/'geometry'/name
            with np.load(source,allow_pickle=False) as bank:
                world=bank['world'];actual_triangles=bank['triangles'];assert world.shape[0]==len(indices) and world.shape[2]==3 and np.isfinite(world).all()
                if triangles is None:
                    triangles=actual_triangles.copy();target=np.lib.format.open_memmap(raw_destination,mode='w+',dtype=np.float64,shape=(565,world.shape[1],3))
                assert np.array_equal(actual_triangles,triangles)
                if previous is not None:assert np.array_equal(world[0],previous),('Exact visible surface boundary differs',name,indices[0])
                offset=1 if spec['chunk']['context'] is not None else 0;start,end=spec['chunk']['start'],spec['chunk']['end']
                assert world[offset:].shape[0]==end-start+1;target[start:end+1]=world[offset:];target.flush();owned+=end-start+1
                previous=world[-1].copy()
        assert owned==565
        np.savez_compressed(destination,world=target,triangles=triangles)
    finally:
        if target is not None:target._mmap.close()
    # Reopen actual packed bytes and compare every owned interval to its actual
    # chunk bank. A packer/indexing error cannot pass only through a row count.
    with np.load(destination,allow_pickle=False) as packed:
        observed=packed['world'];assert observed.shape[0]==565 and np.array_equal(packed['triangles'],triangles)
        for chunk in chunks:
            c=chunk['spec']['chunk'];offset=int(c['context'] is not None)
            with np.load(chunk['root']/'geometry'/name,allow_pickle=False) as source:assert np.array_equal(observed[c['start']:c['end']+1],source['world'][offset:]),('Saved aggregate bank differs',name,c)
        vertices=observed.shape[1]
    return dict(sha256=sha(destination),bytes=destination.stat().st_size,vertices=vertices,triangles=len(triangles))

def assemble_stream(filename,chunks,destination):
    count=0
    with destination.open('w') as output:
        output.write('[')
        for chunk in chunks:
            c=chunk['spec']['chunk'];lines=(chunk['root']/'geometry'/filename).read_text().splitlines();indices=sampled_indices(c);assert len(lines)==len(indices)
            for local,index in enumerate(indices):
                row=json.loads(lines[local]);assert row['frame']==index/2
                if index<c['start']:continue
                assert index==count
                if count:output.write(',')
                output.write(lines[local]);count+=1
        output.write(']')
    assert count==565

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--plan-sha256',required=True);parser.add_argument('--recipe-sha256',required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    assert sha(__file__)==args.recipe_sha256 and sha(args.plan)==args.plan_sha256 and not args.out.exists();plan=json.loads(args.plan.read_text());chunks=load_chunks(plan)
    proofs=boundary_checks(chunks);p1=json.loads(Path(plan['stage1_receipt']['path']).read_text());p1root=Path(plan['stage1_receipt']['path']).parent
    authorities=dict(plan['authorities']);authorities[str(args.plan.resolve())]=args.plan_sha256
    for chunk in chunks:
        authorities.update(chunk['receipt']['authorities']);checked=chunk['checked'];authorities[checked['path']]=checked['sha256']
        resource=Path(chunk['spec']['resource_work'])/'COMPLETE.json';authorities[str(resource.resolve())]=sha(resource)
    authorities.update({str((OWN/n).resolve()):sha(OWN/n) for n in ('aggregate.py','contracts.py')})
    args.out.mkdir();freeze=args.out/'FREEZE.json'
    frozen=dict(schema='lord_r47_clean_chunk_aggregate_freeze/1',source=plan['source'],candidate=plan['candidate'],plan=dict(path=str(args.plan.resolve()),sha256=args.plan_sha256),expected_assembly_recipe_sha256=args.recipe_sha256,chunks=[dict(kind=c['row']['kind'],freeze=c['row']['freeze'],receipt=c['checked'],resource=dict(path=str(Path(c['spec']['resource_work'])/'COMPLETE.json'),sha256=sha(Path(c['spec']['resource_work'])/'COMPLETE.json'))) for c in chunks],out=str(args.out.resolve()),unique_native_phases=565,actual_native_evaluations=578,failed_prefix_reuse=0,sha256=authorities,scope='Offline assembly from fourteen actual clean native jobs; three original R45 plus four original R46 and seven new R47 producers; no single full565 native exit is implied.')
    write(freeze,frozen);verify(authorities)
    geometry=args.out/'geometry';geometry.mkdir();staging=geometry/'durable_surface_rows';staging.mkdir();critical=args.out/'critical_checks';critical.mkdir();(args.out/'source_provenance').mkdir()
    files={};critical_files={};first=json.loads((chunks[0]['root']/'geometry/CAPTURE.json').read_text());allnames=list(first['files'])+list(first['critical_files'])
    for name in allnames:
        if not name.endswith('.npz'):continue
        record=assemble_bank(name,chunks,geometry/name,staging/(name[:-4]+'.npy'))
        (files if name[:-4] in NAMES else critical_files)[name]=record
    for stream,destination in (('POSES_NATIVE.jsonl','POSES.json'),('CONTACTS_NATIVE.jsonl','CONTACTS.json')):
        assemble_stream(stream,chunks,geometry/destination);files[destination]=dict(sha256=sha(geometry/destination),bytes=(geometry/destination).stat().st_size)
    shutil.copy2(chunks[0]['root']/'geometry/ORIGINAL_SOURCE.json',geometry/'ORIGINAL_SOURCE.json');files['ORIGINAL_SOURCE.json']=dict(sha256=sha(geometry/'ORIGINAL_SOURCE.json'),bytes=(geometry/'ORIGINAL_SOURCE.json').stat().st_size)
    owned=[]
    for chunk in chunks:
        c=chunk['spec']['chunk']
        for index in range(c['start'],c['end']+1):
            assert index==len(owned);source=chunk['root']/f'critical_checks/phase_{index:03}.json';shutil.copy2(source,critical/source.name);assert sha(critical/source.name)==sha(source);owned.append(index)
    assert owned==list(range(565))
    for proof in proofs:proof['all_surface_topology_exact_pending']=False;proof['all_surface_topology_exact']=True
    write(args.out/'BOUNDARY_AGGREGATE.json',dict(status='PASS exact thirteen actual overlap contexts across all surfaces/topology/four rigs/source guards',rows=proofs))
    named=('ORIGINAL_STATIC_SIGNATURE.json','KEYED_STATIC_SIGNATURE.json','CURRENT_SOURCE_PROOF.json','ORIGINAL_SOURCE_PRE_FIT.json','PAIRED_ENDPOINT_PROOF.json','SAVED_READBACK.json','TEMPORAL_FAILURES.json','SOURCE_FIDELITY_FAILURES.json','KEYED_TEMPORAL_FAILURES.json','source_provenance/SOURCE_PROVENANCE.json','source_provenance/SOURCE_PROVENANCE.npz','ACTUAL_STATIC_SIGNATURE.json','STATIC_SIGNATURE_COMPARISON.json')
    for name in named:shutil.copy2(chunks[0]['root']/name,args.out/name)
    stats=[json.loads((c['root']/'POINT_EXTRACTION_READBACK.json').read_text()) for c in chunks]
    totals={key:sum(row.get(key,0) for row in stats) for key in ('calls','single_point_exact_attempts','proved_positive_rescues','unproved_preserved','exact_seconds','separation_exact_attempts','proved_disjoint','unproved_separation')}
    totals['maximum_exact_seconds']=max(row['maximum_exact_seconds'] for row in stats)
    write(args.out/'POINT_EXTRACTION_READBACK.json',dict(scope='Fourteen original constructor calibrations and578 actual native samples;565 unique plus13 duplicate contexts. Action-only costs cannot be separated from constructor costs with current instrumentation. No failed physical witnesses reused.',budgets='Unchanged fallback budgets reset per clean native job:10000 attempts,30 cumulative seconds,.5 seconds per attempt. No single30-second aggregate budget is claimed.',totals=totals,chunks=stats))
    capture=dict(status='COMPLETE565 ACTUAL CLEAN-NATIVE-CHUNK AGGREGATE; NO SINGLE FULL565 NATIVE JOB',input=dict(source=p1['source']['path'],source_sha256=p1['source']['sha256'],recipe_sha256=sha(__file__),freeze_sha256=sha(freeze),aggregation=frozen['chunks']),frames=565,durable_actual_rows=565,range=[0,282],step=.5,files=files,critical_files=critical_files,source_saved=False,candidate_saved=False,rendered=False,action_curves_created=True,actual_native_evaluations=578,unique_native_samples=565,limitations='Original unchanged saved keyed action observed across fourteen clean native jobs. Assembly creates no action keys and provides no continuous/swept-volume clearance proof.')
    write(geometry/'CAPTURE.json',capture)
    authorities=dict(authorities);authorities[str(freeze.resolve())]=sha(freeze)
    for path in args.out.rglob('*'):
        if path.is_file() and 'durable_surface_rows' not in path.parts:authorities[str(path.resolve())]=sha(path)
    action=dict(action_id='greeting_r41',actor_scene=p1['candidate']['path'],actor_sha256=p1['candidate']['sha256'],frame_start=0,frame_end=282,fps=60,loop=False,source_motion_provenance=dict(author='Quaternius',library='UAL1 Standard',clip='Idle_Talking_Loop',license='CC0',torso_head_amplitude=.7,left_gesture_amplitude=0,arm_adaptation='Approved two-handed carry preserved; full source-led torso/head address.',verification='565 unique actual keyed phases from fourteen clean original-handle native jobs;13 exact full context overlaps;578 actual evaluations. No failed witness reuse. Actual candidate saved/reopened in G83, unchanged throughout. Aggregate freeze is orchestration provenance, not a single native565 writer.',native_timing='Review0..282@60 only; native table mapping/game timing/export pending.'))
    final=dict(schema='lord_r41_greeting_actor/1',status='COMPLETE_CURRENT_GREETING_CAPELESS_SAVED; CLOTH_MEDIA_AUTHOR_PENDING',source=p1['source'],candidate=p1['candidate'],clock=p1['clock'],active_actions=p1['active_actions'],action=action,native_freeze=dict(path=str(freeze.resolve()),sha256=sha(freeze)),authorities=authorities,preservation=dict.fromkeys(('original_meshes_uv_weights','original_materials','original_action_data','rig_rest_constraints_bindings','original_fists','neutral_wrists_and_native_limits','approved_paired_carry_endpoints'),True),checks=dict(actual_keyed_half_samples=565,range=[0,282],step=.5,source_fidelity_failures=0,dense_temporal_failures=0,keyed_temporal_failures=0,critical_violations=0,saved_reopen=True),stages=dict(mode='FOURTEEN_MIXED_CLEAN_NATIVE_CHUNKS_THEN_OFFLINE_STREAM_ASSEMBLY',provisional=plan['stage1_receipt'],provisional_resource=plan['stage1_resource'],chunks=frozen['chunks'],unique_native_samples=565,actual_native_evaluations=578,duplicate_contexts=13,failed_prefix_reuse=0),limitations='No cloth, multiview author approval, game timing or deployment. Final aggregate is not one native565 process.')
    verify(authorities);assert sha(__file__)==args.recipe_sha256;write(args.out/'ACTOR.json',final)
    print(json.dumps(dict(path=str(args.out/'ACTOR.json'),sha256=sha(args.out/'ACTOR.json'),unique_samples=565,actual_native_samples=578,clean_native_jobs=14)))
if __name__=='__main__':main()
