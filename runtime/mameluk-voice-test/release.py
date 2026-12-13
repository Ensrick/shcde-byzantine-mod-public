"""Qualify only this committed plugin and the pinned private human-VA bank.

This does not install. Pass the resulting bundle to tools/abi/install_abi_migration.py.
All paths are arguments; every .NET invocation receives safe child-only settings.
"""
import argparse, hashlib, json, os, shutil, subprocess, time, wave
from pathlib import Path
from pack_sprites import digest, tracks, verified_track

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--audio-repo',required=True);p.add_argument('--game',required=True);p.add_argument('--out',required=True);p.add_argument('--ref',required=True);p.add_argument('--art',required=True);p.add_argument('--dotnet',default='dotnet');p.add_argument('--core',action='store_true');p.add_argument('--lamellar',action='store_true');a=p.parse_args()
    repo=Path(a.repo).resolve();audio=Path(a.audio_repo).resolve();game=Path(a.game).resolve();out=Path(a.out).resolve()
    art_inputs=Path(a.art).resolve()
    source_tracks = {}
    for armour, weapon, action in tracks(a.core, a.lamellar):
        track = f'{armour}_{weapon}_{action}'
        src = art_inputs / track
        if not (src / 'receipt.json').is_file():
            p.error(f'Export incomplete: {track}')
        receipt = verified_track(src, armour, weapon, action)
        if a.core and (receipt.get('schedule') != 'core' or not receipt.get('light_mesh_recipe')):
            p.error(f'Core release requires a verified lightweight bank: {track}')
        source_tracks[track] = (src, receipt)
    portrait = art_inputs / 'portrait.png'
    panel = art_inputs / 'arabian-tent.png'
    if not portrait.is_file():
        p.error('Missing verified tent portrait')
    if not panel.is_file():
        p.error('Missing eight-slot Arabian tent background')
    out.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ,DOTNET_CLI_HOME=str(out/'dotnet-home'),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',MSBUILDDISABLENODEREUSE='1')
    sha=lambda b:hashlib.sha256(b).hexdigest()
    def git(root,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(root),*args])
    ref=git(repo,'rev-parse',a.ref+'^{commit}').decode().strip();audio_ref=git(audio,'rev-parse','190f0ce31^{commit}').decode().strip()
    def run(cmd,name,cwd=repo):
        started=time.monotonic();r=subprocess.run(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=600)
        (out/name).write_bytes(r.stdout);print(name,r.returncode,round(time.monotonic()-started,2),flush=True)
        if r.returncode:raise RuntimeError('Preserved failure: '+str(out/name))
        return r.stdout
    source=out/'source';names=git(repo,'ls-tree','-r','--name-only',ref,'--','runtime/mameluk-voice-test').decode().splitlines();assert names
    for name in names:
        dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(git(repo,'show',ref+':'+name))
    runtime=source/'runtime/mameluk-voice-test';bundle=out/'bundle';plugin=bundle/'MamelukVoiceTest';plugin.mkdir(parents=True)
    version=json.loads((runtime/'info.json').read_text(encoding='utf8'))['Version']
    shutil.copyfile(runtime/'info.json',plugin/'info.json')
    prefix='art/mameluke/audio/received_20261023/'
    bank=git(audio,'show',audio_ref+':'+prefix+'pack/MamelukRiderVoices.dat');assert sha(bank)=='3a592ee2bc66ffe19a6da269ebaa3d2a8ac9aa3a43c5525e717fbc78f08bb286'
    (plugin/'MamelukRiderVoices.dat').write_bytes(bank);(plugin/'MamelukRiderVoices.json').write_bytes(git(audio,'show',audio_ref+':'+prefix+'pack/MamelukRiderVoices.json'))
    # Pin all installed loader/managed inputs before and after compilation.
    def inputs():
        roots=[game/'BepInEx/core',game/'BepInEx/plugins',game/'Stronghold Crusader Definitive Edition_Data/Managed']
        return {f.relative_to(game).as_posix():sha(f.read_bytes()) for root in roots for f in sorted(root.rglob('*.dll'))}
    pins=inputs()
    run([a.dotnet,'build',str(runtime/'MamelukVoiceTest.csproj'),'-c','Release','-p:GameDir='+str(game),'-p:SourceCommit='+ref,'-v:q','--disable-build-servers'],'build.log')
    test=run([a.dotnet,'run','--project',str(runtime/'tests/Tests.csproj'),'-c','Release','--',str(plugin/'MamelukRiderVoices.dat')],'tests.log')
    result=json.loads(test.decode().strip().splitlines()[-1]);assert result['passed']
    import io
    for name,pcm_hash in result['decoded'].items():
        raw=git(audio,'show',audio_ref+':'+prefix+'masters/'+name)
        with wave.open(io.BytesIO(raw),'rb') as wav:assert sha(wav.readframes(wav.getnframes()))==pcm_hash,name
    run(['pwsh','-NoProfile','-NonInteractive','-File',str(runtime/'check_contracts.ps1'),'-GamePath',str(game)],'contracts.log')
    assert inputs()==pins,'Installed dependencies changed during qualification'
    dll=runtime/'bin/Release/net481/MamelukVoiceTest.dll';(plugin/dll.name).write_bytes(dll.read_bytes())
    run([a.dotnet,str(repo/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'),'--game',str(game),'--plugin',str(plugin/dll.name),'--native','--json',str(out/'candidate-abi.json')],'candidate-abi.log')
    art=plugin/'art';art.mkdir()
    catalog=[]
    for track, (src, receipt) in source_tracks.items():
        dst=art/track;dst.mkdir()
        shutil.copyfile(src/'frames.tsv',dst/'frames.tsv')
        for page in receipt['pages']:
            for name,expected in page.items():
                shutil.copyfile(src/name,dst/name)
                assert digest(dst/name)==expected, (track,name)
        catalog.append(f"{track}\t{receipt['phases']}")
    (art/'catalog.tsv').write_text('\n'.join(catalog)+'\n',encoding='utf8')
    shutil.copyfile(portrait,art/'portrait.png')
    shutil.copyfile(panel,art/'arabian-tent.png')
    installed=game/'BepInEx/plugins/MamelukVoiceTest'
    rows=[]
    for f in sorted(plugin.rglob('*')):
        if not f.is_file():continue
        target='BepInEx/plugins/'+f.relative_to(bundle).as_posix()
        checksum=sha(f.read_bytes());old=game/target
        if old.is_file() and sha(old.read_bytes())==checksum:continue
        row={'target':target,'source':f.relative_to(bundle).as_posix(),'sha256':checksum,
             'sourceCommit':audio_ref if f.name.startswith('MamelukRiderVoices.') else ref,'version':version}
        if old.is_file():
            assert old.is_relative_to(installed),('unexpected existing target',target)
            row['replaces']=sha(old.read_bytes())
        rows.append(row)
    (bundle/'new-files.json').write_text(json.dumps(rows,indent=2)+'\n')
    (out/'qualification.json').write_text(json.dumps({'sourceCommit':ref,'audioCommit':audio_ref,'dependencyPins':pins,'tests':result,'all20PCMMatchCommittedMasters':True,'files':rows,'state':'OFFLINE_QUALIFIED_NOT_INSTALLED'},indent=2)+'\n')
    print('QUALIFIED',out,flush=True)

if __name__=='__main__':main()
