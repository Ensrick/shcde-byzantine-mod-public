"""Committed, file-only shared-cache checks; no game, GPU or installer.

Reuses the unchanged packed-harness Job/environment collector. Full test banks
are explicitly synthetic/hybrid, bounded, authenticated and reusable across
cohorts rather than duplicated. All production C# is compiled from its exact
committed export; the historical reference changes only its namespace.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
WORK=ROOT/'_work/cataphract-fast-export-20261102/shared-layer-cache-regression'
BASE='runtime/cataphract-test/full-variants-v1/'
PACKED=ROOT/(BASE+'packed-layer-checks/run_checks.py')
OWN=('SharedCacheChecks.csproj','Program.cs','KernelChecks.cs','IntegrationChecks.cs',
    'FrameLifecycleChecks.cs','UnityBoundary.cs','run_checks.py','fixtures.py','test_fixtures.py','test_runner.py')
STEPS=('kernel','tiny','lifecycle','shadow-reuse','compare','old-memory','shared-memory')


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def fixture_pins(helper,info,pin):
    """Verify exact complete metadata, chunk/index hashes and generated domain."""
    result=[];seen={}
    for kind,label in (('tiny','SYNTHETIC_COMPLETE_TINY_CATV1'),('hybrid','HYBRID_COMPLETE_TEST_CATV1')):
        value=info[kind];root=Path(value['root']).resolve();helper._verify_tree(root)
        marker=json.loads((root/'FIXTURE.json').read_text())
        if marker['classification']!=label or marker['installable'] or marker['actual_art_complete']:
            raise ValueError('Fixture classification changed')
        catalog=pin(root/'catalog.tsv')
        if catalog['sha256']!=value['catalog_sha256'] or (root/'catalog.sha256').read_text().strip()!=catalog['sha256']:
            raise ValueError('Fixture catalog changed')
        actions=banks=0
        for line in (root/'catalog.tsv').read_text().splitlines():
            p=line.split('\t')
            if p[0]=='A':actions+=1
            elif p[0]=='B':
                banks+=1
                for suffix,length,digest in (('',int(p[3]),p[4]),('.idx',int(p[5]),p[6])):
                    path=root/p[1]/(p[2]+'.bin'+suffix);stat=path.stat();identity=(stat.st_dev,stat.st_ino)
                    if identity not in seen:seen[identity]=pin(path)
                    actual=seen[identity]
                    if actual['bytes']!=length or actual['sha256']!=digest:raise ValueError('Fixture data/index changed')
            elif p[0]!='CATV1':raise ValueError('Unknown fixture row')
        if actions!=17 or banks!=1360:raise ValueError('Incomplete fixture metadata')
        for path in sorted(root.rglob('*')):
            if path.is_file():
                stat=path.stat();identity=(stat.st_dev,stat.st_ino)
                if identity not in seen:seen[identity]=pin(path)
                result.append(dict(fixture=kind,file=path.relative_to(root).as_posix(),bytes=stat.st_size,sha256=seen[identity]['sha256']))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-ref',required=True)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--steps',default=','.join(STEPS))
    parser.add_argument('--reuse-fixture',type=Path)
    parser.add_argument('--manifest',type=Path,default=ROOT/'_work/cataphract-fast-export-20261102/bank_reference_lance_walk96_20261103/manifest.json')
    args=parser.parse_args()
    if not re.fullmatch('[0-9a-f]{40}',args.source_ref):raise ValueError('Full committed40-character source ref required')
    steps=args.steps.split(',')
    if not steps or len(set(steps))!=len(steps) or any(s not in STEPS for s in steps):raise ValueError('Known unique bounded steps required')
    out=args.out.resolve()
    if not out.is_relative_to(WORK.resolve()) or out==WORK.resolve() or out.exists():raise ValueError('Fresh owned output required')
    packed=load('shared_cache_unchanged_resource_collector',PACKED)
    helper=load('shared_cache_verified_fixture_builder',HERE/'fixtures.py')
    harness_inputs={}
    # Authenticate every executed helper before creating the output directory.
    for path in [HERE/name for name in OWN]+[PACKED]:
        relative=path.relative_to(ROOT).as_posix();raw=path.read_bytes().replace(b'\r\n',b'\n')
        if raw!=packed.git_blob(args.source_ref,relative):raise ValueError('Uncommitted harness/helper: '+relative)
        harness_inputs[relative]=packed.pin(path)
    out.mkdir(parents=True)
    before=packed.registry();packed.write(out/'ENVIRONMENT_BEFORE.json',before)
    result=dict(schema='cat-shared-cache-run/1',passed=False,source_ref=args.source_ref,baseline_ref=packed.BASELINE,
        errors=[],steps=[],harness_inputs=harness_inputs,gameLaunched=False,nativeGpu=False,installed=False)
    try:
        originals=packed.input_corpus(args.manifest);packed.write(out/'ORIGINAL_INPUT_BEFORE.json',originals)
        if args.reuse_fixture:
            path=args.reuse_fixture.resolve()
            if not path.is_relative_to(WORK.resolve()) or path.is_relative_to(out):raise ValueError('Reuse only prior owned verified fixture')
            raw=path.read_bytes()
            if not 0<len(raw)<=2*2**20:raise ValueError('Bounded reused fixture summary required')
            result['reused_fixture_summary']=dict(path=str(path),bytes=len(raw),sha256=packed.hash_bytes(raw));info=json.loads(raw)
            if not info['complete'] or info['installable'] or not info['source_unchanged']:raise ValueError('Unqualified fixture summary')
        else:
            info=helper.build(out/'tiny',out/'hybrid',args.manifest)
            packed.write(out/'FIXTURE_BUILD.json',info)
        result['fixtures']={k:info[k] for k in ('tiny','hybrid','allocation','estimate')}
        pins=fixture_pins(helper,info,packed.pin);packed.write(out/'FIXTURE_BEFORE.json',pins)
        source=out/'source';baseline=source/'baseline';candidate=source/'candidate';baseline.mkdir(parents=True);candidate.mkdir()
        exports={}
        for name in OWN:
            raw=(HERE/name).read_bytes().replace(b'\r\n',b'\n');(source/name).write_bytes(raw)
            exports['harness/'+name]=dict(bytes=len(raw),sha256=packed.hash_bytes(raw))
        for name,expected in packed.EXPECTED.items():
            old=packed.git_blob(packed.BASELINE,BASE+name)
            if packed.hash_bytes(old)!=expected or old.count(b'namespace ByzantineCataphractVariants')!=1:raise ValueError('Frozen baseline changed')
            renamed=old.replace(b'namespace ByzantineCataphractVariants',b'namespace OriginalCataphractVariants');(baseline/name).write_bytes(renamed)
            exports['baseline/'+name]=dict(bytes=len(renamed),sha256=packed.hash_bytes(renamed),original_sha256=expected,sole_change='Namespace isolation')
        for name in ('NativeLayer.cs','NativeAssets.cs','AppearanceState.cs','FrameCache.cs'):
            raw=packed.git_blob(args.source_ref,BASE+name)
            if (ROOT/BASE/name).read_bytes().replace(b'\r\n',b'\n')!=raw:raise ValueError('Uncommitted candidate: '+name)
            if name in ('NativeLayer.cs','AppearanceState.cs') and packed.hash_bytes(raw)!=packed.EXPECTED[name]:raise ValueError('Decoder/compositor/appearance changed; sharing must be isolated')
            (candidate/name).write_bytes(raw);exports['candidate/'+name]=dict(bytes=len(raw),sha256=packed.hash_bytes(raw))
        packed.write(out/'SOURCE_EXPORT.json',exports)
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
            DOTNET_CLI_TELEMETRY_OPTOUT='1',MSBUILDDISABLENODEREUSE='1')
        temp=out/'temp';temp.mkdir();env.update(TEMP=str(temp),TMP=str(temp))
        dotnet=shutil.which('dotnet')
        if not dotnet:raise ValueError('Existing dotnet required')
        command=[dotnet,'build',str(source/'SharedCacheChecks.csproj'),'-c','Release','--nologo','--disable-build-servers',
            '/m:1','/nodeReuse:false','-p:UseSharedCompilation=false','-p:BaselineRoot='+str(baseline),'-p:CandidateRoot='+str(candidate),
            '-p:BaseIntermediateOutputPath='+str(out/'obj')+os.sep,'-p:OutputPath='+str(out/'bin')+os.sep]
        build=packed.run_child(command,out/'build',env,timeout=180);result['build']=build
        if build.get('exitCode')!=0 or build['stopReason'] is not None:raise RuntimeError('Build failed; preserve exact log')
        dll=out/'bin/SharedCacheChecks.dll';result['dll']=packed.pin(dll)
        for step in steps:
            token=out/(step+'.START.json');numeric=out/(step+'.json')
            child=packed.run_child([dotnet,str(dll),'--mode',step,'--tiny',info['tiny']['root'],'--hybrid',info['hybrid']['root'],
                '--out',str(numeric),'--start-token',str(token)],out/('check-'+step),env,timeout=600,token=token)
            result['steps'].append(dict(mode=step,process=child,numeric=packed.pin(numeric) if numeric.exists() else None))
            if child.get('exitCode')!=0 or child['stopReason'] is not None or not json.loads(numeric.read_text())['passed']:
                raise RuntimeError('Actual control failed; preserve exact result')
        if all(name in steps for name in ('old-memory','shared-memory')):
            a=json.loads((out/'old-memory.json').read_text())['result'];b=json.loads((out/'shared-memory.json').read_text())['result']
            if [w['OutputSha256'] for w in a['workers']]!=[w['OutputSha256'] for w in b['workers']]:raise ValueError('Actual workload output digests differ')
            result['fixed_workload_outputs_exact']=True
        final=fixture_pins(helper,info,packed.pin)
        if final!=pins:raise ValueError('Generated fixture changed during controls')
        packed.write(out/'FIXTURE_AFTER.json',final)
        if packed.input_corpus(args.manifest)!=originals:raise ValueError('Original corpus changed during controls')
        result['original_641_inputs_unchanged']=True
        for relative,expected in exports.items():
            path=source/relative.replace('harness/','')
            if packed.pin(path)['sha256']!=expected['sha256']:raise ValueError('Source export changed')
        if packed.pin(dll)!=result['dll']:raise ValueError('Executable changed')
        for relative,expected in harness_inputs.items():
            if packed.pin(ROOT/relative)!=expected:raise ValueError('Executed harness/helper source changed')
        if args.reuse_fixture and packed.pin(args.reuse_fixture)!=result['reused_fixture_summary']:
            raise ValueError('Reused fixture summary changed after bounded parse')
        result['passed']=True
    except BaseException as error:result['errors'].append(repr(error))
    finally:
        after=packed.registry();packed.write(out/'ENVIRONMENT_AFTER.json',after)
        result['persistent_environment_values_types_unchanged']=before==after
        if before!=after:result['passed']=False;result['errors'].append('Persistent environment changed; no stale values restored')
        try:
            result['allocated_output']=helper.allocated_unique((out,),helper._allocation_unit(out))
            if result['allocated_output']['unique_allocated_file_bytes']>128*2**20:
                result['passed']=False;result['errors'].append('Owned unique allocated output exceeds128MiB')
        except BaseException as error:result['passed']=False;result['errors'].append(repr(error))
        packed.write(out/'RESULT.json',result)
    print(json.dumps(dict(out=str(out),passed=result['passed'],errors=result['errors'])))
    if not result['passed']:raise SystemExit(1)


if __name__=='__main__':main()
