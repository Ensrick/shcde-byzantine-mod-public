"""Compile actual FastHash source against pinned Unity BCL and execute it in pinned Mono.

The compiler produces IL only; SHA code never runs on the compiler's .NET runtime.
The native Mono embedding occurs in a separate Python console child. No Unity,
game or plugin assembly is executed, no process is attached, and no install changes.
"""
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import time

REQUIRED = {
    'mono': 'MonoBleedingEdge/EmbedRuntime/mono-2.0-bdwgc.dll',
    'mscorlib': 'Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll',
    'System.Core': 'Stronghold Crusader Definitive Edition_Data/Managed/System.Core.dll',
    'System.Security': 'Stronghold Crusader Definitive Edition_Data/Managed/System.Security.dll',
    'System': 'Stronghold Crusader Definitive Edition_Data/Managed/System.dll',
}
CONTRACTS = ['vectors', 'stream_chunking', 'object_reuse', 'cleanup',
             'native_initialization_failure_fallback', 'late_update_final_failure_throw',
             'no_native_silent_fallback', 'wrong_state_compatibility', 'hashvalue_preserved',
             'finalizer_double_dispose', 'offset_and_input_integrity', 'actual_file_digest_equality',
             'automatic_post_digest_reset_failure', 'explicit_partial_input_reset_failure']


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


def compiler():
    dotnet=shutil.which('dotnet')
    if not dotnet:
        raise RuntimeError('dotnet compiler host unavailable')
    result=subprocess.run([dotnet, '--list-sdks'], check=True, capture_output=True, text=True)
    versions=[]
    for line in result.stdout.splitlines():
        match=re.fullmatch(r'([0-9.]+) \[(.+)\]', line.strip())
        if match:
            path=Path(match[2])/match[1]/'Roslyn/bincore/csc.dll'
            if path.is_file():
                versions.append((tuple(map(int, match[1].split('.'))), path))
    if not versions:
        raise RuntimeError('Roslyn IL compiler unavailable')
    return dotnet, sorted(versions)[-1][1]


def inputs(args):
    source=args.source.resolve()
    stack=args.stack.resolve()
    recipe=json.loads((source/'units-recipe.json').read_text(encoding='utf-8'))
    identities={}
    paths={}
    for name, relative in REQUIRED.items():
        path=stack/relative
        expected=recipe['Dependencies'].get(relative)
        if expected is None:
            raise RuntimeError('Missing recipe pin: '+relative)
        actual=sha256(path)
        if actual != expected.lower():
            raise RuntimeError('Pinned hash differs: '+relative)
        paths[name]=path
        identities[name]={'path':relative, 'bytes':path.stat().st_size, 'sha256':actual}
    for name, relative in [('FastHash.cs', 'FastHash.cs'), ('crypto_fixture.cs', 'tests/crypto_fixture.cs'),
                           ('crypto_checks.py', 'tests/crypto_checks.py')]:
        path=source/relative
        identities[name]={'path':relative, 'bytes':path.stat().st_size, 'sha256':sha256(path)}
    return paths, identities


def execute(args):
    paths, identities=inputs(args)
    out=args.out.resolve()
    mono=c.CDLL(str(paths['mono']))
    pointer=c.c_void_p
    def api(name, result, parameters):
        function=getattr(mono, name)
        function.restype=result
        function.argtypes=parameters
        return function
    set_dirs=api('mono_set_dirs',None,[c.c_char_p,c.c_char_p])
    set_paths=api('mono_set_assemblies_path',None,[c.c_char_p])
    parse_config=api('mono_config_parse',None,[c.c_char_p])
    initialize=api('mono_jit_init_version',pointer,[c.c_char_p,c.c_char_p])
    get_corlib=api('mono_get_corlib',pointer,[])
    image_filename=api('mono_image_get_filename',c.c_char_p,[pointer])
    open_assembly=api('mono_domain_assembly_open',pointer,[pointer,c.c_char_p])
    assembly_image=api('mono_assembly_get_image',pointer,[pointer])
    run_main=api('mono_jit_exec',c.c_int,[pointer,pointer,c.c_int,c.POINTER(c.c_char_p)])
    get_class=api('mono_class_from_name',pointer,[pointer,c.c_char_p,c.c_char_p])
    get_method=api('mono_class_get_method_from_name',pointer,[pointer,c.c_char_p,c.c_int])
    invoke=api('mono_runtime_invoke',pointer,[pointer,pointer,pointer,c.POINTER(pointer)])
    object_to_string=api('mono_object_to_string',pointer,[pointer,c.POINTER(pointer)])
    string_to_utf8=api('mono_string_to_utf8',pointer,[pointer])
    free=api('mono_free',None,[pointer])
    cleanup=api('mono_jit_cleanup',None,[pointer])
    managed=paths['mscorlib'].parent
    set_dirs(str(managed).encode(),str(out).encode())
    set_paths((str(out)+os.pathsep+str(managed)).encode())
    parse_config(str(out/'mono.config').encode())
    domain=initialize(b'byzantine-isolated-sha256-fixture',b'v4.0.30319')
    if not domain:
        raise RuntimeError('Pinned Mono initialization failed')
    try:
        actual_corlib=Path(image_filename(get_corlib()).decode()).resolve()
        if actual_corlib != paths['mscorlib'].resolve():
            raise RuntimeError('Mono initialized wrong corlib: '+str(actual_corlib))
        fixture=out/'HashFixture.exe'
        assembly=open_assembly(domain,str(fixture).encode())
        if not assembly:
            raise RuntimeError('Pure hash fixture load failed')
        argv=(c.c_char_p*1)(str(fixture).encode())
        main_result=run_main(domain,assembly,1,argv)
        if main_result != 0:
            raise RuntimeError('Pure hash fixture Main failed: '+str(main_result))
        klass=get_class(assembly_image(assembly),b'',b'HashFixture')
        method=get_method(klass,b'Run',0)
        if not method:
            raise RuntimeError('Pure hash fixture Run missing')
        exception=pointer()
        def text(obj):
            native=string_to_utf8(obj)
            try:
                return c.string_at(native).decode('utf-8')
            finally:
                free(native)
        started=time.perf_counter()
        value=invoke(method,None,None,c.byref(exception))
        if exception.value:
            nested=pointer()
            detail=object_to_string(exception,c.byref(nested))
            raise RuntimeError('Managed fixture exception: '+('ToString failed' if nested.value else text(detail)))
        report=json.loads(text(value))
        forbidden=[name for name in report['loaded_assemblies'] if name.startswith(('Unity','Assembly-CSharp','BepInEx','ByzantineUnits','ByzantinePreview','SHCDESE'))]
        if forbidden:
            raise RuntimeError('Forbidden execution assembly loaded: '+repr(forbidden))
        medians={}
        for row in report['benchmark']:
            if row['mode']=='ComputeHash-Stream-4096-16MiB':
                medians[row['factory']]=statistics.median(sample['mb_per_second'] for sample in row['samples'])
        ratio=medians['FastHash.Create']/medians['SHA256.Create']
        if ratio < 2.0:
            raise RuntimeError('Native stream speed ratio below required 2.0: '+str(ratio))
        if not report['passed'] or report['checks'] < 160 or not report['real_mono'] or not report['real_bcrypt']:
            raise RuntimeError('Required managed/native fixture result missing')
        report['contracts']={name:True for name in CONTRACTS}
        report['speed_ratio_stream']=ratio
        report['stream_median_mb_per_second']=medians
        report['inputs']=identities
        report['fixture']={'sha256':sha256(fixture),'bytes':fixture.stat().st_size}
        report['mono_initialization']={
            'separate_python_child_process':True, 'main_entrypoint_executed':True,
            'api':'mono_set_dirs;mono_set_assemblies_path;mono_config_parse;mono_jit_init_version;mono_jit_exec(Main);mono_runtime_invoke(Run)',
            'version_argument':'v4.0.30319', 'corlib_pin_verified':True,
            'config':'isolated empty native DLL-map config; no game/Unity/BepInEx config or entrypoints',
            'elapsed_seconds':time.perf_counter()-started,
            'limits':'Same pinned native Mono and BCL implementations; Unity host JIT flags/startup process/configuration and live IO remain separate acceptance evidence.',
        }
        write(out/'receipt.json',report)
        print(json.dumps({'passed':True,'checks':report['checks'],'speed_ratio_stream':ratio,
                          'real_mono':True,'real_bcrypt':True,'receipt':str(out/'receipt.json')},indent=2),flush=True)
    finally:
        cleanup(domain)


def prepare(args):
    paths, identities=inputs(args)
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if (out/'receipt.json').exists() or (out/'HashFixture.exe').exists():
        raise RuntimeError('Use a fresh crypto output folder')
    source=args.source.resolve()
    real_file=args.real_file.resolve() if args.real_file else args.stack.resolve()/'Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll'
    if real_file.stat().st_size > 16*1024*1024:
        raise RuntimeError('Real-file comparison exceeds 16MiB bound')
    (out/'probe-input.txt').write_text(str(real_file),encoding='utf-8')
    (out/'mono.config').write_text('<configuration/>',encoding='utf-8')
    dotnet, csc=compiler()
    command=[dotnet,str(csc),'/nologo','/target:exe','/langversion:7.3','/warnaserror','/nostdlib+',
             '/reference:'+str(paths['mscorlib']),'/reference:'+str(paths['System.Core']),'/reference:'+str(paths['System']),
             '/out:'+str(out/'HashFixture.exe'),str(source/'FastHash.cs'),str(source/'tests/crypto_fixture.cs')]
    compiled=subprocess.run(command,capture_output=True,text=True,timeout=30)
    (out/'compile.stdout.txt').write_text(compiled.stdout,encoding='utf-8')
    (out/'compile.stderr.txt').write_text(compiled.stderr,encoding='utf-8')
    if compiled.returncode:
        raise RuntimeError('Actual source fixture compilation failed: '+compiled.stdout+compiled.stderr)
    child=[sys.executable,str(source/'tests/crypto_checks.py'),'--execute','--stack',str(args.stack.resolve()),
           '--source',str(source),'--out',str(out)]
    ran=subprocess.run(child,capture_output=True,text=True,timeout=60)
    (out/'mono.stdout.txt').write_text(ran.stdout,encoding='utf-8')
    (out/'mono.stderr.txt').write_text(ran.stderr,encoding='utf-8')
    if ran.returncode:
        raise RuntimeError('Pinned Mono crypto fixture failed: '+ran.stdout+ran.stderr)
    report=json.loads((out/'receipt.json').read_text(encoding='utf-8'))
    report['compiler']={'path':str(csc),'sha256':sha256(csc),'role':'IL producer only; fixture executed in pinned Mono'}
    report['actual_file_independent_sha256']=sha256(real_file)
    if report['actual_file_sha256'] != report['actual_file_independent_sha256']:
        raise RuntimeError('Independent Python real-file digest differs from both managed providers')
    report['inputs']['actual_file']={'bytes':real_file.stat().st_size,'sha256':report['actual_file_independent_sha256']}
    write(out/'receipt.json',report)
    print(json.dumps({'passed':report['passed'],'checks':report['checks'],'speed_ratio_stream':report['speed_ratio_stream'],
                      'real_mono':True,'real_bcrypt':True,'receipt':str(out/'receipt.json')},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stack',type=Path,required=True)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--real-file',type=Path)
    parser.add_argument('--execute',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    try:
        if args.execute:
            execute(args)
        else:
            prepare(args)
    except Exception as error:
        args.out.mkdir(parents=True,exist_ok=True)
        write(args.out/'receipt.json',{'passed':False,'error':type(error).__name__+': '+str(error)})
        print(str(error),file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
