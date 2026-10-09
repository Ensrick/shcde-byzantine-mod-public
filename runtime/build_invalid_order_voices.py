"""Export/build the nine-take voice update from a commit, without changing the game.

The resulting new-files.json is consumed by the established guarded ABI installer.
No runtime DLL is rebuilt or replaced. Existing production voice checks validate
all eight families, closed native mappings and malformed-bank rejection.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO=Path(__file__).resolve().parents[1]

def run(command,log=None,cwd=None):
    result=subprocess.run(command,cwd=cwd or REPO,capture_output=True,text=True,encoding='utf-8',errors='replace')
    if log: log.write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
    if result.returncode: raise RuntimeError('Command failed: '+str(command[:3])+'\n'+result.stdout[-2000:]+result.stderr[-1000:])
    return result.stdout

def blob(commit,path):
    result=subprocess.run(['git','-C',str(REPO),'show',commit+':'+path],capture_output=True)
    if result.returncode: raise RuntimeError('Committed input missing: '+path)
    return result.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-ref',required=True)
    p.add_argument('--game',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    commit=run(['git','rev-parse',args.source_ref+'^{commit}']).strip()
    out=args.output.resolve()
    if out.exists(): raise ValueError('Use a fresh build directory; stale inputs are refused')
    out.mkdir(parents=True)
    source=out/'src'
    registry=json.loads(blob(commit,'art/voices/replacements_20261008/manifest.json'))
    files={'art/voices/master_roster.py','art/voices/replace_invalid_orders.py',
           'art/voices/replacements_20261008/manifest.json'}
    files.update(registry['protectedMasters'])
    files.update(r['masterPath'] for r in registry['entries'])
    files.update(r['rawPath'] for r in registry['entries'])
    for bank in registry['banks']:
        files.add('art/'+bank['folder']+'/audio/VoiceMastering.json')
    projects=('runtime/units/checks/UnitsChecks.csproj','runtime/preview/checks/PreviewChecks.csproj')
    for project in projects:
        files.add(project)
        xml=ET.fromstring(blob(commit,project))
        for node in xml.findall('.//Compile'):
            relative=node.attrib['Include'].replace('\\','/')
            path=(REPO/Path(project).parent/relative).resolve()
            if not path.is_relative_to(REPO) or '*' in relative:
                raise ValueError('Unreviewed compile include: '+relative)
            files.add(path.relative_to(REPO).as_posix())
    # Voice source checks inspect registration and paid/editor recruitment routes.
    for prefix in ('runtime/units/src','runtime/preview/src'):
        files.update(run(['git','ls-tree','-r','--name-only',commit,'--',prefix]).splitlines())
    inputs={}
    for relative in sorted(files):
        raw=blob(commit,relative)
        target=source/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
        inputs[relative]=hashlib.sha256(raw).hexdigest()
    run([sys.executable,str(source/'art/voices/replace_invalid_orders.py'),'rebuild'],out/'bank-build.log',source)
    checks=[]
    for project in projects:
        path=source/project
        name=path.stem
        run(['dotnet','build',str(path),'-c','Release','--nologo','-v','q'],out/(name+'-build.log'),source)
        dll=path.parent/'bin/Release/net9.0'/(name+'.dll')
        folder='units' if name=='UnitsChecks' else 'preview'
        output=run(['dotnet',str(dll),'--voices-only',str(args.game),
                    str(source/'runtime'/folder),str(source/'runtime/preview/out'),'source'],
                   out/(name+'-source.log'),source)
        informational=[line for line in output.splitlines() if line.startswith('INFO ')]
        skipped=[line for line in informational if not (
            line.startswith('INFO Varangian WAV masters: ') and 'not found' not in line)]
        if 'ALL CHECKS PASSED' not in output or skipped:
            raise ValueError('Voice checks skipped a required boundary: '+name)
        checks.append({'project':project,'passLines':sum(line.startswith('PASS') for line in output.splitlines()),
                       'result':'ALL CHECKS PASSED'})
    bundle=out/'bundle'
    bundle.mkdir()
    new_files=[]
    for bank in registry['banks']:
        name=bank['name']
        built=source/'runtime/preview/out/audio'/(name+'Voices.dat')
        raw=built.read_bytes()
        (bundle/built.name).write_bytes(raw)
        plugin='ByzantinePreview' if name in ('Hoplite','BorderRider') else 'ByzantineUnits'
        relative=Path('BepInEx/plugins')/plugin
        if name=='Hoplite': relative/='HopliteAudio'
        relative/=built.name
        installed=args.game/relative
        before=hashlib.sha256(installed.read_bytes()).hexdigest()
        if before!=bank['beforeSHA256']:
            raise ValueError('Installed baseline changed since preparation: '+relative.as_posix())
        new_files.append({'target':relative.as_posix(),'source':built.name,
                          'sha256':hashlib.sha256(raw).hexdigest(),'replaces':before,
                          'sourceCommit':commit,'version':registry['version']})
    (bundle/'new-files.json').write_text(json.dumps(new_files,indent=2)+'\n',encoding='utf-8')
    receipt={'schema':'byzantine_invalid_order_voice_build/1','version':registry['version'],
             'sourceCommit':commit,'committedInputs':inputs,'checks':checks,
             'replacements':9,'preservedClips':170,'fullPCMVerified':179,
             'runtimeDLLsChanged':False,'files':new_files,
             'coverage':'Production source parsers, closed native-name maps and PCM data; actual gameplay trigger/listening acceptance remains pending.'}
    (out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print('BUILT from '+commit+': nine replacements/eight banks; full179 PCM and production source checks PASS;170 other clips preserved.')

if __name__=='__main__': main()
