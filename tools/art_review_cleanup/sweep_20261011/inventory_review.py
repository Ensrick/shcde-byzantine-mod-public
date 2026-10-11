"""Read-only review-focused inventory; skips copied games, source and sprite banks."""
from pathlib import Path
from collections import Counter
import os,json,gzip,shutil,datetime,re,time
H=Path(__file__).resolve().parent;R=H.parents[2];BASE=R.parent;TMP=Path('C:/Users/danjo/AppData/Local/Temp');OUT=TMP/'byzantine-review-cleanup-20261011';OUT.mkdir(exist_ok=True)
roots=[R/'art',BASE/'shcde-mameluke-design/art',BASE/'shcde-byzantine-mod-hoplite-game-ready/art',BASE/'shcde-landscape-themes/art',BASE/'shcde-military-orders/art',BASE/'byzantine-building-preview',BASE/'_varangian_collaboration_20260930',BASE/'_varangian_survey_tmp',Path('C:/CodexArtReviews'),Path('C:/CodexArtBackups')]
for base,pattern in [(TMP,r'^(varangian|hoplite|sentinel|vanguard|mameluke|cataphract|hospitaller|border.rider|icon.bearer|byzantine|lord.)'),(Path('C:/Users/danjo/Downloads'),r'^(Varangian|Hoplite|Sentinel|Vanguard|Mameluke|Cataphract|Hospitaller|Border.Rider|Icon.Bearer|Byzantine|SHCDE|Lord.)')]:
 if base.exists():roots += [p for p in base.iterdir() if p.is_dir() and not p.is_symlink() and not p.is_junction() and re.search(pattern,p.name,re.I) and p!=OUT]
roots=[p for p in roots if p.exists() and not p.is_symlink() and not p.is_junction()]
suffixes={'.png','.jpg','.jpeg','.gif','.mp4','.webm','.mov','.avi','.bmp','.tga','.webp'}
skipnames={'.git','node_modules','venv','.venv','__pycache__','assets','textures','maps','gear','sprites','atlas','atlases','_source','reference_video','bin','obj'}
skipregex=re.compile(r'^(installer_test|game_ready|combat_game_ready|attacks_game_ready|deaths_game_ready|staged.plugin|stage.previous|build_[0-9a-f]|src$|delta$|blendcache_|ptcache_)',re.I)
rows=[];rootbytes=Counter();parents=Counter();groups=Counter();suffixbytes=Counter();skipped=[];errors=[];seen=set();started=time.monotonic()
def scan(root,folder):
 try:entries=list(os.scandir(folder))
 except OSError as e:errors.append({'path':str(folder),'error':str(e)});return
 for ent in entries:
  p=Path(ent.path)
  try:
   if ent.is_symlink():continue
   if ent.is_dir(follow_symlinks=False):
    if ent.name.lower() in skipnames or skipregex.search(ent.name):skipped.append(str(p));continue
    st=ent.stat(follow_symlinks=False)
    if getattr(st,'st_file_attributes',0)&0x400:skipped.append(str(p));continue
    scan(root,p);continue
   ext=p.suffix.lower()
   if ext not in suffixes:continue
   st=ent.stat(follow_symlinks=False)
   if getattr(st,'st_file_attributes',0)&0x400:continue
  except OSError as e:errors.append({'path':str(p),'error':str(e)});continue
  key=str(p).lower()
  if key in seen:continue
  seen.add(key);row={'path':str(p),'root':str(root),'bytes':st.st_size,'mtime_ns':st.st_mtime_ns,'nlink':st.st_nlink,'suffix':ext};rows.append(row);rootbytes[str(root)]+=st.st_size;parents[str(p.parent)]+=st.st_size;suffixbytes[ext]+=st.st_size
  rel=p.relative_to(root).parts;groups[str(root.joinpath(*rel[:min(3,len(rel)-1)]))]+=st.st_size
for root in roots:
 scan(root,root)
 if rootbytes[str(root)]>5*2**20:print('SCANNED',str(root),round(rootbytes[str(root)]/2**30,3),'GiB',len(rows),'cumulative files',flush=True)
with gzip.open(OUT/'inventory.json.gz','wt',encoding='utf-8') as f:json.dump(rows,f,separators=(',',':'))
summary={'state':'READ_ONLY_NOTHING_DELETED','scanned_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scan_seconds':time.monotonic()-started,'free_bytes':shutil.disk_usage('C:/').free,'media_count':len(rows),'media_bytes':sum(x['bytes'] for x in rows),'suffix_bytes':dict(suffixbytes),'top_roots':rootbytes.most_common(18),'top_directories':parents.most_common(45),'top_groups':groups.most_common(25),'skipped_directory_count':len(skipped),'excluded_scope':'Source/assets/textures, copied games/install fixtures/staging, production sprites/atlases, native cloth caches and filesystem reparse points.','errors':errors}
(H/'INVENTORY_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(OUT/'roots.json').write_text(json.dumps([str(p) for p in roots],indent=2)+'\n');(OUT/'skipped.json').write_text(json.dumps(skipped,indent=2)+'\n');print('SUMMARY',json.dumps({k:v for k,v in summary.items() if k not in ['top_roots','top_groups','errors']},indent=2))
