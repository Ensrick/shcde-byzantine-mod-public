"""Small committed-source qualification and closed, isolated art deployment."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,time
H=Path(__file__).resolve().parent;R=H.parents[1]
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
ENV=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',MSBUILDDISABLENODEREUSE='1')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
def run(command,out,cwd=R,timeout=240):
    path=Path(out);assert not path.exists(),path
    t=time.monotonic();p=subprocess.run(command,cwd=cwd,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW);path.write_bytes(p.stdout)
    print(path.name,p.returncode,round(time.monotonic()-t,2),flush=True)
    if p.returncode:raise RuntimeError(str(command)+' failed; preserve '+str(path))
def git(*args):return subprocess.check_output(['git','-C',str(R),*args])
def committed(prefix,ref):
    files=git('ls-tree','-r','--name-only',ref,'--',prefix).decode().splitlines();assert files
    for name in files:
        assert (R/name).read_bytes().replace(b'\r\n',b'\n')==git('show',ref+':'+name),('Uncommitted input',name)
    return files
def pins():
    roots=[GAME/'BepInEx/core',GAME/'BepInEx/plugins',GAME/'BepInEx/patchers',GAME/'Stronghold Crusader Definitive Edition_Data/Managed']
    return {p.relative_to(GAME).as_posix():sha(p) for root in roots for p in sorted(root.rglob('*.dll'))}
def binary_inputs(ref):
    # Qualification of the exact executable can be reused after documentation or
    # packaging-tool changes; shipping sources, project and metadata cannot drift.
    for prefix in ['runtime/cataphract-test/src','runtime/cataphract-test/CataphractTest.csproj','runtime/cataphract-test/info.json']:committed(prefix,ref)
def currency(out):run(['pwsh','-NoProfile','-NonInteractive','-File',str(R/'tools/dependencies/check_script_extender.ps1'),'-GamePath',str(GAME),'-OutputPath',str(out/'currency.json')],out/'currency.log');assert read(out/'currency.json')['current']
def qualify(a):
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False);ref=git('rev-parse',a.ref+'^{commit}').decode().strip();files=committed('runtime/cataphract-test',ref)
    export=out/'source';export.mkdir();rows={}
    for name in files:
        dest=export/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(git('show',ref+':'+name));rows[name]=sha(dest)
    before=pins();write(out/'inputs.json',before);currency(out)
    run(['py','-3','-X','utf8',str(export/'runtime/cataphract-test/build_check.py'),'--source-ref',ref],out/'build-check.log',cwd=export,timeout=600)
    dll=export/'runtime/cataphract-test/bin/Release/net481/ByzantineCataphractTest.dll'
    assert before==pins(),'Dependency changed during qualification; requalify'
    run(['dotnet',str(R/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'),'--game',str(GAME),'--plugin',str(dll),'--native','--json',str(out/'candidate-abi.json')],out/'candidate-abi.log')
    write(out/'qualification.json',{'passed':True,'state':'QUALIFIED_OFFLINE_NOT_INSTALLED','sourceCommit':ref,'sourceExport':rows,'dll':str(dll),'dll_sha256':sha(dll),'dependencyPins':before,'currency':read(out/'currency.json'),'checks':'actual production clock, installed metadata, simulated production lifecycle; no actual Unity/MonoMod/game launch yet'})
def package(a):
    qualification=read(a.qualification);assert qualification['passed'] and qualification['dependencyPins']==pins(),'Qualification dependency drift'
    binary_inputs(qualification['sourceCommit'])
    sys.path.insert(0,str(R/'art/cataphract/production/first_test_20261022'));from plan import plan
    producer=git('log','-1','--format=%H','--','art/cataphract/production/first_test_20261022').decode().strip();committed('art/cataphract/production/first_test_20261022',producer)
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False);root=out/'ByzantineCataphractTest';art=root/'art';art.mkdir(parents=True)
    src=Path(qualification['dll']);assert sha(src)==qualification['dll_sha256'];shutil.copy2(src,root/src.name);shutil.copy2(H/'info.json',root/'info.json')
    catalogs=[];receipts=[]
    for item in plan():
        folder=Path(a.art)/item['action'];receipt=read(folder/'receipt.json');assert receipt['source']==item and receipt['frames']==item['phases']*8 and not receipt['partial']
        for key in ['source_scene_unchanged','original_actions_unchanged','source_fists_unchanged','all_crop_pixels_readback_exact','all_mask_alpha_exact','all_eight_facings','no_team_on_shadow']:assert receipt[key],(item['action'],key)
        assert receipt['native_snapshot_error_m']<4e-6 and not receipt['body_finish']
        dest=art/item['action'];dest.mkdir()
        for page in receipt['pages']:
            for suffix,key in [('', 'image_sha256'),('_m','mask_sha256')]:
                image=folder/f'page{page["page"]}{suffix}.png';assert sha(image)==page[key];shutil.copy2(image,dest/image.name)
        table=folder/'frames.tsv';assert len(table.read_text().splitlines())==1+item['phases']*8;shutil.copy2(table,dest/table.name)
        receipts.append({'action':item['action'],'receipt':receipt,'frames_sha256':sha(table)})
        catalogs.append(item['action']+'\t'+str(item['phases'])+'\t'+str(item['duration']))
    (art/'catalog.tsv').write_text('\n'.join(catalogs)+'\n',encoding='utf8');(art/'units.sha256').write_text(qualification['dependencyPins']['BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll']+'\n',encoding='utf8')
    inventory={p.relative_to(art).as_posix():sha(p) for p in sorted(art.rglob('*')) if p.is_file()}
    (art/'sha256.tsv').write_text(''.join(h+'\t'+name+'\n' for name,h in inventory.items()),encoding='utf8')
    rows=[{'target':'BepInEx/plugins/'+p.relative_to(out).as_posix(),'source':p.relative_to(out).as_posix(),'sha256':sha(p),'sourceCommit':producer if p.is_relative_to(art) else qualification['sourceCommit'],'version':'0.1.0'} for p in sorted(root.rglob('*')) if p.is_file()]
    write(out/'new-files.json',rows);write(out/'release.json',{'schema':1,'version':'0.1.0','sourceCommit':qualification['sourceCommit'],'producerCommit':producer,'packagerCommit':git('log','-1','--format=%H','--','runtime/cataphract-test/release.py').decode().strip(),'qualification':qualification,'actions':receipts,'install_plan_sha256':sha(out/'new-files.json'),'installed':False,'author_game_acceptance':'pending'})
    print('CLOSED PACKAGE',len(rows),'files',sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),'bytes',flush=True)
def install(a):
    bundle=Path(a.bundle).resolve();release=read(bundle/'release.json');assert release['qualification']['dependencyPins']==pins(),'Installed dependencies changed; requalify'
    binary_inputs(release['sourceCommit']);committed('runtime/cataphract-test/release.py',release['packagerCommit'])
    assert sha(bundle/'new-files.json')==release['install_plan_sha256'],'Install plan changed after sealing'
    rows=read(bundle/'new-files.json');sources=set()
    for row in rows:
        name=row['source'];assert row['target']=='BepInEx/plugins/'+name and name.startswith('ByzantineCataphractTest/') and '..' not in name and ':' not in name
        assert name not in sources and sha(bundle/name)==row['sha256'];sources.add(name)
    assert sources=={p.relative_to(bundle).as_posix() for p in (bundle/'ByzantineCataphractTest').rglob('*') if p.is_file()},'Candidate file domain changed'
    assert sha(bundle/'ByzantineCataphractTest/ByzantineCataphractTest.dll')==release['qualification']['dll_sha256']
    out=Path(a.evidence).resolve();out.mkdir(parents=True,exist_ok=False);currency(out)
    assert release['qualification']['currency']['installedSha256']==read(out/'currency.json')['installedSha256']
    command=['py','-3','-X','utf8',str(R/'tools/abi/install_abi_migration.py'),'--game',str(GAME),'--bundle',str(bundle),'--receipt-dir',str(out/'receipts')]
    if a.dry_run:command+=['--dry-run']
    run(command,out/'install.log',timeout=900)
p=argparse.ArgumentParser();sp=p.add_subparsers(dest='command',required=True)
q=sp.add_parser('qualify');q.add_argument('--ref',required=True);q.add_argument('--out',required=True);q.set_defaults(fn=qualify)
q=sp.add_parser('package');q.add_argument('--qualification',required=True);q.add_argument('--art',required=True);q.add_argument('--out',required=True);q.set_defaults(fn=package)
q=sp.add_parser('install');q.add_argument('--bundle',required=True);q.add_argument('--evidence',required=True);q.add_argument('--dry-run',action='store_true');q.set_defaults(fn=install)
a=p.parse_args();a.fn(a)
