"""Plan old regenerable review frame caches and byte-identical extra media copies."""
from pathlib import Path
from collections import defaultdict,Counter
import json,gzip,datetime,hashlib,os,re,time
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[2];O=Path('C:/Users/danjo/AppData/Local/Temp/byzantine-review-cleanup-20261011')
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
with gzip.open(O/'inventory.json.gz','rt',encoding='utf-8') as f:rows=json.load(f)
states=json.loads((O/'git_states.json').read_text());tracked={str(Path(base)/p).lower() for base,s in states.items() for p in s['tracked']};dirty={str(Path(base)/p).lower() for base,s in states.items() for p in s['dirty']+s['staged']}
blocked=tracked|dirty
cut=int(datetime.datetime(2026,10,8,tzinfo=datetime.timezone.utc).timestamp()*1e9)
active=re.compile(r'(?i)([/\\](lord|lord-varangian|hospitaller|mameluke)([/\\_ -])|[/\\](lord|hospitaller|mameluke)[_-])')
review=re.compile(r'(?i)(review|animation|render|proof|diagnostic|candidate|design_r\d+|_scratch|_work|prototype)')
cache=re.compile(r'(?i)^(_?frames(?:[_-].*)?|.*[_-]frames(?:[_-].*)?|raw_frames|video_frames(?:[_-].*)?|native_frames(?:[_-].*)?)$')
numeric=re.compile(r'(?i)^.*\d+\.(png|jpg|jpeg|webp)$')
eligible=lambda x:bool(x['mtime_ns']<cut and x['nlink'] in {0,1} and x['path'].lower() not in blocked and not active.search(x['path']) and review.search(x['path']))
by_parent=defaultdict(list)
for x in rows:by_parent[str(Path(x['path']).parent)].append(x)
clips_by_dir=defaultdict(list)
for x in rows:
 if x['suffix'] in {'.mp4','.gif','.webm','.mov'} and x['bytes']>1000:clips_by_dir[str(Path(x['path']).parent)].append(x)
cached_hashes={};retained={};groups=[];delete={};excluded=Counter();witness_cache={}
def digest(p):
 k=str(p)
 if k not in cached_hashes:cached_hashes[k]=sha(p)
 return cached_hashes[k]
def witness(folder):
 for parent in [folder]+list(folder.parents)[:4]:
  if parent.name.lower() in {'review','animation_review','art','output','outputs'}:break
  if str(parent) in witness_cache:return witness_cache[str(parent)]
  clips=clips_by_dir.get(str(parent),[])
  if not clips:continue
  native=[str(p) for p in parent.glob('*.blend') if p.is_file() and p.stat().st_size>1000]
  # Some source-reference auditions retain GLB identity in inventory/manifest.
  notes=[str(p) for p in parent.glob('*.json') if any(s in p.name.lower() for s in ['receipt','manifest','inventory','render','check','progress'])]
  recipes=[str(p) for p in parent.glob('*.py')]
  if not native and not notes:continue
  inspected=[]
  for clip in clips:
   p=Path(clip['path'])
   if p.suffix.lower()=='.gif':
    try:
     with Image.open(p) as im:
      try:im.seek(1)
      except EOFError:continue
      probe={'animated_minimum_frames':2,'dimensions':list(im.size),'limit':'Minimum animation-header probe only; whole original file hash retained, original review reports preserved.'}
    except Exception:continue
   else:
    with p.open('rb') as f:head=f.read(32)
    if p.suffix.lower()=='.mp4' and b'ftyp' not in head:continue
    probe={'limit':'Container header/nonempty file only; existing review receipt retained, no new motion verdict.'}
   record={'path':str(p),'bytes':clip['bytes'],'sha256':digest(p),'probe':probe};inspected.append(record);retained[str(p)]=record
  if inspected:
   witness_cache[str(parent)]={'case':str(parent),'retained_clips':inspected,'native_sources_kept':native,'receipts_kept':notes,'local_recipes_kept':recipes,'coverage':'Completed compact clips and original review reports retained; removing intermediate PNGs does not claim exact future rerender hash.'}
   return witness_cache[str(parent)]
 return None
for folder,files in by_parent.items():
 p=Path(folder);parts=[p.name]+[x.name for x in list(p.parents)[:3]]
 if not any(cache.match(s) for s in parts):continue
 imagefiles=[x for x in files if x['suffix'] in {'.png','.jpg','.jpeg','.webp'} and numeric.match(Path(x['path']).name)]
 if len(imagefiles)<8:continue
 if any(not eligible(x) for x in imagefiles):excluded['recent_active_tracked_or_linked_frame_group']+=1;continue
 w=witness(p)
 if not w:excluded['no_retained_complete_clip_and_source_or_receipt']+=1;continue
 group={'folder':folder,'files':len(imagefiles),'bytes':sum(x['bytes'] for x in imagefiles),'witness':w};groups.append(group)
 for x in imagefiles:delete[x['path']]={**x,'reason':'obsolete_generated_review_frame_cache','group':folder}
print('OLD_FRAME_GROUPS',len(groups),'FILES',len(delete),'GiB',round(sum(x['bytes'] for x in delete.values())/2**30,3),flush=True)
# Exact duplicate copies only; never remove all copies, tracked files or recent files.
bysize=defaultdict(list)
duplicate_size_candidates={x['bytes'] for x in rows if x['path'] not in delete and eligible(x) and (x['suffix'] in {'.gif','.mp4','.webm','.mov','.avi'} or re.search(r'(?i)(bank|sheet|proof|review|comparison|render|diagnostic|turnaround|frame|still)',Path(x['path']).name))}
for x in rows:
 if x['path'] not in delete and x['bytes']>8192 and x['bytes'] in duplicate_size_candidates:bysize[x['bytes']].append(x)
dupes=[]
for size,items in bysize.items():
 candidates=[x for x in items if eligible(x)]
 if not candidates or len(items)<2:continue
 byhash=defaultdict(list)
 for x in items:
  p=Path(x['path'])
  try:
   s=p.stat()
   if s.st_size!=x['bytes'] or s.st_mtime_ns!=x['mtime_ns']:continue
   byhash[digest(p)].append(x)
  except OSError:continue
 for d,same in byhash.items():
  if len(same)<2:continue
  # Prefer primary repository's protected/tracked/current review, then other protected paths.
  rank=lambda x:(x['path'].lower() not in tracked,eligible(x),not Path(x['path']).is_relative_to(R),len(x['path']),x['path'])
  same.sort(key=rank);keep=same[0];retained[keep['path']]={'path':keep['path'],'bytes':keep['bytes'],'sha256':d,'purpose':'byte_identical_retained_primary_copy'}
  for x in same[1:]:
   if not eligible(x):continue
   delete[x['path']]={**x,'sha256':d,'reason':'byte_identical_extra_review_media_copy','retained_path':keep['path'],'retained_sha256':d};dupes.append(x)
# Hash every selected individual file BEFORE applying the deletion plan.
for i,x in enumerate(delete.values()):
 p=Path(x['path']);s=p.stat();assert s.st_size==x['bytes'] and s.st_mtime_ns==x['mtime_ns'] and s.st_nlink==1;x['nlink']=s.st_nlink;x['sha256']=digest(p)
 if i%5000==0:print('PLAN_HASHED',i,'/',len(delete),flush=True)
with gzip.open(H/'DELETE_PLAN.json.gz','wt',encoding='utf-8') as f:json.dump(list(delete.values()),f,separators=(',',':'))
with gzip.open(H/'RETAINED_WITNESSES.json.gz','wt',encoding='utf-8') as f:json.dump({'groups':groups,'retained':list(retained.values())},f,separators=(',',':'))
summary={'state':'PLAN_READY_NOTHING_DELETED','authorized_by':'Author2026-10-11: clear anything we do not need from old project animation/model review GIFs/images/videos.','cutoff_utc':'2026-10-08T00:00:00Z','protected_active_units':['Lord','Hospitaller','Mameluke'],'preserved':'All tracked/dirty media, all recent media, native models/textures/source clips/sprites/atlases, all unique final clips/review sheets/stills and original failure/check logs/receipts.','frame_groups':len(groups),'frame_files':sum(g['files'] for g in groups),'frame_bytes':sum(g['bytes'] for g in groups),'exact_duplicate_files':len(dupes),'exact_duplicate_bytes':sum(x['bytes'] for x in dupes),'candidate_files':len(delete),'candidate_bytes':sum(x['bytes'] for x in delete.values()),'excluded_groups':dict(excluded),'plan_sha256':sha(H/'DELETE_PLAN.json.gz'),'retained_witness_sha256':sha(H/'RETAINED_WITNESSES.json.gz'),'top_groups':sorted(groups,key=lambda x:x['bytes'],reverse=True)[:20]}
(H/'PLAN_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');print('PLAN_SUMMARY',json.dumps({k:v for k,v in summary.items() if k!='top_groups'},indent=2))
