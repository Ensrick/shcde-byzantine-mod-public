"""Apply only the frozen authorized review-media plan, one individual file at a time."""
from pathlib import Path
import json,gzip,hashlib,shutil,datetime,re,subprocess,os,tempfile,sys
H=Path(__file__).resolve().parent;R=H.parents[2];O=Path('C:/Users/danjo/AppData/Local/Temp/byzantine-review-cleanup-20261011')
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
MEDIA={'.png','.jpg','.jpeg','.webp','.gif','.mp4','.webm','.mov','.avi','.bmp','.tga'}
cut=int(datetime.datetime(2026,10,8,tzinfo=datetime.timezone.utc).timestamp()*1e9)
active=re.compile(r'(?i)([/\\](lord|lord-varangian|hospitaller|mameluke)([/\\_ -])|[/\\](lord|hospitaller|mameluke)[_-])')
def guard(p,row,roots,blocked):
 if p.is_symlink() or p.suffix.lower() not in MEDIA:raise ValueError('Nonmedia or symlink')
 if row.get('reason')=='byte_identical_extra_review_media_copy' and p.suffix.lower() not in {'.gif','.mp4','.webm','.mov','.avi'}:
  if not re.search(r'(?i)(bank|sheet|proof|review|comparison|render|diagnostic|turnaround|frame|still)',p.name):raise ValueError('Source-like standalone image protected')
  if re.search(r'(?i)(albedo|texture|normal|roughness|metallic|atlas|palette|diffuse|base.?colou?r|mask)',p.name):raise ValueError('Texture-like image protected')
 resolved=p.resolve(strict=True)
 if not any(resolved.is_relative_to(root) for root in roots):raise ValueError('Outside authorized project roots')
 if str(p).lower() in blocked:raise ValueError('Tracked or dirty path protected')
 if active.search(str(p)):raise ValueError('Active unit protected')
 s=p.stat()
 if getattr(s,'st_file_attributes',0)&0x400:raise ValueError('Reparse point protected')
 if s.st_nlink!=1:raise ValueError('Actual hard-link count not one')
 if s.st_mtime_ns>=cut:raise ValueError('Recent file protected')
 if s.st_size!=row['bytes'] or s.st_mtime_ns!=row['mtime_ns']:raise ValueError('File changed since planning')
 if sha(p)!=row['sha256']:raise ValueError('Hash changed since planning')
 return resolved
def selftest():
 base=Path(tempfile.mkdtemp(prefix='byzantine-review-cleanup-gates-'));inside=base/'authorized';inside.mkdir();outside=base/'outside.png';p=inside/'old.png';p.write_bytes(b'old-render-test');outside.write_bytes(b'outside');old=cut-5_000_000_000;os.utime(p,ns=(old,old));row={'bytes':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns,'sha256':sha(p)}
 assert guard(p,row,[inside],set())==p.resolve();results=[]
 def red(label,fn):
  try:fn()
  except ValueError:results.append({'case':label,'rejected':True});return
  raise AssertionError(label+' accepted')
 red('outside authorized root',lambda:guard(outside,{'bytes':7,'mtime_ns':outside.stat().st_mtime_ns,'sha256':sha(outside)},[inside],set()))
 red('tracked source path',lambda:guard(p,row,[inside],{str(p).lower()}))
 bad=dict(row,sha256='0'*64);red('content hash mismatch',lambda:guard(p,bad,[inside],set()))
 os.utime(p,None);red('recent or changed output',lambda:guard(p,row,[inside],set()));os.utime(p,ns=(old,old));link=inside/'linked.png';os.link(p,link);red('actual NTFS hard-linked file',lambda:guard(p,row,[inside],set()));assert p.exists() and link.exists() and outside.exists()
 (H/'GATE_REGRESSION.json').write_text(json.dumps({'state':'PASS','negative_cases':results,'positive_case':'Actual old ordinary file accepted, never deleted by test','test_files_preserved':str(base),'actual_nlink_after_hardlink':p.stat().st_nlink,'limits':'Filesystem gates tested; this is not art/game acceptance.'},indent=2)+'\n');print('DELETION_GATES_PASS',len(results),'negative cases',flush=True)
selftest()
if '--selftest-only' in sys.argv:raise SystemExit(0)
summary=json.loads((H/'PLAN_SUMMARY.json').read_text());assert summary['candidate_files']>0;assert sha(H/'DELETE_PLAN.json.gz')==summary['plan_sha256'];assert sha(H/'RETAINED_WITNESSES.json.gz')==summary['retained_witness_sha256']
with gzip.open(H/'DELETE_PLAN.json.gz','rt') as f:plan=json.load(f)
with gzip.open(H/'RETAINED_WITNESSES.json.gz','rt') as f:witness=json.load(f)
assert len(plan)==summary['candidate_files'];roots=[Path(p).resolve() for p in json.loads((O/'roots.json').read_text())]
states=json.loads((O/'git_states.json').read_text());blocked=set()
for base in states:
 for cmd in [['ls-files','-z'],['diff','--name-only','-z'],['diff','--cached','--name-only','-z']]:
  res=subprocess.run(['git','-c','core.safecrlf=false','-C',base,*cmd],capture_output=True,check=True);blocked.update(str(Path(base)/p).lower() for p in res.stdout.decode('utf-8').split('\0') if p)
paths={x['path'] for x in plan};retained_checks=[]
for x in witness['retained']:
 assert x['path'] not in paths;assert sha(Path(x['path']))==x['sha256'];retained_checks.append({'path':x['path'],'sha256':x['sha256']})
for g in witness['groups']:
 assert all(Path(p).is_file() for p in g['witness']['native_sources_kept']+g['witness']['receipts_kept'])
before=shutil.disk_usage('C:/').free;started=datetime.datetime.now(datetime.timezone.utc).isoformat();journal=O/'removed.jsonl';assert not journal.exists();removed=0;total=0;skipped=[]
with journal.open('w',encoding='utf-8') as log:
 for x in plan:
  p=Path(x['path'])
  try:
   guard(p,x,roots,blocked)
   if x['reason']=='byte_identical_extra_review_media_copy':
    keep=Path(x['retained_path']);assert keep.exists() and str(keep) not in paths and sha(keep)==x['retained_sha256']==x['sha256']
  except (ValueError,OSError,AssertionError) as e:
   skipped.append({'path':str(p),'reason':str(e)});continue
  # Individual unlink only. Never delete directories, recurse, invoke another shell or touch game state.
  try:p.unlink()
  except OSError as e:
   skipped.append({'path':str(p),'reason':'Unlink refused: '+str(e)});continue
  assert not p.exists();log.write(json.dumps(x,separators=(',',':'))+'\n');log.flush();removed+=1;total+=x['bytes']
  if removed%3000==0:print('REMOVED',removed,'GiB',round(total/2**30,3),flush=True)
for x in retained_checks:assert sha(Path(x['path']))==x['sha256']
dest=H/'REMOVED_MEDIA.jsonl.gz'
with journal.open('rb') as src,gzip.open(dest,'wb') as out:shutil.copyfileobj(src,out)
after=shutil.disk_usage('C:/').free
receipt={'state':'COMPLETE_AUTHORIZED_REVIEW_MEDIA_CLEANUP','started_utc':started,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'removed_files':removed,'removed_logical_bytes':total,'disk_free_before_bytes':before,'disk_free_after_bytes':after,'disk_free_delta_bytes':after-before,'disk_delta_limit':'Other art chats are active; concurrent disk changes can differ from removed logical bytes.','skipped':skipped,'retained_primary_files_verified':len(retained_checks),'removal_manifest':dest.name,'removal_manifest_sha256':sha(dest),'plan_sha256':summary['plan_sha256'],'recursive_directory_deletion':False,'tracked_media_removed':False,'native_scene_texture_sprite_runtime_removed':False,'source_approval':'All original approval/failure/check documents and primary compact previews retained. Their old frame-cache hash records remain historical; the removal manifest explicitly records intentionally pruned paths.','future_regeneration':'Old intermediate frames need re-render/re-flatten if requested again; surviving clips/source/recipes/reports remain.'}
(H/'CLEANUP_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print('CLEANUP_COMPLETE',json.dumps(receipt,indent=2))
