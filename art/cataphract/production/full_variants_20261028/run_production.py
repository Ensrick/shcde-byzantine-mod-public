"""One owned resumable bake job. No game, deployment, dependency or desktop writes."""
from pathlib import Path
import argparse,collections,ctypes,hashlib,json,os,subprocess,threading,time
H=Path(__file__).resolve().parent;R=H.parents[3]
class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ['totalPhysical','availablePhysical','totalPage','availablePage','totalVirtual','availableVirtual','extended']]
def available():
    v=Memory();v.length=ctypes.sizeof(v);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(v));return v.availablePhysical,v.availablePage
def sha(p):
    d=hashlib.sha256()
    with Path(p).open('rb') as f:
        while value:=f.read(4*1024*1024):d.update(value)
    return d.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def write(p,v):
    temp=p.with_suffix(p.suffix+'.new');temp.write_text(json.dumps(v,indent=2)+'\n',encoding='utf8');os.replace(temp,p)
def game_running():
    # Read-only process-name inventory; never opens, minimizes or controls a UI.
    class Entry(ctypes.Structure):
        _fields_=[('size',ctypes.c_ulong),('usage',ctypes.c_ulong),('pid',ctypes.c_ulong),('heap',ctypes.c_size_t),('module',ctypes.c_ulong),('threads',ctypes.c_ulong),('parent',ctypes.c_ulong),('priority',ctypes.c_long),('flags',ctypes.c_ulong),('exe',ctypes.c_wchar*260)]
    k=ctypes.windll.kernel32;k.CreateToolhelp32Snapshot.restype=ctypes.c_void_p;s=k.CreateToolhelp32Snapshot(2,0)
    if s in [None,ctypes.c_void_p(-1).value]:raise RuntimeError('Cannot verify whether the game is running')
    try:
        e=Entry();e.size=ctypes.sizeof(e);found=k.Process32FirstW(ctypes.c_void_p(s),ctypes.byref(e))
        while found:
            if e.exe.lower()=='stronghold crusader definitive edition.exe':return True
            found=k.Process32NextW(ctypes.c_void_p(s),ctypes.byref(e))
        return False
    finally:k.CloseHandle(ctypes.c_void_p(s))
def main():
    p=argparse.ArgumentParser();p.add_argument('--ref',required=True);p.add_argument('--out',required=True);p.add_argument('--pilot',action='store_true');p.add_argument('--only');a=p.parse_args()
    O=Path(a.out).resolve();assert O.is_relative_to((R/'_work/cataphract-full-variants-20261028').resolve());O.mkdir(parents=True,exist_ok=True)
    ref=subprocess.check_output(['git','-C',str(R),'rev-parse',a.ref+'^{commit}']).decode().strip()
    paths=list(H.glob('*.py'))+[H/'inputs.json']
    for path in paths:
        frozen=subprocess.check_output(['git','-C',str(R),'show',ref+':'+path.relative_to(R).as_posix()]);assert path.read_bytes().replace(b'\r\n',b'\n')==frozen,('Uncommitted producer',path)
    pins={str(p):sha(p) for p in paths};inp=read(H/'inputs.json')
    for path,digest in inp['recipes'].items():assert sha(R/path)==digest,('Changed approved helper',path)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
    gate=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','FreeSpace','-ProtectPath',str(O),'-RequiredGiB','1' if a.pilot else '45']
    storage=subprocess.run(gate,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(O/'storage.log').write_bytes(storage.stdout+storage.stderr);assert storage.returncode==0,'Required working reserve unavailable'
    actions=inp['actions']
    if a.pilot:actions=[v for v in actions if v['action']==(a.only or 'mace_rest')]
    elif a.only:actions=[v for v in actions if v['action']==a.only]
    for item in actions:
        folder=O/item['action'];folder.mkdir(exist_ok=True)
        if (folder/'receipt.json').exists():
            closed=read(folder/'receipt.json');assert closed['source']==item and not closed['partial'] and closed['slots']==item['phases']*8
            for bank in closed['banks']:
                assert sha(folder/bank['file'])==bank['sha256'] and sha(folder/(bank['file']+'.idx'))==bank['index_sha256']
            print('REUSE VERIFIED',item['action'],flush=True);continue
        while True:
            if (O/'STOP').exists():write(O/'JOB.json',{'state':'STOP_REQUESTED','source':ref});return
            physical,commit=available()
            # A short pilot measures this producer's actual peak under the same
            # four-GiB kill guard. It may start at the already-used bounded
            # native-pilot admission instead of waiting on the full-job estimate.
            admission=8.5 if a.pilot else 11.5
            if not game_running() and physical>admission*2**30 and commit>12*2**30:break
            write(O/'JOB.json',{'state':'WAITING_FOR_GAME_OR_RESOURCE_RESERVE','source':ref,'physical_bytes':physical,'commit_bytes':commit});time.sleep(15)
        assert all(sha(Path(p))==v for p,v in pins.items()),'Producer changed during bake'
        attempt=1
        while (folder/f'job{attempt}.json').exists():attempt+=1
        command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2','--python-exit-code','1','--python',str(H/'export_action.py'),'--','--action',item['action'],'--out',str(O),'--producer',ref]
        if a.pilot:command+=['--limit','2']
        tail=collections.deque(maxlen=800);start=time.monotonic();record={'source':ref,'command':command,'started':time.time(),'state':'RUNNING','initial_physical':physical,'initial_commit':commit,'minimum_physical':physical,'minimum_commit':commit,'pilot':a.pilot,'physical_kill_GiB':4}
        log=(folder/f'job{attempt}.log').open('w',encoding='utf8');err=(folder/f'job{attempt}.err').open('wb')
        child=subprocess.Popen(command,cwd=R,env=env,stdout=subprocess.PIPE,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        record['pid']=child.pid;write(folder/f'job{attempt}.json',record);write(O/'JOB.json',record)
        k=ctypes.windll.kernel32;handle=k.OpenProcess(0x0200|0x0400,False,child.pid)
        if handle:k.SetProcessAffinityMask(handle,ctypes.c_size_t(49152 if os.cpu_count()>=16 else 3));k.CloseHandle(handle)
        def collect():
            for raw in iter(child.stdout.readline,b''):
                line=raw.decode('utf8',errors='replace');tail.append(line)
                if line.startswith('##') or any(w in line for w in ['Error:','Warning:','Traceback']):log.write(line);log.flush();print(line.rstrip(),flush=True)
        reader=threading.Thread(target=collect,daemon=True);reader.start();failure=None
        try:
            while child.poll() is None:
                physical,commit=available();record['minimum_physical']=min(record['minimum_physical'],physical);record['minimum_commit']=min(record['minimum_commit'],commit)
                if (O/'STOP').exists():raise RuntimeError('Owned bake stopped by request')
                if game_running():raise RuntimeError('Game started; owned bake stopped to preserve user session')
                if physical<4*2**30 or commit<4*2**30 or time.monotonic()-start>4*3600:raise RuntimeError('Owned bake resource/time guard')
                free=ctypes.c_ulonglong();total=ctypes.c_ulonglong();available_disk=ctypes.c_ulonglong();assert k.GetDiskFreeSpaceExW(str(O),ctypes.byref(free),ctypes.byref(total),ctypes.byref(available_disk))
                if free.value<200.25*2**30:raise RuntimeError('C working reserve reached; generated partials retained')
                time.sleep(1)
        except BaseException as error:failure=repr(error);raise
        finally:
            if child.poll() is None:child.terminate()
            record.update(finished=time.time(),exit_code=child.wait(timeout=30),failure=failure);reader.join(timeout=3)
            (folder/f'job{attempt}.tail.txt').write_text(''.join(tail),encoding='utf8');log.close();err.close();write(folder/f'job{attempt}.json',record);write(O/'JOB.json',record)
        if record['exit_code']:raise RuntimeError('Native action failed; exact recipe, partial checkpoint and logs retained')
        if a.pilot:print('PILOT COMPLETE; not a complete action or installable bank',flush=True);return
    if a.only:return
    lines=['CATV1'];total_bytes=0
    for item in inp['actions']:
        folder=O/item['action'];receipt=read(folder/'receipt.json');canvas=receipt['native_canvas'];assert len(receipt['banks'])==80
        lines.append('\t'.join(map(str,['A',item['action'],item['phases'],item['duration'],canvas['width'],canvas['height'],canvas['pivot_px'][0],canvas['height']-canvas['pivot_px'][1]])))
        for bank in receipt['banks']:
            lines.append('\t'.join(map(str,['B',item['action'],bank['key'],bank['bytes'],bank['sha256'],bank['index_bytes'],bank['index_sha256']])));total_bytes+=bank['bytes']+bank['index_bytes']
    (O/'catalog.tsv').write_text('\n'.join(lines)+'\n',encoding='utf8');(O/'catalog.sha256').write_text(sha(O/'catalog.tsv')+'\n',encoding='utf8')
    write(O/'CLOSED.json',{'state':'CLOSED_NATIVE_BANK_NOT_INSTALLED','producer':ref,'actions':17,'banks':1360,'bytes':total_bytes,'catalog_sha256':sha(O/'catalog.tsv'),'remaining':'Full asset/native compositor verification, committed runtime qualification, locked installation/rollback and actual silent native launch; author full-pool review.'});print('ALL17 ACTIONS CLOSED',total_bytes,'bytes; game unchanged',flush=True)
if __name__=='__main__':main()
