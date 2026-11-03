"""Small committed-source qualification and closed, isolated art deployment."""
from pathlib import Path, PurePosixPath
from collections.abc import Mapping
import argparse,errno,hashlib,importlib.util,json,os,posixpath,re,shutil,subprocess,sys,time
import xml.etree.ElementTree as ET
H=Path(__file__).resolve().parent;R=H.parents[1]
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
ENV=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',MSBUILDDISABLENODEREUSE='1')
def sha(p):
    with Path(p).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
QUALIFIED_EXTERNAL=(
    'runtime/troop-dds-20261012/loader/DdsHeader.cs',
    'runtime/troop-dds-20261012/loader/DdsTexture.cs',
    'runtime/troop-dds-20261012/loader/ArtEvidence.cs',
    'runtime/troop-dds-20261012/loader/ArtTimeCapability.cs',
    'runtime/startup-hash-20261012/FastHash.cs')
DDS_SOURCE='runtime/cataphract-dds-20261103'
SOURCE_INVENTORY='f7f2654a554d0c5271d03263c65f318e4acccea310132a9d5117d57fcad9bee6'

def require(value,text):
    if not value:raise ValueError(text)

def bounded_json(path,limit=8*2**20):
    require(Path(path).stat().st_size<=limit,'Evidence JSON exceeds bounded size')
    return read(path)

def relative_path(root,name):
    require(isinstance(name,str) and re.fullmatch(r'[A-Za-z0-9_./-]+',name)
        and str(PurePosixPath(name))==name and not PurePosixPath(name).is_absolute()
        and '..' not in PurePosixPath(name).parts,'Unsafe relative release path')
    result=(Path(root)/name).resolve()
    require(result.is_relative_to(Path(root).resolve()),'Release path escapes declared root')
    return result
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
def run(command,out,cwd=R,timeout=240,env=None):
    path=Path(out);assert not path.exists(),path
    t=time.monotonic();p=subprocess.run(command,cwd=cwd,env=ENV if env is None else env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW);path.write_bytes(p.stdout)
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
    for path in compiler_links(ref):committed(path,ref)

def compiler_links(ref):
    """Bound the shipping project's real external compiler closure, not a prefix guess."""
    project=ET.fromstring(git('show',ref+':runtime/cataphract-test/CataphractTest.csproj'))
    external=[]
    for node in project.iter('Compile'):
        name=node.attrib.get('Include','').replace('\\','/')
        require(name and not name.startswith('/') and ':' not in name and '$' not in name,
                'Unknown compiler include')
        path=posixpath.normpath('runtime/cataphract-test/'+name)
        if path.startswith('runtime/cataphract-test/src/'):
            continue
        require(path in QUALIFIED_EXTERNAL,'Unknown external compiler source: '+path)
        external.append(path)
    enabled=any('CAT_DDS' in (node.text or '').split(';') for node in project.iter('DefineConstants'))
    require((not external and not enabled) or (enabled and len(external)==5 and set(external)==set(QUALIFIED_EXTERNAL)),
            'DDS shipping project requires exactly five qualified external sources')
    return QUALIFIED_EXTERNAL if enabled else ()

def verify_conversion_sources(result):
    reference=result['source_ref']
    require(re.fullmatch('[0-9a-f]{40}',reference),'Full committed conversion reference required')
    rows=result['source_before']
    require(rows==result['source_after']==result['source_after_seal'],'Conversion source bookends differ')
    baseline=json.loads(git('show',reference+':'+DDS_SOURCE+'/baseline.json'))
    expected={DDS_SOURCE+'/'+name for name in ('convert.py','bank.py','full.py','baseline.json')} | {
        'runtime/cataphract-fast-export-20261102/assembly_probe.py',
        'runtime/cataphract-fast-export-20261102/material_probe.py',
        'runtime/cataphract-export-speed-20261029/system_probe.py'} | {r['path'] for r in baseline['core'].values()}
    require(set(rows)==expected,'Conversion execution-source domain changed')
    for name,row in rows.items():
        path=relative_path(R,name);raw=path.read_bytes()
        require(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
            and raw.replace(b'\r\n',b'\n')==git('show',reference+':'+name),'Conversion source changed: '+name)

def load_dds_contract(ref):
    """Only the verified, committed source-bank contract is executed; no codec import."""
    path=R/DDS_SOURCE/'bank.py'
    require(path.read_bytes().replace(b'\r\n',b'\n')==git('show',ref+':'+DDS_SOURCE+'/bank.py'),
            'Source-bank verifier changed')
    name='_cat_first_test_release_bank'
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    require(name not in sys.modules or Path(sys.modules[name].__file__).resolve()==path.resolve(),
            'Foreign source-bank verifier loaded')
    sys.modules[name]=module;spec.loader.exec_module(module)
    return module,json.loads(git('show',ref+':'+DDS_SOURCE+'/baseline.json'))

def native_shader(bank):
    path=bank.pinned(bank.baseline['shader_proof']);proof=bounded_json(path)
    require(proof['passed'] is True and proof['selectedShaderName']=='Unlit/TeamColour'
        and proof['matchingShaderCount']==1 and proof['completeTypetreeEqualsPreserved'] is True
        and proof['decompressedProgramEqualsPreserved'] is True and proof['assetBefore']==proof['assetEnd']
        and proof['decompressedProgramSHA256']=='0f57fdd37ba17c4f729fc3342ba8719e625e544a3728cf487b33b20c1994e78a',
        'Current native TeamColour program proof failed')
    asset=proof['assetBefore'];require(Path(asset['path']).stat().st_size==asset['bytes']
        and sha(asset['path'])==asset['sha256'],'Installed native shader asset changed')
    return dict(proof_file=str(path),proof_sha256=sha(path),asset=asset,program_sha256=proof['decompressedProgramSHA256'])

class PageProofs(Mapping):
    """Rehash one bounded original page proof at a time while marker() checks all slots."""
    def __init__(self,root,rows):
        self.root=Path(root).resolve();self.rows={}
        for row in rows:
            key=(row['action'],row['page'])
            require(key not in self.rows,'Duplicate full conversion page proof')
            self.rows[key]=row['proof']
    def __len__(self):return len(self.rows)
    def __iter__(self):return iter(self.rows)
    def __getitem__(self,key):
        row=self.rows[key];path=Path(row['file']).resolve()
        require(path.is_relative_to(self.root/'proofs') and path.stat().st_size==row['bytes']<=8*2**20
            and sha(path)==row['sha256'],'Conversion page proof changed or escaped root')
        return bounded_json(path)

def verify_dds_conversion(result_path):
    result_path=Path(result_path).resolve();result=bounded_json(result_path)
    require(result.get('schema')=='cat-first-test-dds-pair-pilot/1' and result.get('complete') is True
        and result.get('errors')==[],'Complete successful full conversion required')
    verify_conversion_sources(result)
    contract,baseline=load_dds_contract(result['source_ref']);bank=contract.SourceBank(R,baseline)
    source=bank.verify();require(source==result['source_bank_before']==result['source_bank_after'],
        'Accepted PNG source-bank bookends changed')
    shader=native_shader(bank)
    require(result['native_shader_before']==result['native_shader_after']
        and shader['asset']==result['native_shader_after']['asset']
        and shader['program_sha256']==result['native_shader_after']['program_sha256']
        and shader['proof_sha256']==result['native_shader_after']['proof_sha256'],'Native shader conversion bookends changed')
    full,closed=result['full'],result['bank']
    require(full['mode']=='all' and full['passed'] is True and full['bank_published'] is True
        and full['pairs_completed']==full['pairs_required']==106 and full['frames_checked']==12032
        and len(full['pages'])==106,'Every complete native page/frame proof required')
    require(closed['complete'] is True and (closed['files'],closed['DDS_pages'],closed['pairs'],
        closed['actions'],closed['frames'],closed['page_proofs'])==(233,212,106,17,12032,106),'Closed DDS bank coverage changed')
    art=Path(closed['directory']).resolve();require(art==result_path.parent/'art','DDS bank escaped conversion output')
    proofs=PageProofs(result_path.parent,full['pages'])
    marker=bank.marker(proofs)  # Original exact slot/alternate and immutable source/policy binding.
    require((art/'dds-bank.tsv').read_bytes()==marker and sha(art/'dds-bank.tsv')==closed['marker_sha256']
        and sha(art/'sha256.tsv')==closed['inventory_sha256'],'Closed DDS marker/inventory changed')
    rows={}
    for line in (art/'sha256.tsv').read_text(encoding='utf8').splitlines():
        fields=line.split('\t');require(len(fields)==2 and re.fullmatch('[0-9a-f]{64}',fields[0]),'Malformed DDS inventory')
        digest,name=fields;path=relative_path(art,name)
        require(name not in rows and path.is_file() and sha(path)==digest,'DDS payload changed or repeated: '+name)
        rows[name]=digest
    require(len(rows)==232 and {p.relative_to(art).as_posix() for p in art.rglob('*') if p.is_file()}==set(rows)|{'sha256.tsv'},
        'Unknown or missing closed DDS files')
    expected={name:digest for name,digest in bank.inventory.items() if not name.endswith('.png')}
    for key in proofs:
        proof=proofs[key]
        for record in proof['records']:
            require(record['target'] not in expected,'Duplicate converted DDS target')
            expected[record['target']]=record['newSHA256']
    expected['dds-bank.tsv']=closed['marker_sha256']
    require(rows==expected and sum(name.endswith('.dds') for name in rows)==212,'DDS domain differs from original page proofs')
    rows['sha256.tsv']=closed['inventory_sha256']
    require(sum((art/name).stat().st_size for name in rows)==closed['payload_bytes'],'Closed DDS bank length changed')
    receipt=dict(result_file=str(result_path),result_sha256=sha(result_path),source_ref=result['source_ref'],
        marker_sha256=closed['marker_sha256'],inventory_sha256=closed['inventory_sha256'],files=233,
        actions=17,frames=12032,pairs=106,DDS_pages=212,current_shader=shader,
        actual_game_or_Unity_verified=False,source_inventory_sha256=SOURCE_INVENTORY)
    return bank,result,rows,receipt

def verify_managed_result(path,ref,export):
    path=Path(path).resolve();proof=bounded_json(path)
    require(re.fullmatch('[0-9a-f]{40}',ref) and re.fullmatch('[0-9a-f]{40}',proof.get('source_ref','')),
            'Committed shipping and managed fixture references required')
    require(proof.get('complete') is True and proof.get('managed_fixture_executed') is True
        and proof.get('exported_sources_preserved') is True and proof.get('persistent_environment_unchanged') is True
        and proof.get('source_inventory_sha256')==SOURCE_INVENTORY,'Successful source-bound DDS managed fixture required')
    contract=proof['shipping_contract']
    require(contract.get('shipping_CAT_DDS') is True and contract.get('shipping_assembly_version')=='0.1.1'
        and contract.get('shipping_package_metadata_version')=='0.1.1'
        and set(contract['qualified_compile_links'])==set(QUALIFIED_EXTERNAL),'DDS shipping source/version contract failed')
    required=set(QUALIFIED_EXTERNAL)|{'runtime/cataphract-test/'+name for name in
        ('CataphractTest.csproj','info.json','src/ArtBank.cs','src/CatDdsBank.cs','src/Plugin.cs')}
    require(required<=proof['source_sha256'].keys(),'Managed fixture compiler/source closure incomplete')
    for name,digest in proof['source_sha256'].items():
        require((name.startswith('runtime/cataphract-test/') or name in QUALIFIED_EXTERNAL)
            and hashlib.sha256(git('show',ref+':'+name)).hexdigest()==digest
            and hashlib.sha256(git('show',proof['source_ref']+':'+name)).hexdigest()==digest
            and sha(relative_path(export,name))==digest,'Managed fixture source drift: '+name)
    commands=proof['commands'];fixture=proof['fixture']
    require(len(commands)==2 and all(row['exit_code']==0 for row in commands)
        and fixture.get('complete') is True and fixture.get('assemblySha256')==proof['fixture_assembly_sha256'],
        'Managed DDS fixture execution failed')
    assembly=Path(commands[1]['command'][1]);require(sha(assembly)==proof['fixture_assembly_sha256'],
        'Executed managed fixture assembly changed')
    return dict(file=str(path),sha256=sha(path),fixture_assembly=str(assembly),fixture_sha256=sha(assembly),
        source_ref=proof['source_ref'],shipping_source_ref=ref,
        reuse_policy='Every managed/compiler source byte matches both committed references and the shipping export',
        actual_game_or_Unity_verified=False)

def qualification_export(qualification):
    export=Path(qualification['info']).parents[2]
    require(set(QUALIFIED_EXTERNAL)<=qualification['sourceExport'].keys(),'Qualified DDS compiler closure incomplete')
    for name,digest in qualification['sourceExport'].items():
        require(sha(relative_path(export,name))==digest
            and hashlib.sha256(git('show',qualification['sourceCommit']+':'+name)).hexdigest()==digest,
            'Qualified source export changed: '+name)
    return export

def installed_baseline():
    """Capture the CURRENT rollback bytes, not a historical DLL/version assumption."""
    root=GAME/'BepInEx/plugins/ByzantineCataphractTest'
    require(root.is_dir() and not (root/'art_dds').exists(),'Initial DDS upgrade requires untouched accepted PNG installation')
    inventory=root/'art/sha256.tsv';require(sha(inventory)==SOURCE_INVENTORY,'Installed accepted PNG inventory changed')
    for line in inventory.read_text(encoding='utf8').splitlines():
        digest,name=line.split('\t');require(sha(relative_path(root/'art',name))==digest,'Installed accepted PNG payload changed')
    files={p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
    require(len([name for name in files if name.startswith('art/')])==232,'Installed accepted PNG file domain changed')
    config=GAME/'BepInEx/config'
    configs={p.relative_to(config).as_posix():sha(p) for p in sorted(config.rglob('*')) if p.is_file()}
    dependencies=pins()
    require((root/'art/units.sha256').read_text().strip()==dependencies['BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'],
            'Current Units DLL no longer matches the unchanged accepted source binding')
    return dict(files=files,configs=configs,dependencyPins=dependencies,source_inventory_sha256=SOURCE_INVENTORY)
def currency(out):run(['pwsh','-NoProfile','-NonInteractive','-File',str(R/'tools/dependencies/check_script_extender.ps1'),'-GamePath',str(GAME),'-OutputPath',str(out/'currency.json')],out/'currency.log');assert read(out/'currency.json')['current']

def storage(out,protect,gib):
    run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',
        str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','FreeSpace',
        '-ProtectPath',str(protect),'-RequiredGiB',str(gib)],Path(out)/'storage.log')
def qualify(a):
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False);ref=git('rev-parse',a.ref+'^{commit}').decode().strip();files=committed('runtime/cataphract-test',ref)
    links=compiler_links(ref)
    for path in links:files+=committed(path,ref)
    export=out/'source';export.mkdir();rows={}
    for name in files:
        dest=export/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(git('show',ref+':'+name));rows[name]=sha(dest)
    dds=getattr(a,'art_format','png')=='dds';managed=None
    require(dds or not links,'DDS shipping sources require explicit --format dds')
    if dds:
        require(links==QUALIFIED_EXTERNAL and getattr(a,'dds_check',None),'Explicit source-bound DDS managed result required')
        info=read(export/'runtime/cataphract-test/info.json')
        require(info['Version']=='0.1.1','Committed DDS package metadata must be0.1.1')
        managed=verify_managed_result(a.dds_check,ref,export)
    before=pins();write(out/'inputs.json',before);currency(out)
    run(['py','-3','-X','utf8',str(export/'runtime/cataphract-test/build_check.py'),'--source-ref',ref],out/'build-check.log',cwd=export,timeout=600)
    dll=export/'runtime/cataphract-test/bin/Release/net481/ByzantineCataphractTest.dll'
    assert before==pins(),'Dependency changed during qualification; requalify'
    run(['dotnet',str(R/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'),'--game',str(GAME),'--plugin',str(dll),'--native','--json',str(out/'candidate-abi.json')],out/'candidate-abi.log')
    extra={}
    if dds:
        plugins=read(out/'candidate-abi.json')['Plugins']
        require(len(plugins)==1 and plugins[0]['Assembly']=='ByzantineCataphractTest 0.1.1.0'
            and plugins[0]['Status']=='OK' and plugins[0]['Sha256'].lower()==sha(dll),'Actual shipping DDS assembly version/ABI failed')
        require(verify_managed_result(a.dds_check,ref,export)==managed,'Managed fixture evidence changed during shipping build')
        extra=dict(artFormat='dds',version='0.1.1',managedDDS=managed,
            info=str(export/'runtime/cataphract-test/info.json'),info_sha256=sha(export/'runtime/cataphract-test/info.json'))
        require(all(sha(export/name)==digest for name,digest in rows.items()) and before==pins(),
                'Shipping source/dependency bookend changed')
    write(out/'qualification.json',{'passed':True,'state':'QUALIFIED_OFFLINE_NOT_INSTALLED','sourceCommit':ref,'sourceExport':rows,'dll':str(dll),'dll_sha256':sha(dll),'dependencyPins':before,'currency':read(out/'currency.json'),'checks':'actual production clock, installed metadata, simulated production lifecycle; no actual Unity/MonoMod/game launch yet',**extra})

def stage_file(source,target,digest):
    """Prefer a verified hardlink; copy only for known link capability failures."""
    source,target=Path(source),Path(target)
    require(not target.exists(),'Preserve existing staged release file')
    size=source.stat().st_size;mode='hardlink';failure=None
    try:os.link(source,target)
    except OSError as error:
        if error.errno not in (errno.EPERM,errno.EACCES,errno.EXDEV,errno.ENOTSUP) and getattr(error,'winerror',None) not in (5,50,1314):
            raise
        mode='copy';failure=dict(errno=error.errno,winerror=getattr(error,'winerror',None),reason=str(error))
        with source.open('rb') as incoming,target.open('xb') as outgoing:
            shutil.copyfileobj(incoming,outgoing,1024*1024)
    require(source.stat().st_size==target.stat().st_size==size and sha(source)==sha(target)==digest,
            'Staged release input bytes/hash changed')
    return dict(mode=mode,bytes=size,sha256=digest,hardlink_failure=failure)

def package_dds(a,qualification):
    require(qualification.get('artFormat')=='dds' and qualification.get('version')=='0.1.1'
        and getattr(a,'dds_result',None),'Explicit qualified0.1.1 DDS conversion result required')
    binary_inputs(qualification['sourceCommit'])
    source=Path(qualification['dll']);info=Path(qualification['info'])
    require(sha(source)==qualification['dll_sha256'] and sha(info)==qualification['info_sha256']
        and read(info)['Version']=='0.1.1','Qualified shipping DDS outputs changed')
    managed=qualification['managedDDS']
    export=qualification_export(qualification)
    require(verify_managed_result(managed['file'],qualification['sourceCommit'],export)==managed,'DDS managed qualification drift')
    bank,conversion,inventory,proof=verify_dds_conversion(a.dds_result)
    art=Path(conversion['bank']['directory']).resolve()
    require(Path(a.art).resolve()==art,'Package art must be the exact closed DDS directory')
    baseline=installed_baseline();require(baseline['dependencyPins']==qualification['dependencyPins'],'Qualification dependency drift')
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False)
    storage(out,out,2)  # Includes the one concrete bundle if the filesystem refuses hardlinks.
    root=out/'ByzantineCataphractTest';root.mkdir();rows=[]
    def add(path,relative,digest,producer):
        target=relative_path(root,relative);target.parent.mkdir(parents=True,exist_ok=True)
        transport=stage_file(path,target,digest)
        row=dict(target='BepInEx/plugins/ByzantineCataphractTest/'+relative,
            source=target.relative_to(out).as_posix(),sha256=digest,sourceCommit=producer,version='0.1.1',package=transport)
        if relative in baseline['files']:row['replaces']=baseline['files'][relative]
        rows.append(row)
    add(source,'ByzantineCataphractTest.dll',qualification['dll_sha256'],qualification['sourceCommit'])
    add(info,'info.json',qualification['info_sha256'],qualification['sourceCommit'])
    for name,digest in sorted(inventory.items()):add(art/name,'art_dds/'+name,digest,conversion['source_ref'])
    require(baseline==installed_baseline() and verify_dds_conversion(a.dds_result)[3]==proof,
            'Current installation or closed source changed during packaging')
    require(len(rows)==235 and {row['target'] for row in rows if 'replaces' in row}=={
        'BepInEx/plugins/ByzantineCataphractTest/ByzantineCataphractTest.dll',
        'BepInEx/plugins/ByzantineCataphractTest/info.json'},'DDS upgrade may replace only current DLL/info')
    write(out/'new-files.json',rows)
    write(out/'release.json',dict(schema=2,artFormat='dds',version='0.1.1',
        sourceCommit=qualification['sourceCommit'],producerCommit=conversion['source_ref'],
        packagerCommit=git('log','-1','--format=%H','--','runtime/cataphract-test/release.py').decode().strip(),
        qualification=qualification,dds_conversion=proof,baseline=baseline,
        install_plan_sha256=sha(out/'new-files.json'),installed=False,author_game_acceptance='pending',
        policy='Accepted /art is preserved byte-for-byte; explicit marker selects sibling/art_dds. No runtime quality or launch claim'))
    print('CLOSED DDS PACKAGE',len(rows),'files; accepted PNG/art untouched',flush=True)
def package(a):
    qualification=read(a.qualification);assert qualification['passed'] and qualification['dependencyPins']==pins(),'Qualification dependency drift'
    if getattr(a,'art_format','png')=='dds':return package_dds(a,qualification)
    require(qualification.get('artFormat','png')=='png','DDS qualification requires explicit DDS packaging')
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
def bundle_files(bundle,release):
    require(sha(bundle/'new-files.json')==release['install_plan_sha256'],'Install plan changed after sealing')
    rows=read(bundle/'new-files.json');sources=set()
    for row in rows:
        name=row['source'];require(row['target']=='BepInEx/plugins/'+name
            and name.startswith('ByzantineCataphractTest/'),'Install target/source differs')
        path=relative_path(bundle,name)
        require(name not in sources and sha(path)==row['sha256'],'Candidate source changed or repeated')
        sources.add(name)
    require(sources=={p.relative_to(bundle).as_posix() for p in (bundle/'ByzantineCataphractTest').rglob('*') if p.is_file()},
            'Candidate file domain changed')
    require(sha(bundle/'ByzantineCataphractTest/ByzantineCataphractTest.dll')==release['qualification']['dll_sha256'],
            'Qualified candidate DLL changed')
    return rows

def install_dds(a,bundle,release):
    """Hold the maintained shared lock across current verification and its ABI installer."""
    require(release.get('version')=='0.1.1','Unknown DDS release version')
    rows=bundle_files(bundle,release);qualification=release['qualification']
    _,conversion,inventory,proof=verify_dds_conversion(release['dds_conversion']['result_file'])
    require(proof==release['dds_conversion'],'Sealed full DDS conversion changed')
    expected={'ByzantineCataphractTest/'+name for name in ('ByzantineCataphractTest.dll','info.json')}
    expected|={'ByzantineCataphractTest/art_dds/'+name for name in inventory}
    require({row['source'] for row in rows}==expected and len(rows)==235
        and read(bundle/'ByzantineCataphractTest/info.json')['Version']=='0.1.1','DDS install domain/version changed')
    for row in rows:
        relative=row['source'].removeprefix('ByzantineCataphractTest/')
        require(row['version']=='0.1.1' and row.get('replaces')==release['baseline']['files'].get(relative),
                'DDS target replacement differs from current sealed baseline')
        if relative.startswith('art_dds/'):
            require(row['sha256']==inventory[relative.removeprefix('art_dds/')],'DDS payload differs from closed source')
    require(sha(bundle/'ByzantineCataphractTest/info.json')==qualification['info_sha256'],'Qualified DDS metadata changed')
    managed=qualification['managedDDS'];export=qualification_export(qualification)
    require(verify_managed_result(managed['file'],release['sourceCommit'],export)==managed,'Managed DDS qualification changed')
    sys.path.insert(0,str(R/'tools/game_install'))
    import install_lock
    require(Path(install_lock.__file__).resolve()==(R/'tools/game_install/install_lock.py').resolve(),
            'Foreign install lock module loaded')
    committed('tools/game_install/install_lock.py',git('log','-1','--format=%H','--','tools/game_install/install_lock.py').decode().strip())
    token=install_lock.acquire(str(GAME),'Cataphract DDS release','Install sealed0.1.1 DDS sibling; preserve acceptedPNG')
    require(token is not None,'Shared game installation lock is held')
    primary=None
    try:
        require(installed_baseline()==release['baseline'],'Current installation/config/dependencies changed; repackage')
        out=Path(a.evidence).resolve();out.mkdir(parents=True,exist_ok=False)
        storage(out,GAME/'BepInEx/plugins/ByzantineCataphractTest',2)
        currency(out)
        require(qualification['currency']['installedSha256']==read(out/'currency.json')['installedSha256'],
                'Script Extender changed after qualification')
        abi=R/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
        run(['dotnet',str(abi),'--game',str(GAME),'--native','--json',str(out/'before-abi.json')],out/'before-abi.log')
        summary=read(out/'before-abi.json')['Summary']
        require(summary['Broken']==summary['Errors']==0,'Whole installed ABI must pass before DDS upgrade')
        require(installed_baseline()==release['baseline'],'Current baseline changed under install lock')
        child=dict(ENV,BYZANTINE_INSTALL_LOCK_TOKEN=token.removeprefix('nested:'))
        command=['py','-3','-X','utf8',str(R/'tools/abi/install_abi_migration.py'),'--game',str(GAME),
            '--bundle',str(bundle),'--receipt-dir',str(out/'receipts')]
        if a.dry_run:command+=['--dry-run']
        run(command,out/'install.log',timeout=900,env=child)
        current_root=GAME/'BepInEx/plugins/ByzantineCataphractTest'
        require(all(sha(current_root/name)==digest for name,digest in release['baseline']['files'].items()
            if name.startswith('art/')),'Accepted PNG art changed after maintained transaction')
        write(out/'RESULT.json',dict(state='DRY_RUN_ONLY' if a.dry_run else 'INSTALLED_NATIVE_LAUNCH_AND_AUTHOR_QA_PENDING',
            release_sha256=sha(bundle/'release.json'),baseline=release['baseline'],
            accepted_png_art_preserved=True,maintained_installer='tools/abi/install_abi_migration.py',
            actual_startup_verified=False,author_game_acceptance='pending'))
    except BaseException as error:
        primary=error;raise
    finally:
        if not install_lock.release(str(GAME),token):
            error=RuntimeError('Shared install lock release failed; preserve transaction evidence')
            if primary is not None:raise BaseExceptionGroup('DDS install and lock release failed',[primary,error])
            raise error

def install(a):
    bundle=Path(a.bundle).resolve();release=read(bundle/'release.json');assert release['qualification']['dependencyPins']==pins(),'Installed dependencies changed; requalify'
    binary_inputs(release['sourceCommit']);committed('runtime/cataphract-test/release.py',release['packagerCommit'])
    if release.get('artFormat')=='dds':return install_dds(a,bundle,release)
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
def main(argv=None):
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='command',required=True)
    q=sp.add_parser('qualify');q.add_argument('--ref',required=True);q.add_argument('--out',required=True);q.add_argument('--format',dest='art_format',choices=('png','dds'),default='png');q.add_argument('--dds-check');q.set_defaults(fn=qualify)
    q=sp.add_parser('package');q.add_argument('--qualification',required=True);q.add_argument('--art',required=True);q.add_argument('--out',required=True);q.add_argument('--format',dest='art_format',choices=('png','dds'),default='png');q.add_argument('--dds-result');q.set_defaults(fn=package)
    q=sp.add_parser('install');q.add_argument('--bundle',required=True);q.add_argument('--evidence',required=True);q.add_argument('--dry-run',action='store_true');q.set_defaults(fn=install)
    a=p.parse_args(argv);a.fn(a)

if __name__=='__main__':main()
