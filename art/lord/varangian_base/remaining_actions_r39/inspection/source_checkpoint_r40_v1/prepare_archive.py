"""Exact reversible text copies of actual R40 source closure; no native assets."""
import argparse
import hashlib
import json
from pathlib import Path
import re

OWN=Path(__file__).resolve().parent
SHA=lambda value:hashlib.sha256(value).hexdigest()
TEXT={'.py','.ps1','.json','.md','.toml','.txt'}
SUPPORT=('arm_gold_r40','cape_bend_observer_r40','cape_bend_observer_r40_v2',
         'cape_bend_trial_r40','cape_inspection_bend012_r40_v3','cape_inspection_r40',
         'cape_inspection_r40_v2','cape_shell_probe_r40')


def write_new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data)


def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--solve-freeze',type=Path,required=True);p.add_argument('--media-root',type=Path,required=True)
    p.add_argument('--roots',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
    a=p.parse_args();repo=a.repo.resolve();work=a.work.resolve()
    assert not work.exists() and not (OWN/'MANIFEST.json').exists(),'Fresh archive/work required'
    roots=json.loads(a.roots.read_text(encoding='utf-8-sig'))
    assert set(roots)=={'WORK','BACKUP','LEGACY_BACKUP','BLENDER','WINDOWS','USER'}
    roots['REPO']=str(repo)
    bindings={}
    for label,root in roots.items():
        assert isinstance(root,str) and '\n' not in root and '\r' not in root
        forward=root.replace('\\','/');backward=forward.replace('/','\\')
        for suffix,value in [('FWD',forward),('BSL',backward),('ESC',backward.replace('\\','\\\\'))]:
            bindings['__R39_BIND_'+label+'_'+suffix+'__']=value
    ordered=sorted(bindings.items(),key=lambda q:len(q[1]),reverse=True)
    def sanitize(text):
        for marker,value in ordered:text=text.replace(value,marker)
        assert re.search(r'Users[\\/]+[A-Za-z]+[\\/]',text) is None,'Unbound personal path'
        return text
    selected={};excluded={};authorities={}
    def ingest(mapping,role):
        for locator,digest in mapping.items():
            path=Path(locator).resolve()
            if not path.is_relative_to(repo) or path.suffix.lower() not in TEXT:
                excluded[str(path)]={'sha256':digest,'role':role};continue
            raw=path.read_bytes();assert SHA(raw)==digest,('Actual frozen source changed',path)
            if path in selected:assert selected[path]['sha256']==digest,'Conflicting frozen source identities'
            else:selected[path]={'sha256':digest,'roles':[]}
            if role not in selected[path]['roles']:selected[path]['roles'].append(role)
    solve=json.loads(a.solve_freeze.read_text(encoding='utf-8-sig'))
    authorities['actual_solve_freeze_sha256']=SHA(a.solve_freeze.read_bytes())
    ingest(solve['dependencies'],'final_solve_declared_dependency')
    ingest(solve['prepared_sha256'],'final_solve_prepared_input')
    freezes=[]
    for view in ('front_quarter','rear_quarter','right_side'):
        bank=a.media_root/('caped_scan_'+view+'_v1');fp=bank/'FREEZE.json'
        freeze=json.loads(fp.read_text());spec=json.loads((bank/'SPEC.json').read_text())
        assert SHA((bank/'SPEC.json').read_bytes())==freeze['spec_sha256']
        assert spec['scene']['sha256']=='45108085659ef56df8f1e15044a81fbe3ff5c9cd3081ea53f0f19ef755e55acc'
        assert spec['cape_object']=='Lord_R39_Native_Cape_inspection_bend012_r40'
        ingest(freeze['recipes'],'final_media_recipe_'+view)
        ingest(freeze['input_hashes'],'final_media_declared_input_'+view)
        freezes.append({'view':view,'freeze_sha256':SHA(fp.read_bytes()),'spec_sha256':freeze['spec_sha256']})
    authorities['actual_media_freezes']=freezes
    inspection=repo/'art/lord/varangian_base/remaining_actions_r39/inspection'
    for name in SUPPORT:
        for path in (inspection/name).rglob('*'):
            if path.is_file() and path.suffix=='.py' and '__pycache__' not in path.parts:
                ingest({str(path):SHA(path.read_bytes())},'R40_original_or_failed_recipe_support')
    for name in ('FAILED_STAMP_API_R1.md',):
        path=inspection/'arm_gold_r40'/name
        if path.exists():ingest({str(path):SHA(path.read_bytes())},'R40_preserved_failure_explanation')
    for name in ('prepare_archive.py','restore.py','test_restore.py'):
        path=OWN/name;ingest({str(path):SHA(path.read_bytes())},'archive_generation_and_exact_recovery_tool')
    work.mkdir(parents=True)
    files=[];originals={}
    for source,record in sorted(selected.items(),key=lambda q:q[0].as_posix().casefold()):
        raw=source.read_bytes();assert SHA(raw)==record['sha256']
        text=raw.decode('utf-8');assert '__R39_BIND_' not in text or source.parent==OWN,'Reserved marker in original'
        lines=text.split('\n');crlf=[i for i,line in enumerate(lines) if line.endswith('\r')]
        normalized='\n'.join(line[:-1] if line.endswith('\r') else line for line in lines)
        assert '\r' not in normalized,'Bare CR needs explicit byte treatment'
        data=sanitize(normalized).encode('utf-8');relative=source.relative_to(repo)
        target=Path('files')/relative;target=target.with_name(target.name+'.snap')
        write_new(OWN/target,data)
        files.append({'path':target.as_posix(),'source_locator':sanitize(str(source)),
            'repo_relative_source':relative.as_posix(),'original_filename':source.name,
            'original_sha256':SHA(raw),'original_bytes':len(raw),'sanitized_sha256':SHA(data),'sanitized_bytes':len(data),
            'bindings':sorted(marker for marker in bindings if marker in data.decode('utf-8')),
            'original_crlf_line_indices':crlf,'role':record['roles']})
        originals[str(source)]=SHA(raw)
    manifest={'schema':'lord_r40_reversible_source_checkpoint/1','files':files,'binding_markers':sorted(bindings),
        'authority':authorities,'generator_sha256':SHA(Path(__file__).read_bytes()),
        'scope':'Actual final solve/media declared repo-local text source closure plus explicitly owned R40 arm-gold/cloth trial/observer failure recipes. Nonlaunchable reversible snapshots; not complete runtime/assets or visual/author/game approval.',
        'media_and_native_assets_excluded':True,'local_bindings_external':True,
        'original_CRLF_files':sum(bool(row['original_crlf_line_indices']) for row in files),
        'payload_bytes':sum(row['sanitized_bytes'] for row in files),'excluded_external_or_asset_input_count':len(excluded)}
    write_new(OWN/'MANIFEST.json',(json.dumps(manifest,indent=2)+'\n').encode())
    write_new(OWN/'.gitattributes',b'* -text\n')
    write_new(work/'LOCAL_BINDINGS.json',(json.dumps(bindings,indent=2)+'\n').encode())
    write_new(work/'LOCAL_INPUT_LOCATORS.json',(json.dumps({'selected':originals,'excluded':excluded,
        'solve_freeze':str(a.solve_freeze),'media_root':str(a.media_root)},indent=2)+'\n').encode())
    for source,digest in originals.items():assert SHA(Path(source).read_bytes())==digest,'Original changed while snapshotting'
    print(json.dumps({'status':'EXACT REVERSIBLE SOURCE SNAPSHOTS PREPARED; RECOVERY TEST PENDING',
        'files':len(files),'payload_bytes':manifest['payload_bytes'],'original_CRLF_files':manifest['original_CRLF_files'],
        'manifest_sha256':SHA((OWN/'MANIFEST.json').read_bytes()),'native_launches':0,'original_writes':0},indent=2))


if __name__=='__main__':main()
