"""Isolated committed-source codec regression and fixed-corpus RAM measurements.

No game, Unity, Blender, installer, GPU operation or source-bank copy. The old
production sources differ only in their namespace. Inputs are authenticated
before/after; child-only environment settings and owned Job limits are retained.
"""
import argparse
import ctypes
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import winreg

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT/'_work/cataphract-fast-export-20261102/packed-layer-regression'
PRODUCTION = 'runtime/cataphract-test/full-variants-v1/'
BASELINE = 'b3b3269eddacc85091784d0eda7616125e156d7b'
EXPECTED = {
    'NativeLayer.cs':'9b6c8352512b09078f789847b6c603517484b13027b65e9223c0e415bb17463b',
    'NativeAssets.cs':'3c9083e78e8c5259beb858c13566295a59df05c1ba156574d5852677b2db45a0',
    'AppearanceState.cs':'1a049db7494c380338d42ecc06a121c9ea761df4d9a3c80c4c40b705552fc2c7'}
GIB = 2**30


def need(value, message):
    if not value: raise RuntimeError(message)


def hash_bytes(raw): return hashlib.sha256(raw).hexdigest()


def pin(path):
    path = Path(path)
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(2**20), b''): digest.update(block)
    return dict(path=str(path.resolve()), bytes=path.stat().st_size, sha256=digest.hexdigest())


def write(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()
    need(len(raw) <= 2*2**20, 'Bounded result required')
    Path(path).write_bytes(raw)


def registry():
    result = []
    for hive, path in ((winreg.HKEY_CURRENT_USER, 'Environment'),
            (winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')):
        with winreg.OpenKey(hive, path) as key:
            for name in ('Path','DOTNET_ADD_GLOBAL_TOOLS_TO_PATH','DOTNET_GENERATE_ASPNET_CERTIFICATE'):
                try:
                    value, kind = winreg.QueryValueEx(key, name)
                    result.append(dict(hive=str(hive), name=name, type=kind, sha256=hash_bytes(str(value).encode())))
                except FileNotFoundError:
                    result.append(dict(hive=str(hive), name=name, type=None, sha256=None))
    return result


def git_blob(ref, relative):
    return subprocess.check_output(['git','-C',str(ROOT),'show',ref+':'+relative],timeout=15)


def source_input(relative, args):
    raw = (ROOT/relative).read_bytes()
    if args.source_ref:
        need(raw.replace(b'\r\n',b'\n') == git_blob(args.source_ref, relative),
             'Working source differs from committed harness input: '+relative)
    return raw.replace(b'\r\n',b'\n')


def input_corpus(manifest):
    manifest = Path(manifest).resolve()
    need(manifest.is_file() and manifest.stat().st_size <= 8*2**20, 'Bounded actual manifest required')
    value = json.loads(manifest.read_text())
    need(value['schema'] == 'cat-low-memory-packets/1' and value['synthetic'] is False,
         'Retained actual manifest required')
    root = Path(value['directory']).resolve()
    need(len(value['packets']) == 640, 'Complete640 packet corpus required')
    pins = [pin(manifest)]
    for row in value['packets']:
        path = (root/row['file']).resolve()
        need(path.is_relative_to(root) and path != root, 'Packet escapes source root')
        actual = pin(path)
        need(actual['bytes'] == row['bytes'] and actual['sha256'] == row['sha256'], 'Retained packet changed')
        pins.append(actual)
    need(len({p['path'].casefold() for p in pins}) == 641, 'Corpus contains file aliases')
    return pins


def run_child(command, out, env, *, timeout, token=None):
    # Reuse the existing exact hard-Job/affinity implementation, never its
    # Blender launcher or admission policy. No shared source helper is edited.
    path = ROOT/'runtime/cataphract-fast-export-20261102/supervise.py'
    spec = importlib.util.spec_from_file_location('packed_layer_owned_job', path)
    support = importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
    helper_paths = {path,Path(support.support.__file__),Path(support.support.LEGACY),
        Path(sys.modules[support.MemoryProbe.__module__].__file__)}
    helper_pins = [pin(p) for p in sorted(helper_paths)]
    probe = support.MemoryProbe()
    first = probe.snapshot()
    need(first['scopeProcessCount'] >= 100, 'Actual host memory scope unavailable')
    need(all(first[k] >= 5*GIB for k in ('availablePhysical','processAvailableCommit','systemAvailableCommit')),
         'OneGiB owned-job plus unchanged4GiB physical/commit reserves required')
    need(not out.exists(), 'Preserve prior child output')
    out.mkdir()
    log = out/'stdout.log'
    result = dict(command=command, hardJobCommitLimitBytes=GIB, reserveBytes=4*GIB,
        affinity=20480, timeoutSeconds=timeout, initialMemory=first, stopReason=None,supportSourcesBefore=helper_pins)
    child = job = None
    began = time.monotonic()
    try:
        job = support.CappedJob(GIB)
        with log.open('xb') as stream:
            child = subprocess.Popen(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            job.assign(child)
            result['pid'] = child.pid
            result['jobBeforeStart'] = job.usage()
            if token is not None:
                write(token,dict(pid=child.pid, issuedUtc=datetime.now(timezone.utc).isoformat()))
            minimum = {key:first[key] for key in ('availablePhysical','processAvailableCommit','systemAvailableCommit')}
            while child.poll() is None:
                sample = probe.snapshot()
                for key in minimum: minimum[key] = min(minimum[key],sample[key])
                if time.monotonic()-began > timeout: result['stopReason']='timeout'
                elif sample['scopeProcessCount'] < 100: result['stopReason']='host-scope-lost'
                elif any(sample[k] < 4*GIB for k in minimum): result['stopReason']='memory-reserve'
                elif log.stat().st_size > 8*2**20: result['stopReason']='log-cap'
                if result['stopReason'] is not None: break
                time.sleep(.1)
            if result['stopReason'] is not None and child.poll() is None:
                job.close();job=None
            result['exitCode']=child.wait(timeout=15)
            result['minimumMemory']=minimum
            if job is not None:result['finalJob']=job.usage()
    finally:
        if job is not None:job.close()
        if child is not None and child.poll() is None:
            child.terminate();child.wait(timeout=15)
        result['seconds']=time.monotonic()-began
        if log.exists():result['log']=pin(log)
        result['supportSourcesAfter'] = [pin(p) for p in sorted(helper_paths)]
        result['supportSourcesUnchanged'] = result['supportSourcesAfter'] == helper_pins
        write(out/'PROCESS.json',result)
    need(result['supportSourcesUnchanged'], 'Resource-guard support source changed during child')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--manifest',type=Path,default=ROOT/'_work/cataphract-fast-export-20261102/bank_reference_lance_walk96_20261103/manifest.json')
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--source-ref')
    group.add_argument('--diagnostic-worktree',action='store_true')
    parser.add_argument('--candidate-ref',help='Explicit historical candidate for a baseline RED control')
    parser.add_argument('--steps',default='synthetic,regression,old-memory,new-memory')
    args=parser.parse_args()
    for ref in (args.source_ref,args.candidate_ref):
        need(ref is None or re.fullmatch('[0-9a-f]{40}',ref), 'Full40-character committed ref required')
    steps=args.steps.split(',')
    need(steps and len(steps)==len(set(steps)) and all(s in ('synthetic','regression','old-memory','new-memory') for s in steps), 'Explicit finite unique steps required')
    out=args.out.resolve()
    need(out.is_relative_to(WORK.resolve()) and out!=WORK.resolve() and not out.exists(), 'Fresh owned numeric output required')
    out.mkdir(parents=True)
    before=registry();write(out/'ENVIRONMENT_BEFORE.json',before)
    result=dict(schema='cat-packed-layer-run/1',passed=False,
        qualification='WORKTREE_DIAGNOSTIC_NOT_QUALIFIED' if args.diagnostic_worktree else 'COMMITTED_SOURCE_OFFLINE_ONLY',
        source_ref=args.source_ref,candidate_ref=args.candidate_ref or args.source_ref,baseline_ref=BASELINE,
        steps=[],errors=[],gameLaunched=False,installed=False,nativeGpu=False)
    try:
        inputs=input_corpus(args.manifest);write(out/'INPUT_BEFORE.json',inputs)
        source=out/'source';source.mkdir();baseline=source/'baseline';candidate=source/'candidate';baseline.mkdir();candidate.mkdir()
        exports={}
        for name in ('Program.cs','PackedLayerChecks.csproj','run_checks.py'):
            relative=(HERE/name).relative_to(ROOT).as_posix();raw=source_input(relative,args)
            (source/name).write_bytes(raw);exports['harness/'+name]=dict(bytes=len(raw),sha256=hash_bytes(raw),source=relative)
        for name,expected in EXPECTED.items():
            relative=PRODUCTION+name;old=git_blob(BASELINE,relative)
            need(hash_bytes(old)==expected,'Frozen baseline production source changed')
            need(old.count(b'namespace ByzantineCataphractVariants')==1,'Exactly one baseline namespace declaration required')
            changed=old.replace(b'namespace ByzantineCataphractVariants',b'namespace OriginalCataphractVariants')
            (baseline/name).write_bytes(changed)
            raw=git_blob(args.candidate_ref,relative) if args.candidate_ref else source_input(relative,args)
            (candidate/name).write_bytes(raw)
            exports['baseline/'+name]=dict(bytes=len(changed),sha256=hash_bytes(changed),original_sha256=expected,
                sole_change='namespace ByzantineCataphractVariants -> OriginalCataphractVariants')
            exports['candidate/'+name]=dict(bytes=len(raw),sha256=hash_bytes(raw),source=relative)
        write(out/'SOURCE_EXPORT.json',exports)
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
            DOTNET_CLI_TELEMETRY_OPTOUT='1',MSBUILDDISABLENODEREUSE='1')
        temp=out/'temp';temp.mkdir();env.update(TEMP=str(temp),TMP=str(temp))
        dotnet=shutil.which('dotnet');need(dotnet,'Existing dotnet tool required')
        command=[dotnet,'build',str(source/'PackedLayerChecks.csproj'),'-c','Release','--nologo',
            '--disable-build-servers','/m:1','/nodeReuse:false','-p:UseSharedCompilation=false',
            '-p:BaselineRoot='+str(baseline),'-p:CandidateRoot='+str(candidate),
            '-p:BaseIntermediateOutputPath='+str(out/'obj')+os.sep,'-p:OutputPath='+str(out/'bin')+os.sep]
        build=run_child(command,out/'build',env,timeout=180)
        result['build']=build
        need(build.get('exitCode')==0 and build['stopReason'] is None,'Build failed; preserve child log')
        dll=out/'bin/PackedLayerChecks.dll';result['dll']=pin(dll)
        for step in steps:
            token=out/(step+'.START.json');numeric=out/(step+'.json')
            child=run_child([dotnet,str(dll),'--mode',step,'--manifest',str(args.manifest.resolve()),
                '--out',str(numeric),'--start-token',str(token)],out/step,env,timeout=600,token=token)
            result['steps'].append(dict(mode=step,process=child,numeric=pin(numeric) if numeric.exists() else None))
            need(child.get('exitCode')==0 and child['stopReason'] is None,'Numeric control failed; preserve exact output')
            need(json.loads(numeric.read_text())['passed'] is True,'Numeric result failed')
        after_inputs=input_corpus(args.manifest);need(inputs==after_inputs,'Input corpus changed during checks')
        write(out/'INPUT_AFTER.json',after_inputs)
        for relative,expected in exports.items():
            p=source/relative.replace('harness/','')
            need(p.is_file() and p.stat().st_size==expected['bytes'] and pin(p)['sha256']==expected['sha256'], 'Export changed during checks')
        need(pin(dll)==result['dll'],'Executable changed during checks')
        result['passed']=True
    except BaseException as error:
        result['errors'].append(repr(error))
    finally:
        after=registry();write(out/'ENVIRONMENT_AFTER.json',after)
        result['persistent_environment_values_types_unchanged']=before==after
        if before!=after:result['passed']=False;result['errors'].append('Persistent environment changed; no stale snapshot restored')
        result['total_output_file_bytes']=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
        if result['total_output_file_bytes']>64*2**20:result['passed']=False;result['errors'].append('Owned numeric output exceeds64MiB')
        write(out/'RESULT.json',result)
    print(json.dumps(dict(out=str(out),passed=result['passed'],errors=result['errors'])))
    if not result['passed']:raise SystemExit(1)


if __name__=='__main__':main()
