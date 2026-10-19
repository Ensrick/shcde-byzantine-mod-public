"""Compile isolated actual time guard; metadata checks and copied-Mono fixtures.

The native boundary is ONLY the already approved standalone Mono embedding.
Actual SE/game/Unity assemblies are read as metadata, never loaded for execution.
The fixture's SHCDESE namespace classes are owned managed doubles in its own exe.
"""
import sys
sys.dont_write_bytecode=True
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import struct
import subprocess
import time

FILES=('ArtTimeCapability.cs','tests/ArtTimeCapabilityChecks.cs','tests/art_time_checks.py',
       'tests/art_time_contract.json','tests/ArtTimeCapabilityApiChecks.cs','tests/ArtTimeCapabilityApiChecks.csproj','ART_TIME_CAPABILITY.md')
PINS={
 'BepInEx/plugins/000shcdese/SHCDESE.dll':'b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780',
 'Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll':'066a409f9228c9478d506d769978f0065fa42f9ccc97bfa266ee4451f4cbafad',
}
SE_CANDIDATE_SHA256='5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498'

def lexical(value):
    path=Path(value)
    if '..'in path.parts:raise ValueError('Parent traversal refused')
    path=Path(os.path.abspath(path))
    for item in(*reversed(path.parents),path):
        try:info=item.lstat()
        except FileNotFoundError:continue
        if stat.S_ISLNK(info.st_mode)or getattr(info,'st_file_attributes',0)&0x400:raise ValueError('Reparse ancestry refused')
    return path

def sha(path):
    with lexical(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def write(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')

def require_runner(source):
    actual=lexical(__file__)
    expected=lexical(source/'tests/art_time_checks.py')
    if actual!=expected:raise ValueError('Executed runner is not the requested source runner')
    return actual

def bind(path,identities):
    path=lexical(path)
    if not path.is_file():raise ValueError('Bound input is not a regular file: '+str(path))
    digest=sha(path)
    if str(path)in identities and identities[str(path)]!=digest:raise RuntimeError('Previously bound input changed: '+str(path))
    identities[str(path)]=digest
    return digest

def check_bound(identities):
    current={path:sha(path)for path in identities}
    if current!=identities:raise RuntimeError('Bound input changed before/after invocation')
    return current

def frozen(args):
    source,stack=map(lexical,(args.source,args.stack))
    require_runner(source)
    index=stack.parent/'index.json'
    if sha(index)!='43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064':raise ValueError('Original immutable baseline index pin differs')
    data=json.loads(index.read_text(encoding='utf-8-sig'))
    if data.get('schema')!='troop_dds_baseline/1'or not data.get('complete'):raise ValueError('Complete original baseline required')
    indexed={row['source']:row['sha256']for row in data['records']}
    relatives=list(PINS)+['MonoBleedingEdge/EmbedRuntime/mono-2.0-bdwgc.dll',
        'Stronghold Crusader Definitive Edition_Data/Managed/System.dll',
        'Stronghold Crusader Definitive Edition_Data/Managed/System.Core.dll']
    paths={rel:lexical(stack/rel)for rel in relatives}
    identities={}
    for rel,path in paths.items():
        expected=indexed[rel]
        if rel in PINS and expected!=PINS[rel]:raise ValueError('Hard contract pin differs')
        if sha(path)!=expected:raise ValueError('Frozen runtime reference changed: '+rel)
        identities[str(path)]=expected
    # Keep the original immutable capture as Mono/BCL authority. Explicitly
    # overlay only the current SE compile/metadata input; never execute it here.
    candidate_se=lexical(args.se_candidate)
    if sha(candidate_se)!=SE_CANDIDATE_SHA256:raise ValueError('Exact reviewed SE2.14.3 candidate differs')
    bind(candidate_se,identities)
    paths['BepInEx/plugins/000shcdese/SHCDESE.dll']=candidate_se
    for rel in FILES:identities[str(lexical(source/rel))]=sha(source/rel)
    identities[str(index)]=sha(index)
    return source,stack,paths,identities

def raw_code(blob,rva):
    pe=struct.unpack_from('<I',blob,60)[0]
    if blob[pe:pe+4]!=b'PE\0\0':raise ValueError('Invalid captured PE')
    count=struct.unpack_from('<H',blob,pe+6)[0];start=pe+24+struct.unpack_from('<H',blob,pe+20)[0]
    for number in range(count):
        size,base,length,offset=struct.unpack_from('<IIII',blob,start+number*40+8)
        if base<=rva<base+max(size,length):
            offset+=rva-base
            if blob[offset]&3==2:header=1;size=blob[offset]>>2
            else:
                if blob[offset]&3!=3:raise ValueError('Invalid managed header')
                header=(struct.unpack_from('<H',blob,offset)[0]>>12)*4
                size=struct.unpack_from('<I',blob,offset+4)[0]
            return blob[offset+header:offset+header+size]
    raise ValueError('Method outside captured PE')

def contracts(source,paths):
    data=json.loads((source/'tests/art_time_contract.json').read_text())
    if data['schema']!='troop_dds_existing_time_contract/1'or data['subscriberCompletionVerified']:raise ValueError('Capability relabelled')
    count=0
    for group,rel in(('SE','BepInEx/plugins/000shcdese/SHCDESE.dll'),('corelib','Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll')):
        expected=data[group];blob=paths[rel].read_bytes()
        if hashlib.sha256(blob).hexdigest()!=expected['sha256']:raise ValueError('Contract source hash differs')
        for method in expected['methods']:
            raw=raw_code(blob,method['rva'])
            if len(raw)!=method['codeSize']or hashlib.sha256(raw).hexdigest()!=method['rawILSHA256']:raise ValueError('Contract raw method IL differs')
            count+=1
            mutated=bytearray(raw);mutated[0]^=1
            if hashlib.sha256(mutated).hexdigest()==method['rawILSHA256']:raise ValueError('IL mutation control unexpectedly accepted')
            count+=1
        changed=bytearray(blob);changed[-1]^=1
        if hashlib.sha256(changed).hexdigest()==expected['sha256']:raise ValueError('Source mutation control unexpectedly accepted')
        count+=1
    return {'passed':True,'checks':count,'rawMethodContracts':14,'actualGameApiExecution':False,
            'sourceAndILMutationControls':True,'contractSHA256':sha(source/'tests/art_time_contract.json')}

def command(argv,out,name,timeout=60,bindings=None,boundaries=None):
    before=check_bound(bindings)if bindings is not None else None
    result=subprocess.run(argv,capture_output=True,text=True,timeout=timeout)
    (out/(name+'.stdout')).write_text(result.stdout,encoding='utf8')
    (out/(name+'.stderr')).write_text(result.stderr,encoding='utf8')
    after=check_bound(bindings)if bindings is not None else None
    if boundaries is not None:
        boundaries.append({'name':name,'argv':list(map(str,argv)),'returncode':result.returncode,
                           'bindingsBefore':before,'bindingsAfter':after})
        write(out/'command-boundaries.json',boundaries)
    if result.returncode:raise RuntimeError(name+' failed: '+result.stdout+result.stderr)
    return result

def compiler():
    host=lexical(shutil.which('dotnet'))
    identity={};bind(host,identity)
    listed=subprocess.run([str(host),'--list-sdks'],check=True,capture_output=True,text=True)
    check_bound(identity)
    versions=[]
    for line in listed.stdout.splitlines():
        match=re.fullmatch(r'([0-9.]+) \[(.+)\]',line.strip())
        if match:
            path=Path(match[2])/match[1]/'Roslyn/bincore/csc.dll'
            if path.is_file():versions.append((tuple(map(int,match[1].split('.'))),path))
    return str(host),lexical(sorted(versions)[-1][1]),identity

def provenance_controls(args):
    source,stack,paths,identities=frozen(args)
    previous=lexical(args.previous_runner)
    if sha(previous)!='195f08806f72698fb976fab7a6738a96031e9b1ef17cdf77e9dae0a954ae44f2':raise ValueError('Exact historical runner required')
    bind(previous,identities);bind(sys.executable,identities)
    out=lexical(args.out)
    if out.exists()or not any(p.name=='_work'for p in out.parents)or any(out.is_relative_to(p)or p.is_relative_to(out)for p in(source,stack,previous.parent.parent)):
        raise ValueError('Fresh private nonoverlapping controls output required')
    out.mkdir(parents=True,exist_ok=False)
    legacy=runpy.run_path(str(previous))
    checks=[]
    def passed(name):checks.append(name)
    def refused(name,operation):
        try:operation()
        except(ValueError,RuntimeError):passed(name);return
        raise AssertionError(name+' unexpectedly accepted')
    # This calls the real historical and current entry boundary, not a rewrite.
    legacy['frozen'](args)
    if previous==source/'tests/art_time_checks.py':raise AssertionError('Historical path is not substituted')
    passed('baseline_old_accepts_executed_runner_source_substitution_RED')
    require_runner(source);passed('new_exact_executed_runner_GREEN')
    refused('new_other_source_directory_refused',lambda:require_runner(previous.parent.parent))
    substitute=out/'substituted-source/tests/art_time_checks.py';substitute.parent.mkdir(parents=True)
    substitute.write_bytes((source/'tests/art_time_checks.py').read_bytes()+b'\n# controlled substituted file\n')
    refused('new_substituted_executed_filepath_refused',lambda:require_runner(substitute.parent.parent))
    mismatch=argparse.Namespace(source=previous.parent.parent,stack=stack)
    refused('new_actual_frozen_entry_refuses_other_executed_filepath',lambda:frozen(mismatch))
    mutation="import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b'changed during controlled invocation')"
    # Files below are role-labelled owned doubles. Never modify a real host or
    # compiled artifact. The real source/host/module boundaries use these exact
    # bind/command functions; subsequent actual Mono replay checks their wiring.
    for role in('dotnet-host','fixture','api-helper','metadata-checker','mono-config'):
        target=out/(role+'.bin');target.write_bytes(b'before invocation')
        baseline=sha(target)
        legacy['command']([sys.executable,'-B','-c',mutation,str(target)],out,'old-'+role)
        if sha(target)==baseline:raise AssertionError('Old race control did not mutate')
        passed('baseline_old_'+role+'_output_race_unbound_RED')
        target.write_bytes(b'before invocation');bound={};bind(target,bound)
        refused('new_'+role+'_during_invocation_mutation_refused',
                lambda target=target,bound=bound:command([sys.executable,'-B','-c',mutation,str(target)],out,'new-'+role,bindings=bound))
        target.write_bytes(b'before invocation');bound={};bind(target,bound)
        target.write_bytes(b'changed before invocation')
        sentinel=out/(role+'.must-not-run')
        refused('new_'+role+'_before_invocation_mutation_refused',
                lambda sentinel=sentinel,bound=bound:command([sys.executable,'-B','-c',mutation,str(sentinel)],out,'before-'+role,bindings=bound))
        if sentinel.exists():raise AssertionError('Rejected input still executed')
        passed('new_'+role+'_before_refusal_has_no_child_effect')
        refused('new_'+role+'_cannot_rebind_changed_input',lambda target=target,bound=bound:bind(target,bound))
    check_bound(identities)
    result={'schema':'troop_dds_art_time_runner_provenance_checks/1','passed':True,'checks':len(checks),'controls':checks,
            'historicalRunnerSHA256':sha(previous),'actualRunnerSHA256':sha(source/'tests/art_time_checks.py'),
            'sourceInputsBeforeAfterStable':True,'bindingsBefore':identities,'bindingsAfter':check_bound(identities),
            'boundary':'Historical/current real runner functions; private role-labelled file doubles and Python child only. No game, real dotnet host mutation, API fixture execution or copied Mono initialization in this controls mode.'}
    write(out/'receipt.json',result)
    print(json.dumps({'passed':True,'provenanceChecks':len(checks)}))

def execution_bindings(args,out,identities):
    path=lexical(args.execution_bindings)
    if path!=out/'execution-bindings.json':raise ValueError('Unexpected child execution binding path')
    blob=path.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=args.execution_bindings_sha256:raise ValueError('Child execution manifest changed')
    record=json.loads(blob)
    if record.get('schema')!='troop_dds_art_time_execution_bindings/1':raise ValueError('Wrong child binding schema')
    expected=record['bindings']
    if not all(expected.get(path)==digest for path,digest in identities.items()):raise ValueError('Child source/stack binding differs')
    required=(out/'ArtTimeCapabilityFixture.exe',out/'ArtTimeCapabilityApi.dll',out/'mono.config',
              out/'metadata-api/bin/ArtTimeCapabilityApiChecks.dll',out/'metadata-api/bin/Mono.Cecil.dll',
              out/'metadata-api/bin/ArtTimeCapabilityApiChecks.deps.json',
              out/'metadata-api/bin/ArtTimeCapabilityApiChecks.runtimeconfig.json')
    if not all(str(path)in expected for path in required):raise ValueError('Child generated-module binding missing')
    check_bound(expected)
    expected=dict(expected);expected[str(path)]=args.execution_bindings_sha256
    return expected

def execute(args):
    source,stack,paths,identities=frozen(args)
    out=lexical(args.out)
    identities=execution_bindings(args,out,identities)
    check_bound(identities)
    mono=c.CDLL(str(paths['MonoBleedingEdge/EmbedRuntime/mono-2.0-bdwgc.dll']))
    check_bound(identities)
    pointer=c.c_void_p
    def api(name,result,parameters):
        fn=getattr(mono,name);fn.restype=result;fn.argtypes=parameters;return fn
    set_dirs=api('mono_set_dirs',None,[c.c_char_p,c.c_char_p])
    set_paths=api('mono_set_assemblies_path',None,[c.c_char_p])
    configure=api('mono_config_parse',None,[c.c_char_p])
    initialize=api('mono_jit_init_version',pointer,[c.c_char_p,c.c_char_p])
    core_image=api('mono_get_corlib',pointer,[])
    filename=api('mono_image_get_filename',c.c_char_p,[pointer])
    open_assembly=api('mono_domain_assembly_open',pointer,[pointer,c.c_char_p])
    image=api('mono_assembly_get_image',pointer,[pointer])
    main=api('mono_jit_exec',c.c_int,[pointer,pointer,c.c_int,c.POINTER(c.c_char_p)])
    klass=api('mono_class_from_name',pointer,[pointer,c.c_char_p,c.c_char_p])
    method=api('mono_class_get_method_from_name',pointer,[pointer,c.c_char_p,c.c_int])
    invoke=api('mono_runtime_invoke',pointer,[pointer,pointer,pointer,c.POINTER(pointer)])
    stringify=api('mono_object_to_string',pointer,[pointer,c.POINTER(pointer)])
    utf8=api('mono_string_to_utf8',pointer,[pointer])
    free=api('mono_free',None,[pointer]);cleanup=api('mono_jit_cleanup',None,[pointer])
    managed=paths['Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll'].parent
    set_dirs(str(managed).encode(),str(out).encode());set_paths((str(out)+os.pathsep+str(managed)).encode())
    check_bound(identities);configure(str(out/'mono.config').encode());check_bound(identities)
    domain=initialize(b'byzantine-isolated-art-time-capability',b'v4.0.30319')
    if not domain:raise RuntimeError('Copied Mono initialization failed')
    try:
        actual=lexical(filename(core_image()).decode())
        if actual!=paths['Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll']:raise RuntimeError('Wrong actual Mono corelib')
        target=out/'ArtTimeCapabilityFixture.exe'
        check_bound(identities)
        assembly=open_assembly(domain,str(target).encode())
        check_bound(identities)
        if not assembly:raise RuntimeError('Owned fixture load failed')
        argv=(c.c_char_p*1)(str(target).encode())
        check_bound(identities)
        if main(domain,assembly,1,argv):raise RuntimeError('Owned fixture Main failed')
        check_bound(identities)
        run=method(klass(image(assembly),b'',b'ArtTimeCapabilityFixture'),b'Run',0)
        check_bound(identities)
        error=pointer();returned=invoke(run,None,None,c.byref(error))
        check_bound(identities)
        def text(obj):
            value=utf8(obj)
            try:return c.string_at(value).decode('utf8')
            finally:free(value)
        if error.value:
            nested=pointer();detail=stringify(error,c.byref(nested))
            raise RuntimeError('Fixture exception: '+('exception stringify failed'if nested.value else text(detail)))
        report=json.loads(text(returned))
        if not report['passed']or not report['real_mono']or not report['actual_core_contract_verified']:raise RuntimeError('Actual Mono contract/lifecycle proof missing')
        for path,digest in identities.items():
            if sha(path)!=digest:raise RuntimeError('Child bound input changed')
        report['identitiesBefore']=identities;report['identitiesAfter']={p:sha(p)for p in identities}
        report['generatedModuleBindingsVerified']=True
        report['actualCorelibLocation']=str(actual)
        report['nativeBoundary']='Copied pinned Mono runtime only, separate console Python child. No captured SE/Unity/game/BepInEx assembly execution or native game call.'
        write(out/'mono-receipt.json',report)
        print(json.dumps({'passed':True,'checks':report['checks'],'real_mono':True}))
    finally:
        cleanup(domain)
        check_bound(identities)

def prepare(args):
    source,stack,paths,identities=frozen(args)
    out=lexical(args.out)
    if out.exists()or not any(p.name=='_work'for p in out.parents)or any(out.is_relative_to(p)or p.is_relative_to(out)for p in(source,stack)):raise ValueError('Fresh private nonoverlapping output required')
    cecil=lexical(args.cecil);identities[str(cecil)]=sha(cecil)
    fast=lexical(args.fast_hash_source);identities[str(fast)]=sha(fast)
    host,csc,host_identity=compiler();identities.update(host_identity)
    bind(csc,identities);bind(sys.executable,identities)
    out.mkdir(parents=True,exist_ok=False)
    metadata=contracts(source,paths);write(out/'raw-contract-checks.json',metadata)
    managed=paths['Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll'].parent
    refs=['/reference:'+str(managed/name)for name in('mscorlib.dll','System.dll','System.Core.dll')]
    base=[host,str(csc),'/nologo','/langversion:7.3','/warnaserror','/nostdlib+']+refs
    api_dll=out/'ArtTimeCapabilityApi.dll'
    boundaries=[];generated={}
    command(base+['/target:library','/reference:'+str(paths['BepInEx/plugins/000shcdese/SHCDESE.dll']),'/out:'+str(api_dll),str(source/'ArtTimeCapability.cs'),str(fast)],out,'api-compile',bindings=identities,boundaries=boundaries)
    generated[str(api_dll)]=bind(api_dll,identities)
    fixture=out/'ArtTimeCapabilityFixture.exe'
    command(base+['/target:exe','/out:'+str(fixture),str(source/'ArtTimeCapability.cs'),str(source/'tests/ArtTimeCapabilityChecks.cs')],out,'fixture-compile',bindings=identities,boundaries=boundaries)
    generated[str(fixture)]=bind(fixture,identities)
    api_work=out/'metadata-api'
    command([host,'build',str(source/'tests/ArtTimeCapabilityApiChecks.csproj'),'-c','Release','--nologo','--disable-build-servers','-maxcpucount:1','-p:BuildInParallel=false','-p:CheckWork='+str(api_work),'-p:CecilPath='+str(cecil)],out,'metadata-build',bindings=identities,boundaries=boundaries)
    for artifact in sorted((api_work/'bin').iterdir()):
        generated[str(artifact)]=bind(artifact,identities)
    if sha(api_work/'bin/Mono.Cecil.dll')!=identities[str(cecil)]:raise ValueError('Actual checker Cecil copy differs')
    api_result=command([host,str(api_work/'bin/ArtTimeCapabilityApiChecks.dll'),str(api_dll),str(source/'tests/art_time_contract.json'),str(stack),'--se-candidate',str(paths['BepInEx/plugins/000shcdese/SHCDESE.dll'])],out,'metadata-run',bindings=identities,boundaries=boundaries)
    api_report=json.loads(api_result.stdout.strip());write(out/'api-receipt.json',api_report)
    (out/'mono.config').write_text('<configuration/>',encoding='utf8')
    generated[str(out/'mono.config')]=bind(out/'mono.config',identities)
    manifest=out/'execution-bindings.json'
    write(manifest,{'schema':'troop_dds_art_time_execution_bindings/1','bindings':dict(identities),'generatedInputs':generated})
    manifest_sha=bind(manifest,identities)
    command([sys.executable,'-B',str(source/'tests/art_time_checks.py'),'--execute','--source',str(source),'--stack',str(stack),'--out',str(out),
             '--se-candidate',str(lexical(args.se_candidate)),
             '--execution-bindings',str(manifest),'--execution-bindings-sha256',manifest_sha],out,'mono-run',bindings=identities,boundaries=boundaries)
    report=json.loads((out/'mono-receipt.json').read_text())
    for path,digest in identities.items():
        if sha(path)!=digest:raise RuntimeError('Input changed during adapter checks')
    result={'schema':'troop_dds_art_time_checks/1','passed':True,'state':'ISOLATED_ADAPTER_NO_PROVIDER_INTEGRATION',
            'checks':report['checks'],'metadataChecks':api_report['checks'],'rawContractChecks':metadata['checks'],
            'real_mono':True,'actualCoreContractVerified':True,'baselineUnsafeInstanceRED':True,'productionNoncreatingGREEN':True,
            'sourceInputsBeforeAfterStable':True,'bindingsBefore':identities,'bindingsAfter':{p:sha(p)for p in identities},
            'executedRunnerMatchesRequestedSource':True,'generatedInputsBeforeInvocation':generated,
            'generatedInputsAfter':{p:sha(p)for p in generated},'generatedInputsBeforeAfterStable':True,
            'commandBoundariesSHA256':sha(out/'command-boundaries.json'),'executionBindingsSHA256':manifest_sha,
            'executedFixture':{'sha256':sha(out/'ArtTimeCapabilityFixture.exe')},'actualApiCompile':{'sha256':sha(api_dll),'metadataOnly':True},
            'monoReceiptSHA256':sha(out/'mono-receipt.json'),'apiReceiptSHA256':sha(out/'api-receipt.json'),
            'limitations':'Actual copied Mono Lazy plus production kernel with owned SE namespace doubles. Real SE read only as metadata; no real manager, Unity/native game, provider bootstrap/publication or live tick acceptance.'}
    write(out/'receipt.json',result)
    print(json.dumps({k:result[k]for k in('passed','checks','metadataChecks','rawContractChecks','real_mono')}))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--stack',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True);parser.add_argument('--cecil',type=Path)
    parser.add_argument('--se-candidate',type=Path,required=True)
    parser.add_argument('--fast-hash-source',type=Path);parser.add_argument('--execute',action='store_true')
    parser.add_argument('--execution-bindings',type=Path);parser.add_argument('--execution-bindings-sha256')
    parser.add_argument('--provenance-controls',action='store_true');parser.add_argument('--previous-runner',type=Path)
    args=parser.parse_args()
    if args.execute and args.provenance_controls:parser.error('Select one isolated runner mode')
    if args.provenance_controls:provenance_controls(args)
    elif args.execute:execute(args)
    else:prepare(args)

if __name__=='__main__':main()
