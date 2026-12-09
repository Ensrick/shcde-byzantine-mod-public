"""Seal/prepare the complete variant upgrade; maintained installer owns game writes.

No command launches the game. A prepared bundle is not an installed/tested build.
Use the existing Python runtime; all environment changes belong to child processes.
"""
from pathlib import Path
import argparse, hashlib, json, os, re, subprocess, sys, time

H=Path(__file__).resolve().parent; R=H.parents[2]
WORK=R/'_work/cataphract-full-variants-20261028'
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
PREFIX='BepInEx/plugins/ByzantineCataphractTest/'
UNITS_DLL='BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
UNITS_BINDING='variant-units.sha256'
ENV=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',MSBUILDDISABLENODEREUSE='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')

def read(p): return json.loads(Path(p).read_text(encoding='utf8'))
def write(p,v): Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf8')
def sha(p):
    d=hashlib.sha256()
    with Path(p).open('rb') as f:
        while b:=f.read(4*1024*1024): d.update(b)
    return d.hexdigest()
def git(*args): return subprocess.check_output(['git','-C',str(R),*args])
def owned(p):
    p=Path(p).resolve()
    if not p.is_relative_to(WORK.resolve()) or p==WORK.resolve(): raise ValueError('Output must be inside the owned Cataphract work root')
    return p
def run(command,log,timeout=600):
    if Path(log).exists(): raise ValueError('Preserve existing evidence: '+str(log))
    started=time.monotonic()
    with Path(log).open('wb') as f:
        c=subprocess.run(command,cwd=R,env=ENV,stdout=f,stderr=subprocess.STDOUT,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
    if c.returncode: raise RuntimeError(f'Exit {c.returncode}; preserve {log}')
    return {'command':command,'seconds':time.monotonic()-started,'log_sha256':sha(log)}
def pins():
    return {p.relative_to(GAME).as_posix():sha(p) for parent in ['BepInEx/core','BepInEx/plugins','BepInEx/patchers','Stronghold Crusader Definitive Edition_Data/Managed'] for p in sorted((GAME/parent).rglob('*.dll'))}
def currency(out):
    run(['pwsh','-NoProfile','-NonInteractive','-File',str(R/'tools/dependencies/check_script_extender.ps1'),'-GamePath',str(GAME),'-OutputPath',str(out/'currency.json')],out/'currency.log')
    value=read(out/'currency.json')
    if not value['current']: raise ValueError('Official dependency currency is not current')
    return value
def storage(out,gib,protect=None):
    run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','FreeSpace','-ProtectPath',str(protect or out),'-RequiredGiB',str(gib)],out/'storage.log')
def committed(ref):
    ref=git('rev-parse',ref+'^{commit}').decode().strip()
    for name in git('ls-tree','-r','--name-only',ref,'--',H.relative_to(R).as_posix()).decode().splitlines():
        if (R/name).read_bytes().replace(b'\r\n',b'\n')!=git('show',ref+':'+name): raise ValueError('Uncommitted input: '+name)
    return ref
def qualification(path):
    q=read(path)
    if q.get('passed') is not True or q['state']!='QUALIFIED_OFFLINE_NOT_INSTALLED': raise ValueError('Not a successful committed-source qualification')
    if q['dependencyPins']!=pins(): raise ValueError('Dependency drift: requalify the current installation')
    for key in ['dll','info','checks']:
        if sha(q[key])!=q[key+'_sha256']: raise ValueError('Qualified output changed: '+key)
    # Every exported compiler/test input must still be the exact committed blob.
    rel=Path('runtime/cataphract-test/full-variants-v1/bin/Release/net481/ByzantineCataphractTest.dll')
    home=Path(q['dll'])
    for _ in rel.parts: home=home.parent
    for name,digest in q['sourceExport'].items():
        if sha(home/name)!=digest or hashlib.sha256(git('show',q['sourceCommit']+':'+name)).hexdigest()!=digest:
            raise ValueError('Qualified source export changed: '+name)
    return q
def closed_bank(path):
    bank=owned(path);closed=read(bank/'CLOSED.json')
    if closed['state']!='CLOSED_NATIVE_BANK_NOT_INSTALLED' or closed['actions']!=17 or closed['banks']!=1360:
        raise ValueError('All seventeen full native action banks are required')
    if sha(bank/'catalog.tsv')!=closed['catalog_sha256'] or (bank/'catalog.sha256').read_text().strip()!=closed['catalog_sha256']:
        raise ValueError('Closed catalog changed')
    actual_attempts={p.relative_to(bank).as_posix() for p in bank.glob('*/execution_policies/*/attempt.json')}
    if actual_attempts and not closed.get('execution_policy_ledger'): raise ValueError('Applied policy evidence is missing from the closed catalog provenance')
    if closed.get('execution_policy_ledger'):
        info=closed['execution_policy_ledger'];ledger=bank/info['path']
        if not ledger.resolve().is_relative_to(bank) or sha(ledger)!=info['sha256']: raise ValueError('Changed execution-policy ledger')
        entries=read(ledger)['attempts']
        if {v['path'] for v in entries}!=actual_attempts or len(entries)!=len(actual_attempts): raise ValueError('Incomplete execution-policy evidence domain')
        for entry in entries:
            path=bank/entry['path']
            if not path.resolve().is_relative_to(bank) or sha(path)!=entry['sha256']: raise ValueError('Changed policy attempt evidence')
            policy=read(path)
            for name,digest in policy['source_files'].items():
                if not name.startswith('runtime/cataphract-test/full-variants-v1/') or hashlib.sha256(git('show',policy['source_commit']+':'+name)).hexdigest()!=digest: raise ValueError('Uncommitted memory-policy source')
            if policy['phase_end']<policy['phase_begin']: raise ValueError('Invalid policy phase range')
            if policy['phase_end']>policy['phase_begin']:
                evidence=path.parent/'image_buffer_policy.json'
                if sha(evidence)!=policy.get('buffer_evidence_sha256') or read(evidence)['not_applied_to_production']: raise ValueError('Missing actual applied-policy evidence')
                recipe=bank/policy['action']/'recipe.json'
                if sha(recipe)!=policy.get('frozen_core_recipe_sha256'): raise ValueError('Policy core recipe changed')
    input_name='art/cataphract/production/full_variants_20261028/inputs.json'
    inp=git('show',closed['producer']+':'+input_name);items=json.loads(inp)['actions']
    allowed={'catalog.tsv','catalog.sha256'};rows=[];total=0
    for item in items:
        folder=bank/item['action'];receipt=read(folder/'receipt.json');recipe=receipt['producer']
        if receipt['partial'] or receipt['source']!=item or receipt['slots']!=item['phases']*8 or receipt['phases']!=item['phases']:
            raise ValueError('Partial/changed source action: '+item['action'])
        if recipe['producer_commit']!=closed['producer'] or recipe['action']!=item or recipe['input_catalog_sha256']!=hashlib.sha256(inp).hexdigest():
            raise ValueError('Action producer drift')
        for name,digest in recipe['recipe_sha256'].items():
            raw=git('show',closed['producer']+':art/cataphract/production/full_variants_20261028/'+name)
            if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError('Uncommitted producer helper')
        if not receipt['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] or receipt['maximum_snapshot_error_m']>=4e-6 or len(receipt['banks'])!=80:
            raise ValueError('Native source fidelity gate is incomplete')
        for row in receipt['banks']:
            for suffix,digest,size in [('',row['sha256'],row['bytes']),('.idx',row['index_sha256'],row['index_bytes'])]:
                rel=item['action']+'/'+row['file']+suffix;p=bank/rel
                if rel in allowed or not p.resolve().is_relative_to(bank) or p.stat().st_size!=size or sha(p)!=digest: raise ValueError('Changed native bank: '+rel)
                allowed.add(rel);rows.append((rel,digest));total+=size
    if total!=closed['bytes']: raise ValueError('Closed bank length changed')
    rows.extend((name,sha(bank/name)) for name in ['catalog.tsv','catalog.sha256'])
    return bank,closed,rows
def verify(a):
    out=owned(a.out);out.mkdir(parents=True,exist_ok=False)
    q=qualification(a.qualification);bank,closed,rows=closed_bank(a.bank)
    step=run(['dotnet',q['checks'],'--verify-full',str(bank),'--out',str(out/'native')],out/'actual-packets.log',timeout=4*3600)
    result=(out/'native/result.txt').read_text(encoding='utf8')
    if not result.startswith('PASS '): raise ValueError('Full native decoder verification did not pass')
    write(out/'VERIFIED.json',{'status':'OFFLINE_NATIVE_PACKETS_VERIFIED_GAME_PENDING','bank':str(bank),'catalog_sha256':closed['catalog_sha256'],'checks_sha256':q['checks_sha256'],'qualification_sha256':sha(a.qualification),'result':result,'step':step,'rows':rows})
    print(result,flush=True)
def fallback():
    root=GAME/'BepInEx/plugins/ByzantineCataphractTest';art=root/'art';table={}
    for line in (art/'sha256.tsv').read_text(encoding='utf8').splitlines():
        digest,name=line.split('\t');path=art/name
        if name in table or not path.resolve().is_relative_to(art.resolve()) or sha(path)!=digest: raise ValueError('Accepted fallback art is changed: '+name)
        table[name]=digest
    actual={p.relative_to(art).as_posix() for p in art.rglob('*') if p.is_file()}
    if actual!=set(table)|{'sha256.tsv'}: raise ValueError('Fallback file domain changed')
    return root,{p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}

def units_binding(q):
    digest=q['dependencyPins'].get(UNITS_DLL)
    if type(digest) is not str or re.fullmatch('[0-9a-f]{64}',digest) is None:
        raise ValueError('Qualified Units assembly SHA-256 is missing or malformed')
    return (digest+'\n').encode('ascii')

def package(a):
    ref=committed(a.ref);q=qualification(a.qualification);bank,closed,rows=closed_bank(a.bank);v=read(a.verification)
    if v['status']!='OFFLINE_NATIVE_PACKETS_VERIFIED_GAME_PENDING' or v['bank']!=str(bank) or v['catalog_sha256']!=closed['catalog_sha256'] or v['checks_sha256']!=q['checks_sha256'] or v['qualification_sha256']!=sha(a.qualification) or v['rows']!=[list(row) for row in rows]:
        raise ValueError('Actual full native verification is missing/stale')
    original,baseline=fallback();out=owned(a.out);out.mkdir(parents=True,exist_ok=False)
    storage(out,1);currency(out)
    staged=[]
    def add(source,relative,digest,producer):
        dest=out/'ByzantineCataphractTest'/relative;dest.parent.mkdir(parents=True,exist_ok=True)
        if source.stat().st_dev!=out.stat().st_dev: raise ValueError('Use same-volume verified hardlinks; do not duplicate the full corpus')
        os.link(source,dest)
        if sha(dest)!=digest: raise ValueError('Hardlinked candidate changed')
        row={'target':PREFIX+relative,'source':dest.relative_to(out).as_posix(),'sha256':digest,'sourceCommit':producer,'version':'0.2.0'}
        if (original/relative).exists(): row['replaces']=baseline[relative]
        staged.append(row)
    add(Path(q['dll']),'ByzantineCataphractTest.dll',q['dll_sha256'],q['sourceCommit'])
    add(Path(q['info']),'info.json',q['info_sha256'],q['sourceCommit'])
    for relative,digest in rows: add(bank/relative,'variants/'+relative,digest,closed['producer'])
    # Both fallback artwork inventories retain their historical Units binding.
    # The full-variant bridge consumes the independently qualified live digest.
    binding=out/'ByzantineCataphractTest'/UNITS_BINDING
    binding.write_bytes(units_binding(q))
    row={'target':PREFIX+UNITS_BINDING,'source':binding.relative_to(out).as_posix(),
         'sha256':sha(binding),'sourceCommit':q['sourceCommit'],'version':'0.2.0'}
    if UNITS_BINDING in baseline: row['replaces']=baseline[UNITS_BINDING]
    staged.append(row)
    write(out/'new-files.json',staged)
    if q['dependencyPins']!=pins() or baseline!=fallback()[1]: raise ValueError('Installation changed during packaging')
    write(out/'release.json',{'state':'PREPARED_NOT_INSTALLED_NATIVE_LAUNCH_PENDING','version':'0.2.0','sourceCommit':q['sourceCommit'],'packagerCommit':ref,'producerCommit':closed['producer'],'qualification':q,'qualification_sha256':sha(a.qualification),'verification_sha256':sha(a.verification),'baseline':baseline,'files':len(staged),'bytes':sum((out/r['source']).stat().st_size for r in staged),'install_plan_sha256':sha(out/'new-files.json'),'author_full_pool_acceptance':'PENDING'})
    print('PREPARED',len(staged),'verified hardlinked files; not installed',flush=True)
def install(a):
    out=owned(a.out);out.mkdir(parents=True,exist_ok=False);bundle=owned(a.bundle);release=read(bundle/'release.json');committed(release['packagerCommit'])
    if release['state']!='PREPARED_NOT_INSTALLED_NATIVE_LAUNCH_PENDING' or release['qualification']['dependencyPins']!=pins() or release['baseline']!=fallback()[1]: raise ValueError('Candidate installation baseline drift')
    if sha(bundle/'new-files.json')!=release['install_plan_sha256']: raise ValueError('Candidate install plan changed')
    actual=set();rows=read(bundle/'new-files.json')
    for row in rows:
        source=bundle/row['source'];rel=Path(row['source']).as_posix()
        if not source.resolve().is_relative_to(bundle/'ByzantineCataphractTest') or row['target']!='BepInEx/plugins/'+rel or rel in actual or sha(source)!=row['sha256']: raise ValueError('Candidate file domain/hash changed')
        actual.add(rel)
    binding=bundle/'ByzantineCataphractTest'/UNITS_BINDING
    if (binding.relative_to(bundle).as_posix() not in actual
            or binding.read_bytes()!=units_binding(release['qualification'])):
        raise ValueError('Candidate Units binding differs from the qualified cohort')
    if actual!={p.relative_to(bundle).as_posix() for p in (bundle/'ByzantineCataphractTest').rglob('*') if p.is_file()}: raise ValueError('Candidate has unsealed files')
    if not a.dry_run and 'CLAIM CAT-FULL-VARIANTS-INSTALL' not in git('show','HEAD:WORK_LOG.md').decode('utf8'): raise ValueError('Commit the separate live-install claim before promotion')
    # Existing corpus is retained; only the new banks are copied into the game.
    storage(out,(release['bytes']/2**30)+4,GAME/'BepInEx/plugins/ByzantineCataphractTest');currency(out)
    command=[sys.executable,'-X','utf8',str(R/'tools/abi/install_abi_migration.py'),'--game',str(GAME),'--bundle',str(bundle),'--receipt-dir',str(out/'receipts')]
    if a.dry_run: command.append('--dry-run')
    step=run(command,out/'install.log',timeout=7200)
    write(out/'RESULT.json',{'state':'DRY_RUN_ONLY' if a.dry_run else 'INSTALLED_NATIVE_LAUNCH_AND_AUTHOR_QA_PENDING','step':step,'release_sha256':sha(bundle/'release.json')})

def main():
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='command',required=True)
    v=sp.add_parser('verify');v.add_argument('--qualification',required=True);v.add_argument('--bank',required=True);v.add_argument('--out',required=True);v.set_defaults(fn=verify)
    v=sp.add_parser('package');v.add_argument('--ref',required=True);v.add_argument('--qualification',required=True);v.add_argument('--bank',required=True);v.add_argument('--verification',required=True);v.add_argument('--out',required=True);v.set_defaults(fn=package)
    v=sp.add_parser('install');v.add_argument('--bundle',required=True);v.add_argument('--out',required=True);v.add_argument('--dry-run',action='store_true');v.set_defaults(fn=install)
    a=p.parse_args();a.fn(a)
if __name__=='__main__': main()
