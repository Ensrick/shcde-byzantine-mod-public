"""Finite exact full-constructor attribution; no poses, GPU draw or cache build."""
import argparse
import cProfile
import hashlib
import json
import marshal
import os
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MAX_OUTPUT=16*1024**2
MAX_JSON=1024**2
MAX_FUNCTIONS=50_000


def sha(path):
    before=path.stat();h=hashlib.sha256()
    with path.open('rb') as stream:
        while block:=stream.read(1024**2):h.update(block)
    after=path.stat()
    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
        raise RuntimeError('Profile source changed while hashing: '+str(path))
    return h.hexdigest()


def publish(path,data):
    partial=path.with_name(path.name+'.partial')
    if path.exists() or partial.exists():raise ValueError('Preserve previous profile evidence')
    with partial.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
    partial.rename(path)


def json_bytes(value):
    data=json.dumps(value,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
    if len(data)>MAX_JSON:raise ValueError('Profile JSON exceeds1MiB')
    return data


class BoundedWriter:
    def __init__(self,stream,limit):self.stream,self.limit,self.bytes=stream,limit,0
    def write(self,data):
        if self.bytes+len(data)>self.limit:raise ValueError('Raw pstats plus construction JSON exceed16MiB')
        count=self.stream.write(data)
        if count!=len(data):raise OSError('Short profile output write')
        self.bytes+=count
        return count


def source_functions(stats,root,header=None):
    header=header or {};prior={}
    for logical,row in header.get('sources',{}).items():prior[str((root/logical).resolve())]=row['sha256']
    for row in header.get('execution_inputs_before_constructor',{}).get('files',[]):
        prior[str((root/row['path']).resolve())]=row['raw_sha256']
    for row in header.get('prepared_cache',{}).get('dependency_manifest',{}).get('files',[]):
        prior[str(Path(row['path']).resolve())]=row['sha256']
    result={};total=0
    names=sorted({str(key[0]) for key in stats})
    if len(names)>256:raise ValueError('Profile source-file population exceeded')
    for filename in names:
        path=Path(filename)
        if filename.startswith(('<','~')) or not path.is_file():
            expected=prior.get(str(path.resolve())) if not filename.startswith(('<','~')) else None
            result[filename]=dict(status='builtin_synthetic_or_unresolved',prior_pin_claimed=expected is not None,
                prior_sha256=expected,prior_pin_matches=False if expected is not None else None)
            continue
        path=path.resolve();size=path.stat().st_size;total+=size
        if size>4*1024**2 or total>32*1024**2:raise ValueError('Profile source-file byte budget exceeded')
        result[filename]=dict(status='hashed_after_constructor',bytes=size,sha256=sha(path),
            logical_path=path.relative_to(root).as_posix() if path.is_relative_to(root) else None,
            prior_pin_claimed=str(path) in prior,prior_sha256=prior.get(str(path)))
        result[filename]['prior_pin_matches']=(result[filename]['sha256']==prior[str(path)]) if str(path) in prior else None
    return result


def summarize(profile,root,header=None):
    profile.create_stats();stats=profile.stats
    if len(stats)>MAX_FUNCTIONS:raise ValueError('Profile function population exceeded')
    rows=[dict(filename=key[0],line=key[1],function=key[2],primitive_calls=value[0],total_calls=value[1],
               self_seconds=value[2],cumulative_seconds=value[3]) for key,value in stats.items()]
    def top(field):return sorted(rows,key=lambda r:(-r[field],r['filename'],r['line'],r['function']))[:40]
    return dict(function_count=len(rows),primitive_calls=sum(v['primitive_calls'] for v in rows),
        total_calls=sum(v['total_calls'] for v in rows),total_self_seconds=sum(v['self_seconds'] for v in rows),
        top40_self=top('self_seconds'),top40_cumulative=top('cumulative_seconds'),top40_count=top('total_calls'),
        source_functions=source_functions(stats,root,header))


def source_function_bookend(rows):
    for filename,row in rows.items():
        if row.get('prior_pin_matches') is False:raise RuntimeError('Measured source differs from pre-constructor pin: '+filename)
        if row['status']=='hashed_after_constructor' and sha(Path(filename))!=row['sha256']:
            raise RuntimeError('Measured source function changed after constructor: '+filename)


def inventory_counts(capture):
    roles={}
    for case in capture.cases.values():roles[case['role']]=roles.get(case['role'],0)+1
    return dict(sources=len(capture.sources),cases=len(capture.cases),roles=roles,
        clones=len(capture.clones),tiles=len(capture.tiles),rows=len(capture.rows))


def native_inventory(capture):
    result=inventory_counts(capture);roles=result['roles']
    if (result['sources']!=170 or result['cases']!=78 or roles.get('shield')!=60
            or result['clones'] or result['tiles'] or result['rows']):
        raise RuntimeError('Exact full170-source/78-case/60-shield constructor without snapshot/draw required')
    return result


def save_construction(out,profile,record,root):
    summary=summarize(profile,root,record.get('header'));record['profile']=summary
    encoded=json_bytes(record)
    partial=out/'CONSTRUCTOR.pstats.partial';target=out/'CONSTRUCTOR.pstats'
    if partial.exists() or target.exists():raise ValueError('Preserve previous raw profile')
    with partial.open('xb') as stream:
        writer=BoundedWriter(stream,MAX_OUTPUT-len(encoded)-MAX_JSON);marshal.dump(profile.stats,writer)
        stream.flush();os.fsync(stream.fileno())
    partial.rename(target)
    publish(out/'CONSTRUCTION.json',encoded)
    return dict(construction_sha256=sha(out/'CONSTRUCTION.json'),pstats_sha256=sha(target),
                pstats_bytes=target.stat().st_size),summary


def run_profile(constructor,args,kwargs,*,out,root,header,execution,close):
    """Only runcall measures the supplied exact callable, args and kwargs."""
    profile=cProfile.Profile();capture=None;error=None;started=time.monotonic()
    try:capture=profile.runcall(constructor,*args,**kwargs)
    except BaseException as failure:error=failure
    elapsed=time.monotonic()-started
    inventory=None
    if capture is not None:
        inventory=inventory_counts(capture)
        try:native_inventory(capture)
        except BaseException as failure:
            if error is None:error=failure
    record=dict(schema='cat-exact-full-constructor-profile/1',state='CONSTRUCTOR_RETURNED_GUARDS_PENDING' if error is None else 'CONSTRUCTOR_OR_INVENTORY_FAILED',
        constructor_returned=capture is not None,
        header=header,constructor_profiled_wall_seconds=elapsed,profiling_overhead_isolated=False,
        actual_inventory=inventory,
        constructor_error=None if error is None else type(error).__name__+': '+str(error)[:2048],
        callable_identity=dict(module=getattr(constructor,'__module__',None),qualname=getattr(constructor,'__qualname__',None)),
        scope='Exact Full constructor only; preparation/final verification outside profiler. Main-thread Python/C-call elapsed attribution; native internals/worker threads not separately profiled. Overhead unisolated; no extrapolated production time.')
    artifacts=summary=None
    try:artifacts,summary=save_construction(out,profile,record,root)
    except BaseException as failure:
        if error is None:error=failure
        else:error.add_note('Profile publication failure: '+str(failure)[:2048])
    guard=None;failures=[]
    try:
        if capture is not None:guard=capture.verify()
    except BaseException as failure:
        failures.append(type(failure).__name__+': '+str(failure)[:2048])
        if error is None:error=failure
    try:execution.verify('after_constructor_profile')
    except BaseException as failure:
        failures.append(type(failure).__name__+': '+str(failure)[:2048])
        if error is None:error=failure
    try:
        close()
    except BaseException as failure:
        failures.append(type(failure).__name__+': '+str(failure)[:2048])
        if error is None:error=failure
    try:
        if summary is not None:source_function_bookend(summary['source_functions'])
    except BaseException as failure:
        failures.append(type(failure).__name__+': '+str(failure)[:2048])
        if error is None:error=failure
    partial=out/'CONSTRUCTOR.pstats.partial'
    result=dict(schema='cat-exact-full-constructor-closure/1',state='CLOSED' if error is None else 'FAILED',
        artifacts=artifacts,inventory=inventory,source_guard=guard,execution_inputs=execution.receipt(),
        construction_header=header if artifacts is None else None,
        incomplete_pstats=dict(file=partial.name,bytes=partial.stat().st_size,complete=False) if partial.exists() else None,
        close_errors=failures,error=None if error is None else type(error).__name__+': '+str(error)[:2048],
        rgb_rendered=False,snapshot_executed=False,installed=False)
    try:publish(out/'RESULT.json',json_bytes(result))
    except BaseException as failure:
        if error is None:error=failure
        else:error.add_note('Closure receipt failure: '+str(failure)[:2048])
    if error is not None:raise error
    return result


def refuse_discovery():raise RuntimeError('Constructor profile requires a prepared cache HIT; cold discovery refused')


def main():
    parser=argparse.ArgumentParser()
    for name in ('start-token','out','scratch'):parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--source-ref',required=True)
    parser.add_argument('--action',default='lance_walk')
    parser.add_argument('--cache',type=Path,default=ROOT/'_work/cataphract-fast-export-20261102/prepared/references.cpr')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,str(HERE))
    import assembly_probe as assembly
    budget=assembly.await_budget(args.start_token)
    if budget>4*1024**3:raise RuntimeError('Constructor profiler requires a hard Job cap at most4GiB')
    sources=assembly.committed_sources(args.source_ref);owned={}
    for path in (Path(__file__).resolve(),HERE/'execution_inputs.py'):
        logical=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        canonical=subprocess.check_output(['git','-C',str(ROOT),'show',args.source_ref+':'+logical],creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b'\r\n',b'\n')!=canonical:raise RuntimeError('Uncommitted constructor profiler helper: '+logical)
        owned[logical]=raw;sources[logical]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    out,scratch=args.out.resolve(),args.scratch.resolve();work=(ROOT/'_work').resolve()
    native_work=work/'cataphract-full-variants-20261028'
    if (out==work or not out.is_relative_to(work) or scratch==native_work or not scratch.is_relative_to(native_work)
            or out==scratch or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or not args.cache.resolve().is_relative_to(work/'cataphract-fast-export-20261102')):
        raise ValueError('Separate owned constructor output/scratch/cache paths required')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()) or (scratch.exists() and any(scratch.iterdir())):raise ValueError('Preserve previous profile/scratch evidence')
    from execution_inputs import ExecutionInputs
    execution=ExecutionInputs(ROOT,args.source_ref,args.action)
    import bpy
    import selective
    from source_refs import load_prepared
    loadout=sys.modules['loadout']
    began=time.monotonic()
    prepared,preparation=load_prepared(args.cache,ROOT,loadout,discovery_context_factory=refuse_discovery)
    preparation_wall=time.monotonic()-began
    if preparation.get('hit') is not True:raise RuntimeError('Constructor profiler requires actual cache HIT')
    catalog=json.loads((assembly.FROZEN/'inputs.json').read_text())
    item=next(v for v in catalog['actions'] if v['action']==args.action)
    Full=assembly.full_capture_class(selective.staged)
    header=dict(source_ref=args.source_ref,sources=sources,hard_job_bytes=budget,action=args.action,
        prepared_cache=preparation,preparation_wall_seconds=preparation_wall,execution_inputs_before_constructor=execution.receipt(),
        blender_version=bpy.app.version_string,blender_build=str(bpy.app.build_hash))
    def close():
        execution.verify('final_source_bookend')
        if assembly.committed_sources(args.source_ref)!={k:v for k,v in sources.items() if k not in owned}:
            raise RuntimeError('Constructor profiling helper closure changed')
        if any((ROOT/k).read_bytes()!=raw for k,raw in owned.items()):raise RuntimeError('Constructor profiler source changed')
    result=run_profile(Full,(item,scratch),dict(prepared=prepared),out=out,root=ROOT,
        header=header,execution=execution,close=close)
    print(json.dumps(dict(state=result['state'],construction=str(out/'CONSTRUCTION.json'),raw_pstats=str(out/'CONSTRUCTOR.pstats'))),flush=True)


if __name__=='__main__':main()
