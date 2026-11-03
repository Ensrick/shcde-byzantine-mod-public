"""Default-OFF finite metadata experiment against the original native oracle."""
import argparse
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MAX_JSON=16*1024**2


def read_json(path):
    before=path.stat()
    if not 0<before.st_size<=MAX_JSON:raise ValueError('Bounded oracle JSON required')
    raw=path.read_bytes();after=path.stat()
    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Oracle changed during read')
    return json.loads(raw),dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def normalized_key(key):
    return dict(sha256=key[0],size=list(key[1]),channels=key[2],is_float=key[3],
        colorspace=key[4],alpha_mode=key[5],use_view_as_render=key[6])


def compare_named(capture,native,images,oracle,result):
    observation=oracle['observation'];rows=observation['rows']
    names={pointer:row['name'] for pointer,row in rows.items()}
    if len(set(names.values()))!=len(names):raise ValueError('Original oracle image names are not unique')
    actual_images={str(image.as_pointer()):image for image in images}
    by_name={image.name:image for image in actual_images.values()}
    expected_keys={names[p]:v['native'] for p,v in observation['native_keys'].items()}
    actual_keys={actual_images[str(p)].name:normalized_key(key) for p,key in capture.images.keys.items()}
    expected_canonical={names[key.rsplit(':',1)[1]]:names[str(pointer)]
                        for key,pointer in observation['canonical_bindings'].items()}
    actual_canonical={actual_images[str(p)].name:capture.images.canonical[key].name for p,key in capture.images.keys.items()}
    expected_sha={names[p]:v['original_digest'] for p,v in observation['source_hashes'].items()}
    actual_sha={name:native.sha_image(by_name[name]) for name in expected_sha}
    expected_bindings=sorted((v['material'],v['node'],names[str(v['image'])]) for v in result['actual_native_bindings'])
    actual_bindings=sorted((m.name,n.name,n.image.name) for m in capture.materials.values()
        for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image is not None)
    def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
    mismatches={kind:[name for name in sorted(set(a)|set(b)) if name not in a or name not in b or not equal(a[name],b[name])][:8]
        for kind,a,b in [('keys',expected_keys,actual_keys),('canonical',expected_canonical,actual_canonical),('sha',expected_sha,actual_sha)]}
    return dict(keys_exact=equal(expected_keys,actual_keys),canonical_names_exact=equal(expected_canonical,actual_canonical),
        source_digests_exact=equal(expected_sha,actual_sha),material_image_names_exact=expected_bindings==actual_bindings,
        key_names=len(actual_keys),source_names=len(actual_sha),material_image_bindings=len(actual_bindings),mismatches=mismatches)


def exercise(Full,item,scratch,prepared,*,native,images,oracle,result,scope,comparison_context=nullcontext):
    stages={};started=time.monotonic();capture=Full(item,scratch,prepared=prepared)
    stages['constructor_seconds']=time.monotonic()-started
    stages['after_constructor_metadata']=scope.report() if scope else None
    error=None;guard_before=guard_after=None;comparison={};failures=[]
    before=time.monotonic()
    try:guard_before=capture.verify()
    except BaseException as failure:failures.append(str(failure));error=failure
    stages['guard_before_seconds']=time.monotonic()-before
    before=time.monotonic()
    try:
        with comparison_context():comparison=compare_named(capture,native,images(),oracle,result)
    except BaseException as failure:failures.append(str(failure));error=error or failure
    stages['comparison_seconds']=time.monotonic()-before
    before=time.monotonic()
    try:guard_after=capture.verify()
    except BaseException as failure:failures.append(str(failure));error=error or failure
    stages['guard_after_seconds']=time.monotonic()-before
    checks=dict(guards_equal=guard_before==guard_after,guard_matches_original_reference=guard_before==result['source_guard'],
        **{key:comparison.get(key,False) for key in ('keys_exact','canonical_names_exact','source_digests_exact','material_image_names_exact')})
    return capture,dict(stages=stages,checks=checks,comparison=comparison,source_guard_before=guard_before,
        source_guard_after=guard_after,failures=failures),error


def main():
    parser=argparse.ArgumentParser()
    for name in ('start-token','out','scratch','oracle'):parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--source-ref',required=True)
    parser.add_argument('--enable-fast-metadata',action='store_true',default=False)
    parser.add_argument('--cache',type=Path,default=ROOT/'_work/cataphract-fast-export-20261102/prepared/references.cpr')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,str(HERE))
    import assembly_probe as assembly
    budget=assembly.await_budget(args.start_token)
    if budget>3*1024**3:raise RuntimeError('Metadata worker requires a hard whole-Job cap at most3GiB')
    sources=assembly.committed_sources(args.source_ref);owned={}
    for name in ('image_metadata_probe.py','native_image_metadata.py','image_headers.py','execution_inputs.py','constructor_profile.py'):
        path=HERE/name;logical=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        canonical=subprocess.check_output(['git','-C',str(ROOT),'show',args.source_ref+':'+logical],creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b'\r\n',b'\n')!=canonical:raise RuntimeError('Uncommitted metadata helper: '+logical)
        owned[logical]=raw;sources[logical]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    out,scratch,reference=args.out.resolve(),args.scratch.resolve(),args.oracle.resolve();work=(ROOT/'_work').resolve()
    native_work=work/'cataphract-full-variants-20261028'
    if (out==work or not out.is_relative_to(work) or scratch==native_work or not scratch.is_relative_to(native_work)
            or out==scratch or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or not reference.is_relative_to(work) or not args.cache.resolve().is_relative_to(work/'cataphract-fast-export-20261102')):
        raise ValueError('Separate owned metadata paths and in-project oracle/cache required')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()) or (scratch.exists() and any(scratch.iterdir())):raise ValueError('Preserve prior metadata experiment')
    from execution_inputs import ExecutionInputs
    execution=ExecutionInputs(ROOT,args.source_ref,'lance_walk')
    import constructor_profile as profile
    import native_image_metadata as metadata
    import image_headers as headers
    oracle,oracle_file=read_json(reference);original_result,result_file=read_json(reference.with_name('RESULT.json'))
    catalog=metadata.QualifiedMetadata.from_oracle(oracle,original_result)
    import bpy
    import selective
    from source_refs import load_prepared
    loadout=sys.modules['loadout'];native=loadout.n
    prepared,preparation=load_prepared(args.cache,ROOT,loadout,discovery_context_factory=profile.refuse_discovery)
    if preparation.get('hit') is not True:raise RuntimeError('Actual prepared cache HIT required')
    cache=selective.staged.efficient.speed_capture.cache
    if (Path(native.sha_image.__code__.co_filename).resolve()!=ROOT/'art/cataphract/review/relaxed_idle_r109/native.py'
            or Path(cache.Images.image.__code__.co_filename).resolve()!=assembly.FROZEN/'image_reuse.py'):
        raise RuntimeError('Original native image functions required before metadata scope')
    item=next(v for v in json.loads((assembly.FROZEN/'inputs.json').read_text())['actions'] if v['action']=='lance_walk')
    Full=assembly.full_capture_class(selective.staged)
    identity=lambda:(bpy.data.filepath,tuple((s.name,int(s.as_pointer())) for s in bpy.data.scenes))
    decoder=(bpy.app.version_string,bpy.app.build_hash.hex())
    scope=metadata.NativeImageMetadataScope(native,cache.Images,headers,catalog,decoder=decoder,identity=identity) if args.enable_fast_metadata else None
    original_functions=(native.sha_image,cache.Images.image)
    report={};capture=None;error=None
    try:
        context=scope if scope else nullcontext()
        with context:
            capture,report,error=exercise(Full,item,scratch,prepared,native=native,images=lambda:list(bpy.data.images),
                oracle=oracle,result=original_result,scope=scope,
                comparison_context=lambda:cache.policy.ScopedImageBuffers(native,cache.Images))
    except BaseException as failure:
        if error is None:error=failure
        else:error.add_note('Metadata scope close error: '+str(failure))
    close_errors=[]
    try:execution.verify('after_metadata_experiment')
    except BaseException as failure:close_errors.append(str(failure));error=error or failure
    try:
        if assembly.committed_sources(args.source_ref)!={k:v for k,v in sources.items() if k not in owned}:
            raise RuntimeError('Metadata assembly helpers changed')
        if any((ROOT/k).read_bytes()!=raw for k,raw in owned.items()):raise RuntimeError('Metadata producer changed')
        if profile.sha(reference)!=oracle_file['sha256'] or profile.sha(reference.with_name('RESULT.json'))!=result_file['sha256']:
            raise RuntimeError('Original oracle changed')
    except BaseException as failure:close_errors.append(str(failure));error=error or failure
    restored=(native.sha_image is original_functions[0] and cache.Images.image is original_functions[1])
    inventory=None
    try:
        if capture is not None:inventory=profile.native_inventory(capture)
    except BaseException as failure:close_errors.append(str(failure));error=error or failure
    checks=report.get('checks',{});checks['helpers_restored']=restored
    if (not report or not all(checks.values())) and error is None:error=RuntimeError('Named metadata/source equivalence incomplete')
    if scope and (not scope.sha_fast or not scope.key_fast) and error is None:
        error=RuntimeError('Enabled metadata scope did not exercise both source and key fastpaths')
    output=dict(schema='cat-native-image-metadata-experiment/1',state='CLOSED' if error is None else 'FAILED',
        enabled=args.enable_fast_metadata,source_ref=args.source_ref,sources=sources,hard_job_bytes=budget,
        oracle_path=str(reference),oracle_file=oracle_file,oracle_result_file=result_file,preparation=preparation,
        reference_constructor_observed_seconds=oracle['constructor_observed_seconds'],
        reference_timing_is_clean_ab_control=False,original_oracle_had_observation_overhead=True,
        inventory=inventory,experiment=report,metadata=scope.report() if scope else None,
        execution_inputs=execution.receipt(),close_errors=close_errors,error=None if error is None else type(error).__name__+': '+str(error),
        renderer_or_runtime_promoted=False,render_calls=0,installed=False)
    data=json.dumps(output,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
    if len(data)>MAX_JSON:raise ValueError('Metadata experiment JSON exceeds16MiB')
    try:profile.publish(out/'RESULT.json',data)
    except BaseException as failure:
        if error is None:error=failure
        else:error.add_note('Metadata result publication error: '+str(failure))
    if error is not None:raise error
    print(json.dumps(dict(state='CLOSED',enabled=args.enable_fast_metadata,result=str(out/'RESULT.json'))),flush=True)


if __name__=='__main__':main()
