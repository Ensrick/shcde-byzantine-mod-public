"""Finite offline stock Pikeman regression against an explicit committed source closure."""
import argparse,ctypes,hashlib,json,os,subprocess,sys,time,types
from ctypes import wintypes
from pathlib import Path

HERE=Path(__file__).resolve().parent
TEST='runtime/preview/checks/stock-cheer/'
SOURCE='runtime/preview/src/'
ENVELOPE='tools/abi/ParityGate/compiler-capture/resource_envelope.py'
MAX_BYTES=32*1024**2

def need(value,message):
 if not value:raise RuntimeError(message)
def pin(path):
 path=Path(path);b=path.read_bytes();return dict(path=str(path),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def write(path,value):
 with Path(path).open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,indent=2);f.write('\n')
def unique(text,anchor):
 need(text.count(anchor)==1,'Source anchor changed or ambiguous: '+anchor[:100]);return text.index(anchor)
def extract(text,signature):
 start=unique(text,signature);brace=text.index('{',start);arrow=text.find('=>',start)
 if 0<=arrow<brace:return text[start:text.index(';',arrow)+1]
 level=0
 for i in range(brace,len(text)):
  if text[i]=='{':level+=1
  elif text[i]=='}':
   level-=1
   if level==0:return text[start:i+1]
 raise RuntimeError('Unclosed selected source body: '+signature)

def main():
 started=time.monotonic()
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--repo-root',type=Path,default=HERE.parents[3])
 parser.add_argument('--revision',default='HEAD',help='Committed source/test revision; working-tree production sources are never compiled.')
 parser.add_argument('--baseline-revision',help='Optional pre-fix source revision, e.g.4196ab44. It must fail the documented old range/facing/global-pin controls.')
 parser.add_argument('--powershell',required=True,type=Path,help='PowerShell7 executable (Add-Type/Roslyn); no installs/downloads.')
 parser.add_argument('--output-dir',required=True,type=Path,help='Fresh directory strictly below this repository _work; never reused/deleted.')
 args=parser.parse_args();need(os.name=='nt','Windows job-bound check requires Windows')
 repo=args.repo_root.resolve();P=args.output_dir.resolve();pwsh=args.powershell.resolve()
 need((repo/'.git').exists(),'Git repository root required')
 need(P.is_relative_to(repo/'_work') and P!=repo/'_work' and not P.exists(),'Fresh owned output strictly below repository _work required')
 need(pwsh.is_file(),'Explicit PowerShell7 executable required')
 def git(*words):
  remaining=120-(time.monotonic()-started);need(remaining>0,'Total source/entry deadline')
  return subprocess.check_output(['git','--no-optional-locks',*words],cwd=repo,timeout=min(10,remaining),creationflags=0x08000000)
 def revision(value):return git('rev-parse','--verify',value+'^{commit}').decode().strip()
 commit=revision(args.revision);baseline=revision(args.baseline_revision) if args.baseline_revision else None
 def blob(rev,path):
  value=git('show',rev+':'+path);need(len(value)<1024**2,'Bounded text source required');return value
 # The invoked driver must represent the selected committed driver, allowing checkout CRLF only.
 driver=blob(commit,TEST+'check.py');need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==driver.replace(b'\r\n',b'\n'),'Invoked driver differs from selected commit')
 P.mkdir(parents=True);source=P/'source';source.mkdir();rows=[]
 paths=[SOURCE+n for n in ('SpriteSwap.cs','HoplitePlacement.cs','HopliteCelebrateSequence.cs','HopliteAlertSequence.cs')]+[TEST+n for n in ('PreviewStockBoundaries.cs.in','run_selected_preview.ps1','check.py')]+[ENVELOPE]
 exported={}
 for path in paths:
  b=blob(commit,path);dest=source/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);exported[path]=dest
  rows.append(dict(revision=commit,repoPath=path,gitBlob=git('rev-parse',commit+':'+path).decode().strip(),export=pin(dest)))
 for n in ('HopliteCelebrateSequence.cs','HopliteAlertSequence.cs'):(source/n).write_bytes(exported[SOURCE+n].read_bytes())
 (P/'run_selected_preview.ps1').write_bytes(exported[TEST+'run_selected_preview.ps1'].read_bytes())
 current=exported[SOURCE+'SpriteSwap.cs'].read_text(encoding='utf8');h=exported[SOURCE+'HoplitePlacement.cs'].read_text(encoding='utf8');template=exported[TEST+'PreviewStockBoundaries.cs.in'].read_text(encoding='utf8')
 modeSources=[('candidate',current)]
 if baseline:
  raw=blob(baseline,SOURCE+'SpriteSwap.cs');dest=source/'baseline-SpriteSwap.cs';dest.write_bytes(raw)
  rows.append(dict(revision=baseline,repoPath=SOURCE+'SpriteSwap.cs',gitBlob=git('rev-parse',baseline+':'+SOURCE+'SpriteSwap.cs').decode().strip(),export=pin(dest)))
  modeSources.insert(0,('baseline',raw.decode('utf8')))
 records=[]
 for mode,text in modeSources:
  folder=P/'qualification'/mode;folder.mkdir(parents=True)
  a=unique(text,'                previous.File = file; previous.Image = image; previous.Colour = colour;');end='                previous.PreviewingBorder = false;';b=text.index(end,a)+len(end);record=text[a:b]
  a=unique(text,'                        int priorGlobal = binding.Global;');b=text.index('                        if (!binding.WasHoplite)',a);identity=text[a:b].rstrip()
  if mode=='baseline':
   oldBlock=extract(text,'                            if (celebratePreviewActive && HopliteAlertSequence.IsNativeIdleSlot(image - 1) &&')
   draw='        private static void TryDrawStockPikemanCheer(SpriteRenderer renderer, Binding binding,\n            int file, int nativeSlot, bool alternateFrame)\n        {\n            // Declared wrapper locals adapt the exact old in-hook stock block only.\n            int image = nativeSlot + 1;\n'+oldBlock+'\n        }'
  else:draw=extract(text,'        private static void TryDrawStockPikemanCheer(')
  replacements=dict(ACTUAL_IDENTITY=extract(h,'        internal unsafe void ReadIdentity('),ACTUAL_PRIVATE_READER=extract(h,'        internal unsafe bool TryReadIdlePreviewFacing('),ACTUAL_STOCK_READER=extract(h,'        internal unsafe bool TryReadStockCheerFacing('),ACTUAL_REQUEST=extract(text,'        private readonly struct RefreshRequest'),ACTUAL_STOCK_IDLE=extract(current,'        private static bool IsStockPikemanCheerIdle('),ACTUAL_STOCK_HELPER=extract(current,'        private static bool TryStockPikemanCheerSlot('),ACTUAL_DRAW=draw,ACTUAL_REFRESH=extract(text,'        private static void RefreshCelebratePreview()'),ACTUAL_NATIVE_RECORD=record,ACTUAL_IDENTITY_RECORD=identity)
  host=template
  for name,body in replacements.items():
   token='/*'+name+'*/';need(host.count(token)==1,'Fixture placeholder changed: '+name);host=host.replace(token,body);(folder/(name+'.txt')).write_text(body,encoding='utf8',newline='')
  dest=folder/'SelectedActualPreviewHost.cs';dest.write_text(host,encoding='utf8',newline='');records.append(dict(mode=mode,host=pin(dest),snippets={k:pin(folder/(k+'.txt')) for k in replacements}))
 write(P/'SOURCE_EXPORT.json',dict(commit=commit,baseline=baseline,sourceCompileOverrides=False,files=rows,selectedBodies=records))
 ep=exported[ENVELOPE];core=types.ModuleType('stock_cheer_owned_envelope');core.__file__=str(ep);exec(compile(ep.read_bytes(),str(ep),'exec'),core.__dict__);kernel=core.kernel
 bounds=dict(totalSeconds=120,commandSeconds=45,maxOutputBytes=MAX_BYTES,processMemoryBytes=1024**3,jobMemoryBytes=2*1024**3)
 plan=dict(python=sys.executable,pwsh=str(pwsh),bounds=bounds,revision=commit,baseline=baseline,modes=[m for m,_ in modeSources])
 inputs={str(p):pin(p) for p in [Path(__file__).resolve(),Path(sys.executable).resolve(),pwsh,*[p for p in P.rglob('*') if p.is_file()]]}
 plan['inputs']=list(inputs.values());write(P/'PLAN.json',plan);gateKey=pin(P/'PLAN.json')['sha256'];inputs[str(P/'PLAN.json')]=pin(P/'PLAN.json')
 def verify(rows):
  for path,row in rows.items():need(pin(path)==row,'Input changed: '+path)
 verify(inputs);write(P/'INPUTS_BEFORE.json',list(inputs.values()));phases=[];reports=[];failure=None
 class Accounting(ctypes.Structure):_fields_=[(n,ctypes.c_longlong) for n in ('u','k','pu','pk')]+[(n,wintypes.DWORD) for n in ('faults','total','active','terminated')]
 def active(job):
  value=Accounting();need(kernel.QueryInformationJobObject(wintypes.HANDLE(job.handle),1,ctypes.byref(value),ctypes.sizeof(value),None),'Owned active accounting');return value.active
 env=dict(os.environ)
 for key in list(env):
  if key.lower().startswith(('msbuild','dotnet_')) or key in ('SHCDE_GAME','Platform','Configuration'):env.pop(key,None)
 env.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_NOLOGO='1',MSBUILDDISABLENODEREUSE='1',PYTHONDONTWRITEBYTECODE='1',NUGET_PACKAGES=str(Path.home()/'.nuget/packages'),DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true')
 write(P/'ENVIRONMENT_HASHES.json',{k:hashlib.sha256(v.encode()).hexdigest() for k,v in sorted(env.items())})
 def cap():need(time.monotonic()-started<bounds['totalSeconds'] and core.owned_bytes([P])<bounds['maxOutputBytes'],'Bounded fixture time/output cap')
 gate='import sys,json,subprocess; assert sys.stdin.readline().strip()==sys.argv[1]; x=json.loads(sys.stdin.readline()); raise SystemExit(subprocess.run(x["argv"],cwd=x["cwd"]).returncode)'
 def phase(owner,name,argv,cwd,allowed=(0,)):
  cap();root=P/'outputs'/owner;root.mkdir(parents=True,exist_ok=True);stdout=root/(name+'.stdout');stderr=root/(name+'.stderr');row={'owner':owner,'phase':name,'argv':[str(x) for x in argv],'cwd':str(cwd),'allowedExits':list(allowed)};job=child=None;assigned=False;error=None;closes=[];begin=time.monotonic()
  try:
   job=core.OwnedJob()
   with stdout.open('xb') as so,stderr.open('xb') as se:
    child=subprocess.Popen([plan['python'],'-I','-S','-B','-c',gate,gateKey],stdin=subprocess.PIPE,stdout=so,stderr=se,env=env,cwd=P,creationflags=0x08000000)
    job.assign(child);assigned=True;child.stdin.write((gateKey+'\n'+json.dumps({'argv':row['argv'],'cwd':str(cwd)})+'\n').encode());child.stdin.close()
    while child.poll() is None:
     cap();need(time.monotonic()-begin<bounds['commandSeconds'],'Per-command deadline');need(stdout.stat().st_size+stderr.stat().st_size<8*1024**2,'Command log cap');time.sleep(.05)
    row['rawExit']=child.returncode;need(child.returncode in allowed,'Unexpected raw exit '+owner+'/'+name+': '+str(child.returncode))
  except BaseException as e:error=type(e).__name__+': '+str(e)
  finally:
   if error and child is not None and child.poll() is None:
    try:job.stop() if assigned else child.kill()
    except BaseException as e:row.setdefault('cleanupErrors',[]).append(str(e))
   if child is not None:
    try:child.wait(timeout=5)
    except BaseException as e:row.setdefault('cleanupErrors',[]).append(str(e))
   if job is not None:
    try:
     deadline=time.monotonic()+3
     while active(job) and time.monotonic()<deadline:time.sleep(.02)
     row['ownedActiveAfter']=active(job);need(row['ownedActiveAfter']==0,'Owned descendants remain');row['jobPeaks']=job.peaks()
     need(row['jobPeaks']['peakOwnedProcessCommitBytes']<=bounds['processMemoryBytes'] and row['jobPeaks']['peakOwnedJobCommitBytes']<=bounds['jobMemoryBytes'],'Owned commit bound')
    except BaseException as e:
     row.setdefault('cleanupErrors',[]).append(str(e))
     try:job.stop()
     except BaseException as z:row.setdefault('cleanupErrors',[]).append(str(z))
    finally:closes.append({'kind':'job','raw':kernel.CloseHandle(wintypes.HANDLE(job.handle))});job.handle=None
   if child is not None and child.returncode is not None:
    try:
     row['processOsPeaks']=core.memory(child._handle);h=child._handle.Detach();closes.append({'kind':'process','raw':kernel.CloseHandle(wintypes.HANDLE(h))})
    except BaseException as e:row.setdefault('cleanupErrors',[]).append(str(e))
   row.update(error=error,elapsedSeconds=time.monotonic()-begin,closedHandles=closes,stdout=pin(stdout),stderr=pin(stderr));row['closurePassed']=not row.get('cleanupErrors') and row.get('ownedActiveAfter')==0 and len(closes)==2 and all(x['raw']==1 for x in closes);phases.append(row);write(root/(name+'.json'),row);print(json.dumps({'owner':owner,'phase':name,'rawExit':row.get('rawExit'),'closed':row['closurePassed'],'error':error}),flush=True)
  need(error is None and row['closurePassed'],'Stopped at preserved phase '+owner+'/'+name)
  return row
 try:
  with core.locks(list(inputs)):
   for mode in plan['modes']:
    out=P/'outputs'/mode/'RESULT.json';argv=[plan['pwsh'],'-NoProfile','-NonInteractive','-File',str(P/'run_selected_preview.ps1'),'-Mode',mode,'-Output',str(out)]
    phase(mode,'entry',argv,P,allowed=(1,) if mode=='baseline' else (0,))
    actual=json.loads(out.read_text(encoding='utf8'));value=actual['result'];groups=value['Groups'];grid=sum(groups[n]['Tests'] for n in ('actual-draw-grid-GM40-alert-idle','actual-draw-grid-GM40-sit-idle'))
    need(grid==277760 and value['Tests']==277865,'Exact bounded fixture case count required')
    need(value['Passed']==(mode=='candidate'),'Expected baselineRED/currentGREEN polarity required')
    if mode=='baseline':
     need(groups['actual-draw-grid-GM40-alert-idle']['Failed']==117600 and groups['actual-draw-grid-GM40-sit-idle']['Failed']==143360,'Exact old facing/range RED required')
     need(groups['actual-global-overwrite-repeated-refusal']['Failed']==1,'Old repeated generation adoption RED required')
    else:need(all(x['Failed']==0 for x in groups.values()),'All current controls must pass')
    reports.append(dict(mode=mode,result=pin(out),tests=value['Tests'],gridCases=grid,passed=value['Passed'],failedGroups={n:v['Failed'] for n,v in groups.items() if v['Failed']}))
   verify(inputs);write(P/'INPUTS_AFTER.json',list(inputs.values()))
 except BaseException as e:failure=type(e).__name__+': '+str(e)
 changes=[]
 for path,row in inputs.items():
  try:
   after=pin(path)
   if after!=row:changes.append(dict(before=row,after=after))
  except BaseException as e:changes.append(dict(before=row,error=str(e)))
 result=dict(schema='maintained_preview_stock_selected_source/1',passed=failure is None and not changes and len(reports)==len(plan['modes']),failure=failure,revision=commit,baseline=baseline,elapsedSeconds=time.monotonic()-started,phases=phases,reports=reports,inputChanges=changes,sourceExport=pin(P/'SOURCE_EXPORT.json'),plan=pin(P/'PLAN.json'),outputBytes=core.owned_bytes([P]),gameLaunched=False,installed=False,canonicalWrites=False,releaseQualified=False,scope='Selected committed actual methods/old stock block under declared CLR doubles. Full hook/lifecycle/native/Unity/private-art/pixel acceptance excluded; candidate support in baseline standalone checks is not old-path regression evidence.')
 write(P/'RESULT.json',result);print(json.dumps(dict(result=pin(P/'RESULT.json'),passed=result['passed'],failure=failure)),flush=True);return 0 if result['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
