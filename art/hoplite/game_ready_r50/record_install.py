"""Record the installed Hoplite component without promoting gameplay acceptance."""
import copy, importlib.util, json, os, subprocess, tempfile
from pathlib import Path

H=Path(__file__).resolve().parent; ROOT=H.parents[2]
OUT=Path(json.loads((H/'inputs.json').read_bytes())['external_out'])
receipt=json.loads((OUT/'install_receipt.json').read_bytes())
assert receipt['installed'] and receipt['other_units_unchanged']
assert receipt['game_acceptance']=='pending author'
authority='art/hoplite/actions/DIG_CURRENT.json'
shared=[authority,'PROJECT_WORK_ITEMS.json','ISSUES.md','WORK_LOG.md','DESIGN.md','art/hoplite/APPROVALS.md']
evidence='art/hoplite/game_ready_r50/install_receipt.json'
state='R50_INSTALLED_AUTHOR_GAMEPLAY_PENDING'
note=('2026-10-10 R50 installed ByzantinePreview0.1.9: exact approved R47/R49 motion, '
      '60 native poses x8 facings with forward digging/reverse filling in the existing60-update work window; '
      'six smooth shield patterns with clean/black beards, brighter cream-gold/white motifs and no plain spawns; '
      'sleeve joins across affected actions. Normal scale0.99; ladder0.90, existing alignment and no shadow. '
      'Whole-install ABI and23840 actual production-method checks pass; '+evidence+'. '
      'Other-unit files and behavior preserved. Author in-game acceptance pending.')
spec=importlib.util.spec_from_file_location('r50_items',ROOT/'tools/project_work_items.py')
items_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(items_module)

def update_items(base):
    value=json.loads(base);hop=next(p for p in value['deliverables'] if p['id']=='U-HOP')
    hop['current_parts']=('Accepted melee and approved source motions preserved. R50 installs approved loaded '
        'digging/reverse filling, current sleeves and six smooth shield designs for Hoplite only. '
        'The approved shared body importer remains available to other unit owners. '+evidence+'. '
        'New gameplay acceptance remains pending.')
    hop['remaining']='Author in-game dig/fill and appearance QA; existing ladder, cadence/size, voice, balance, save/editor and whole-unit acceptance.'
    for item in hop['items']:
        if item['id'] not in ('U-HOP-02','U-HOP-03','U-HOP-04','U-HOP-07'):continue
        item['status']='QA'
        if note not in item['evidence']:item['evidence']+=' '+note
        item['acceptance']={
            'U-HOP-02':'Author tests and accepts installed digging and filling, including tool grips, back shield and complete dirt cycle.',
            'U-HOP-03':'Author confirms current installed sleeve/body repair across affected actions.',
            'U-HOP-04':'Author confirms six current patterns remain readable on team colors and optional beard selection; plain spawns are excluded.',
            'U-HOP-07':'Committed complete sprites/native routing are installed and checked; author confirms the current package in game.'
        }[item['id']]
    return value

def append_line(base,line):
    b=line.encode('utf-8')
    return base if b in base.splitlines() else base.rstrip()+b'\n\n'+b+b'\n'

def merge(path,base):
    if path==authority:
        value=json.loads(base);value['dig_motion_status']=state;value['installed']=True
        c=value['current_dig_candidate'];c['state']=state;c['installed']=True;c['review_only']=False
        c['installation']={'receipt':evidence,'version':'0.1.9','game_acceptance':'pending author','native_phases':60,'facings':8,'dig_fill_updates':60}
        value['next_work']='Author tests the installed Hoplite digging and filling; retain approved source and other-unit ownership.'
        return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if path=='PROJECT_WORK_ITEMS.json':return (json.dumps(update_items(base),ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if path=='ISSUES.md':
        current=update_items((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes())
        newrows={x.split(b'|')[1].strip():x for x in items_module.render(current).splitlines()
                 if x.startswith(b'| U-HOP |') or any(x.startswith(('| U-HOP-'+i+' -').encode()) for i in ('02','03','04','07'))}
        result=[]
        for line in base.splitlines(keepends=True):
            key=line.split(b'|')[1].strip() if line.startswith(b'| U-HOP') else b''
            if key in newrows:line=newrows[key]+(b'\r\n' if line.endswith(b'\r\n') else b'\n')
            result.append(line)
        return b''.join(result)
    prefix={'WORK_LOG.md':'2026-10-10 Sol Hoplite R50 RESULT: ',
            'DESIGN.md':'2026-10-10 Hoplite R50 game delivery: ',
            'art/hoplite/APPROVALS.md':'2026-10-10 Hoplite R50 INSTALLED / GAMEPLAY PENDING: '}[path]
    return append_line(base,prefix+note)

def git(*args,data=None,env=None):
    r=subprocess.run(['git',*args],cwd=ROOT,input=data,capture_output=True,env=env)
    assert r.returncode==0,(args,r.stderr.decode(errors='replace'))
    return r.stdout
def entries():return {r.split(b'\t',1)[1]:r for r in git('ls-files','--stage','-z').split(b'\0') if r}

before=entries();owned={p.encode() for p in shared};foreign={k:v for k,v in before.items() if k not in owned}
fd,index=tempfile.mkstemp(prefix='hoplite-r50-record-',dir=ROOT/'.git');os.close(fd);Path(index).unlink()
env=dict(os.environ,GIT_INDEX_FILE=index)
try:
    for attempt in range(8):
        head=git('rev-parse','HEAD').decode().strip();git('read-tree',head,env=env)
        for path in shared:
            content=merge(path,git('show',head+':'+path));oid=git('hash-object','-w','--stdin',data=content).strip()
            git('update-index','--index-info',data=b'100644 '+oid+b'\t'+path.encode()+b'\n',env=env)
        changed=git('diff','--cached',head,'--name-only','-z',env=env).split(b'\0')
        assert all(not p or p in owned for p in changed)
        git('diff','--cached',head,'--check','--',*shared,env=env)
        tree=git('write-tree',env=env).decode().strip()
        commit=git('commit-tree',tree,'-p',head,'-m','record(hoplite): install approved digging and current shields',
                   '-m','Hoplite only. Source approval and installation recorded separately from pending author gameplay acceptance.\n\nAgent: Sol (ChatGPT Codex)').decode().strip()
        r=subprocess.run(['git','update-ref','-m','commit: Hoplite R50 installation record','HEAD',commit,head],cwd=ROOT,capture_output=True)
        if r.returncode==0:git('lfs','post-commit');break
    else:raise RuntimeError('HEAD advanced repeatedly; no ref was overwritten')
    current=entries();rows=b''
    for path in shared:
        fields=current[path.encode()].split(b'\t',1)[0].split();assert fields[2]==b'0'
        content=merge(path,git('cat-file','blob',fields[1].decode()));oid=git('hash-object','-w','--stdin',data=content).strip()
        rows+=b'100644 '+oid+b'\t'+path.encode()+b'\n'
    git('update-index','--index-info',data=rows)
    verified_entries=entries()
    assert all(verified_entries.get(k)==v for k,v in foreign.items()),'Foreign staged entry changed'
    for path in shared:
        file=ROOT/path;file.write_bytes(merge(path,file.read_bytes()))
    print('RECORDED',commit,'; foreign staging and other unit fields preserved')
finally:
    if Path(index).exists():Path(index).unlink()
