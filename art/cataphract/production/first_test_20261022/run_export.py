"""One owned hidden Blender worker; bounded memory/time and closed child environment."""
from pathlib import Path
import argparse,ctypes,json,os,subprocess,sys,time
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
from plan import plan
p=argparse.ArgumentParser();p.add_argument('--only');p.add_argument('--limit',type=int);p.add_argument('--pilot',action='store_true');p.add_argument('--attempt',type=int,default=1);p.add_argument('--resume',action='store_true');p.add_argument('--cpu-mask',type=int,default=49152);args=p.parse_args()
W=R/'_work/cataphract-first-test-20261022';W.mkdir(parents=True,exist_ok=True)
class MEMORY(ctypes.Structure):_fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ['totalPhysical','availablePhysical','totalPage','availablePage','totalVirtual','availableVirtual','extended']]
def available():
    m=MEMORY();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return m.availablePhysical,m.availablePage
def execute(command,tag,timeout=1800):
    log=W/(tag+'.log');err=W/(tag+'.err');assert not log.exists() and not err.exists(),tag
    physical,commit=available();assert physical>7*1024**3 and commit>8*1024**3,('Resource floor',physical,commit)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
    start=time.monotonic()
    with log.open('wb') as out,err.open('wb') as error:
        child=subprocess.Popen(command,cwd=R,stdout=out,stderr=error,env=env,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        record={'pid':child.pid,'command':command,'started':time.time(),'tag':tag};job=W/(tag+'.job.json');job.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
        # Restrict the actual owned process, never another Blender session.
        handle=ctypes.windll.kernel32.OpenProcess(0x0200|0x0400,False,child.pid)
        if handle:
            ctypes.windll.kernel32.SetProcessAffinityMask(handle,ctypes.c_size_t(args.cpu_mask if os.cpu_count()>=16 else 3));ctypes.windll.kernel32.CloseHandle(handle)
        minimum_physical,minimum_commit=physical,commit
        try:
            while child.poll() is None:
                physical,commit=available()
                minimum_physical=min(minimum_physical,physical);minimum_commit=min(minimum_commit,commit)
                if time.monotonic()-start>timeout or physical<4*1024**3 or commit<4*1024**3:raise RuntimeError(f'Owned process stopped: seconds={time.monotonic()-start:.2f}/{timeout}, physicalGiB={physical/1024**3:.3f}, commitGiB={commit/1024**3:.3f}; evidence retained')
                time.sleep(1)
        finally:
            if child.poll() is None:child.terminate()
            code=child.wait(timeout=30);record.update(finished=time.time(),exit_code=code,minimum_available_physical_bytes=minimum_physical,minimum_available_commit_bytes=minimum_commit);job.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    if code:raise RuntimeError(f'{tag} failed {code}; see {log} and {err}')
    print('CLOSED',tag,round(time.monotonic()-start,2),flush=True)
for item in plan():
    if args.only and item['action']!=args.only:continue
    group=('pilot_' if args.pilot else '')+item['action']+(f'_{args.attempt}' if args.attempt>1 else '');raw=W/'raw'/group
    complete=W/'art'/item['action']/'receipt.json'
    if args.resume and complete.exists():
        receipt=json.loads(complete.read_text());assert not receipt['partial'] and receipt['source']==item and receipt['frames']==item['phases']*8
        print('REUSE VERIFIED COMPLETE',item['action'],flush=True);continue
    command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2','--python-exit-code','1','--python',str(H/'render.py'),'--','--action',item['action'],'--out',str(raw)]
    if 'death' in item['action']:
        measured=W/'bounds'/item['action']
        if not (measured/'bounds.json').exists():
            scout=command.copy();scout[scout.index('--out')+1]=str(measured);scout+=['--bounds-only'];execute(scout,group+'_bounds',1200)
        command+=['--canvas',str(measured/'bounds.json')]
    if args.limit:command+=['--limit',str(args.limit)]
    if not (args.resume and (raw/'frames.json').exists()):execute(command,group,2400)
    if not args.pilot:execute(['py','-3','-X','utf8',str(H/'finish_pack.py'),'--raw',str(raw),'--out',str(W/'art'/item['action'])],group+'_finish',1800)
