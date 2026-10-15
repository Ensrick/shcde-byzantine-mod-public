"""R41 V3 bounded authority/report JSON addition to the reversible source checkpoint.

Only declared frozen mappings and explicit report descriptors are selected.
Existing V1/V2 tools and all execution dependencies remain unchanged.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

OWN=Path(__file__).resolve().parent
SHA=lambda data:hashlib.sha256(data).hexdigest()
TEXT={'.py','.ps1','.json','.md','.toml','.txt'}
TOOLS=('prepare_archive_v3.py','restore.py','test_restore.py','verify_staged_v2.py')
SMALL_JSON_LIMIT=512*1024


def write_new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(data)


def prepare(repo,plan_path,roots_path,work,out):
    repo=repo.resolve();work=work.resolve();out=out.resolve()
    assert not work.exists() and not (out/'MANIFEST.json').exists() and not (out/'files').exists(),'Fresh archive/work required'
    plan_raw=plan_path.read_bytes();plan=json.loads(plan_raw.decode('utf-8-sig'))
    assert plan['schema']=='lord_r41_frozen_source_plan/2'
    assert set(plan)=={'schema','authorities','reports'},'Exact explicit selection plan required'
    authorities=plan['authorities'];assert isinstance(authorities,list) and authorities
    reports=plan['reports'];assert isinstance(reports,list)
    roles=[row['role'] for row in authorities]
    report_roles=[row['role'] for row in reports]
    for names in (roles,report_roles):
        assert len(set(names))==len(names) and all(re.fullmatch('[a-z][a-z0-9_]{0,63}',r) for r in names),'Unique bounded roles required'
    assert {'actor','cloth','media'}<={r.split('_',1)[0] for r in roles},'Actual actor/cloth/media authorities required'
    roots=json.loads(roots_path.read_text(encoding='utf-8-sig'));assert isinstance(roots,dict)
    roots['REPO']=str(repo);bindings={}
    for label,root in roots.items():
        assert re.fullmatch('[A-Z][A-Z0-9_]{0,31}',label)
        assert isinstance(root,str) and len(root)>=4 and not any(s in root for s in ('\n','\r','__R39_BIND_'))
        forward=root.replace('\\','/');backward=forward.replace('/','\\')
        for suffix,value in [('FWD',forward),('BSL',backward),('ESC',backward.replace('\\','\\\\'))]:
            bindings['__R39_BIND_'+label+'_'+suffix+'__']=value
    ordered=sorted(bindings.items(),key=lambda pair:len(pair[1]),reverse=True)
    def sanitize(text):
        for marker,value in ordered:text=text.replace(value,marker)
        assert re.search(r'Users[\\/]+[A-Za-z]+[\\/]|codex\x2druntimes',text) is None,'Unbound personal path or email'
        # Test only maximal email-token starts; retrying at every character of
        # a long JSON token causes quadratic scans even when no address exists.
        assert '@' not in text or re.search(r'(?<![\w.%+-])[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}',text) is None,'Unbound personal path or email'
        return text
    selected={};excluded={};explicit=[];authority_receipts=[];report_receipts=[]
    def ingest(mapping,role):
        assert isinstance(mapping,dict) and mapping,'Declared frozen source map missing/empty'
        for locator,digest in mapping.items():
            assert isinstance(locator,str) and Path(locator).is_absolute(),'Absolute source locator required'
            assert isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest),'Invalid frozen SHA256'
            path=Path(locator).resolve()
            if not path.is_relative_to(repo) or path.suffix.lower() not in TEXT:
                excluded[str(path)]={'sha256':digest,'role':role};continue
            raw=path.read_bytes();assert len(raw)<=2*1024*1024,'Source exceeds thin 2 MiB per-file bound'
            assert SHA(raw)==digest,'Actual declared frozen source changed'
            if path in selected:assert selected[path]['sha256']==digest,'Conflicting frozen source identities'
            else:selected[path]={'sha256':digest,'roles':[]}
            if role not in selected[path]['roles']:selected[path]['roles'].append(role)
    def small_json(descriptor,kind):
        expected={'role','path','sha256','mapping_keys'} if kind=='authority' else {'role','path','sha256'}
        assert set(descriptor)==expected,'Exact small JSON descriptor required'
        source=Path(descriptor['path']);digest=descriptor['sha256']
        assert source.is_absolute() and source.suffix.lower()=='.json','Explicit absolute JSON locator required'
        assert isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest),'Invalid explicit SHA256'
        source=source.resolve()
        assert source.stat().st_size<=SMALL_JSON_LIMIT,'Explicit JSON exceeds 512 KiB bound'
        raw=source.read_bytes();assert len(raw)<=SMALL_JSON_LIMIT,'Explicit JSON grew beyond 512 KiB bound'
        assert SHA(raw)==digest,'Actual explicit JSON changed'
        value=json.loads(raw.decode('utf-8-sig'))
        explicit.append((source,{'sha256':digest,'roles':[kind+':'+descriptor['role']],
            'kind':kind+'_json','target':Path('files')/('authorities' if kind=='authority' else 'reports')/(descriptor['role']+'.json.snap')}))
        return value
    for authority in authorities:
        freeze=small_json(authority,'authority')
        keys=authority['mapping_keys'];assert isinstance(keys,list) and keys and len(set(keys))==len(keys)
        for key in keys:
            assert isinstance(key,str) and key in freeze,'Actual mapping key missing'
            ingest(freeze[key],authority['role']+':'+key)
        authority_receipts.append({'role':authority['role'],'freeze_sha256':authority['sha256'],'mapping_keys':keys})
    for report in reports:
        small_json(report,'report')
        report_receipts.append({'role':report['role'],'sha256':report['sha256']})
    # These support only recovery; no execution dependency map is modified.
    for name in TOOLS:
        source=OWN/name
        if source.is_relative_to(repo):ingest({str(source):SHA(source.read_bytes())},'archive_only_exact_recovery_tool')
    records=[(source,{**record,'kind':'repo_source','target':Path('files')/'repo'/source.relative_to(repo).with_name(source.name+'.snap')})
        for source,record in sorted(selected.items(),key=lambda pair:pair[0].as_posix().casefold())]+explicit
    assert selected and len(records)<=256 and sum(source.stat().st_size for source,_ in records)<=8*1024*1024,'Thin source closure empty or too large'
    assert len({record['target'].as_posix().casefold() for _,record in records})==len(records),'Snapshot target collision'
    pending=[];originals={}
    for source,record in records:
        raw=source.read_bytes();assert SHA(raw)==record['sha256'],'Selected bytes changed before snapshot'
        text=raw.decode('utf-8');assert '__R39_BIND_' not in text or source.parent==OWN,'Reserved marker in original source'
        lines=text.split('\n');crlf=[i for i,line in enumerate(lines) if line.endswith('\r')]
        normalized='\n'.join(line[:-1] if line.endswith('\r') else line for line in lines)
        assert '\r' not in normalized,'Bare CR needs explicit byte treatment'
        data=sanitize(normalized).encode('utf-8');locator=sanitize(str(source))
        assert locator.startswith('__R39_BIND_'),'Source locator needs a private root binding'
        row={'path':record['target'].as_posix(),'source_locator':locator,'source_kind':record['kind'],
            'original_filename':source.name,'original_sha256':SHA(raw),'original_bytes':len(raw),
            'sanitized_sha256':SHA(data),'sanitized_bytes':len(data),
            'bindings':sorted(marker for marker in bindings if marker in data.decode('utf-8')),
            'original_crlf_line_indices':crlf,'role':record['roles']}
        if record['kind']=='repo_source':row['repo_relative_source']=source.relative_to(repo).as_posix()
        pending.append((row,data));originals[str(source)]=SHA(raw)
    # Recheck every chosen original before publishing any payload.
    for source,digest in originals.items():assert SHA(Path(source).read_bytes())==digest,'Original changed while preparing'
    work.mkdir(parents=True);out.mkdir(parents=True,exist_ok=True)
    for name in TOOLS:
        source=OWN/name;target=out/name
        if target.exists():assert target.read_bytes()==source.read_bytes(),'Archive tool differs'
        else:write_new(target,source.read_bytes())
    for row,data in pending:write_new(out/row['path'],data)
    manifest={'schema':'lord_r41_reversible_source_checkpoint/2','files':[r for r,_ in pending],
        'binding_markers':sorted(bindings),'authority':authority_receipts,'reports':report_receipts,
        'selection_plan_sha256':SHA(plan_raw),'generator_sha256':SHA(Path(__file__).read_bytes()),
        'scope':'Explicit frozen repo-local text closure, small authority/report JSONs and separate recovery tools. Not asset/runtime closure, native/visual/author/game acceptance.',
        'media_and_native_assets_excluded':True,'local_bindings_external':True,
        'original_CRLF_files':sum(bool(r['original_crlf_line_indices']) for r,_ in pending),
        'payload_bytes':sum(len(data) for _,data in pending),'excluded_external_or_asset_input_count':len(excluded),
        'repo_source_count':len(selected),'explicit_authority_count':len(authorities),'explicit_report_count':len(reports),
        'explicit_JSON_max_bytes':SMALL_JSON_LIMIT}
    write_new(out/'MANIFEST.json',(json.dumps(manifest,indent=2)+'\n').encode())
    attributes=out/'.gitattributes'
    if attributes.exists():assert attributes.read_bytes()==b'** -text\n'
    else:write_new(attributes,b'** -text\n')
    write_new(work/'LOCAL_BINDINGS.json',(json.dumps(bindings,indent=2)+'\n').encode())
    write_new(work/'LOCAL_INPUT_LOCATORS.json',(json.dumps({'selected':originals,'excluded':excluded,
        'authority_plan':str(plan_path),'authority_plan_sha256':SHA(plan_raw)},indent=2)+'\n').encode())
    for source,digest in originals.items():assert SHA(Path(source).read_bytes())==digest,'Original changed while snapshotting'
    return {'status':'EXACT REVERSIBLE SOURCE/EXPLICIT JSON SNAPSHOTS PREPARED; RECOVERY TEST PENDING',
        'files':len(pending),'payload_bytes':manifest['payload_bytes'],'original_CRLF_files':manifest['original_CRLF_files'],
        'manifest_sha256':SHA((out/'MANIFEST.json').read_bytes()),'native_launches':0,'original_writes':0}


def main():
    parser=argparse.ArgumentParser()
    for flag in ('repo','plan','roots','work'):parser.add_argument('--'+flag,type=Path,required=True)
    parser.add_argument('--out',type=Path,default=OWN)
    args=parser.parse_args()
    print(json.dumps(prepare(args.repo,args.plan,args.roots,args.work,args.out),indent=2))


if __name__=='__main__':main()
