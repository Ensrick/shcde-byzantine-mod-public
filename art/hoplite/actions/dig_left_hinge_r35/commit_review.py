"""Commit exact owned art plus only Hoplite hunks in shared tracking files.

Private index preserves other chats' staged files. Shared tracked documents are
rebuilt from HEAD with only the named Hoplite changes. CAS protects moving HEAD;
only committed owned entries are refreshed in the user's otherwise-unchanged
index. No reset, stash, sweep, runtime build or deployment occurs.
"""
import hashlib,json,os,subprocess,uuid
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def run(*args,env=None,input=None):
    p=subprocess.run(['git',*args],cwd=ROOT,env=env,input=input,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode:raise RuntimeError('git '+args[0]+': '+(p.stderr+p.stdout).decode(errors='replace')[-2000:])
    return p.stdout
def subjects(value):
    if isinstance(value,dict):
        yield value
        for x in value.values():yield from subjects(x)
    elif isinstance(value,list):
        for x in value:yield from subjects(x)
def main():
    head=run('rev-parse','HEAD').decode().strip()
    index=Path(run('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute():index=ROOT/index
    digest=hashlib.sha256(index.read_bytes()).hexdigest()
    before=run('ls-files','--stage').decode().splitlines()
    private=H/'out'/('private_index_'+uuid.uuid4().hex)
    env=dict(os.environ);env['GIT_INDEX_FILE']=str(private.resolve())
    run('read-tree',head,env=env)
    paths=['art/hoplite/actions/dig_left_hinge_r35','art/hoplite/review/dig_left_hinge_r35',
           'art/hoplite/actions/DIG_CURRENT.json','art/hoplite/actions/dig_reset_r34/render_author_directions.py',
           'art/hoplite/actions/dig_reset_r34/assemble_author_directions.py','art/hoplite/review/dig_reset_r34/author_four_directions_r1']
    run('add','--',*paths,env=env)
    force=[p for p in (H/'out').iterdir() if p.is_file() and p.suffix in ('.json','.py')]
    force += [H/'out/DIAGNOSTIC_TRUE_REST_LEFT.blend',H/'out/blade_return_refined_GEOMETRY_FAILED.blend']
    audit=H.parent/'dig_reset_r34/out/left_hinge_audit_r1'
    force += [p for p in audit.iterdir() if p.suffix in ('.json','.py')]
    for name in ('left_hinge_geometry_r2','left_hinge_skin_independent'):
        force += [p for p in ((audit.parent/(name+'.py')),(audit.parent/(name+'.json'))) if p.exists()]
    run('add','-f','--',*[p.relative_to(ROOT).as_posix() for p in force],env=env)
    shared={}
    current=json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes())
    base=json.loads(run('show',head+':PROJECT_WORK_ITEMS.json'))
    for identifier,fields in (('U-HOP',('current_parts',)),('U-HOP-02',('evidence','status'))):
        src=next(r for r in subjects(current) if r.get('id')==identifier)
        dst=next(r for r in subjects(base) if r.get('id')==identifier)
        for field in fields:dst[field]=src[field]
    shared['PROJECT_WORK_ITEMS.json']=(json.dumps(base,indent=2)+'\n').encode()
    for name in ('ISSUES.md','WORK_LOG.md','DESIGN.md'):
        base_text=run('show',head+':'+name).decode()
        # Another chat's working-copy note can contain legacy encoded bytes.
        # Read those losslessly; only our own ASCII tracking lines are selected.
        now=(ROOT/name).read_bytes().decode('utf-8',errors='surrogateescape')
        if name=='ISSUES.md':
            for marker in ('| U-HOP |','| U-HOP-02 -'):
                replacement=next(line for line in now.splitlines() if line.startswith(marker))
                old=next(line for line in base_text.splitlines() if line.startswith(marker))
                base_text=base_text.replace(old,replacement,1)
        elif name=='WORK_LOG.md':
            replacement=next(line for line in now.splitlines() if line.startswith('2026-10-08 Sol Hoplite R35 left elbow'))
            old=next(line for line in base_text.splitlines() if line.startswith('2026-10-08 Sol Hoplite R34 v5 initial elbow'))
            base_text=base_text.replace(old,replacement,1)
        else:
            addition=next(line for line in now.splitlines() if line.startswith('2026-10-08 Hoplite initial-dig correction:'))
            base_text=base_text.rstrip()+'\n\n'+addition+'\n'
        shared[name]=base_text.encode()
    # These shared paths were not staged; refuse if another chat stages them.
    if run('diff','--cached','--name-only','--',*shared).strip():raise ValueError('Shared tracking became staged; preserve it and retry deliberately')
    for name,data in shared.items():
        blob=run('hash-object','-w','--stdin',input=data).decode().strip()
        run('update-index','--add','--cacheinfo','100644,'+blob+','+name,env=env)
    changed=run('diff','--cached','--name-only',head,env=env).decode().splitlines()
    # Preserve the byte-pinned forensic script, including its existing EOF blank.
    # Check all other owned changes; do not rewrite historical evidence for style.
    preserved='art/hoplite/actions/dig_reset_r34/out/left_hinge_skin_independent.py'
    run('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check',head,'--',*[p for p in changed if p!=preserved],env=env)
    tree=run('write-tree',env=env).decode().strip()
    commit=run('commit-tree',tree,'-p',head,input=b'Repair Hoplite left elbow source hinge and publish refused pose review\n').decode().strip()
    if hashlib.sha256(index.read_bytes()).hexdigest()!=digest:raise ValueError('Shared index changed; preserved private commit '+commit)
    if run('rev-parse','HEAD').decode().strip()!=head:raise ValueError('HEAD moved; preserved private commit '+commit)
    run('update-ref','HEAD',commit,head)
    entries=run('ls-files','--stage',env=env).decode().splitlines()
    by_path={line.split('\t',1)[1]:line for line in entries}
    update=''.join(by_path[path]+'\n' for path in changed)
    run('update-index','--index-info',input=update.encode())
    after=run('ls-files','--stage').decode().splitlines()
    def foreign(lines):return {line for line in lines if line.split('\t',1)[1] not in changed}
    assert foreign(before)==foreign(after),'Unrelated index entries changed'
    receipt={'commit':commit,'parent':head,'owned_paths':changed,'unrelated_index_entries_preserved':True,'scope':'Diagnostic one initial pose and Hoplite-owned tracking only. Equipped geometry still refused; no game write.'}
    (H/'out/scoped_commit_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    private.unlink()
    print(json.dumps({'commit':commit,'owned_path_count':len(changed),'unrelated_staging_preserved':True}))
if __name__=='__main__':main()
