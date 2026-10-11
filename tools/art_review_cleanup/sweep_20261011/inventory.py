"""Read-only size inventory of specifically project-associated art surfaces."""
from pathlib import Path
from collections import Counter
import os,json,gzip,shutil,datetime,re,subprocess
H=Path(__file__).resolve().parent;R=H.parents[2];BASE=R.parent;TMP=Path('C:/Users/danjo/AppData/Local/Temp');OUT=TMP/'byzantine-review-cleanup-20261011';OUT.mkdir(exist_ok=True)
roots=[R/'art',BASE/'shcde-mameluke-design/art',BASE/'shcde-byzantine-mod-hoplite-game-ready/art',BASE/'shcde-landscape-themes/art',BASE/'shcde-military-orders/art',BASE/'byzantine-building-preview',BASE/'_varangian_collaboration_20260930',BASE/'_varangian_survey_tmp',Path('C:/CodexArtReviews'),Path('C:/CodexArtBackups')]
for base,pattern in [(TMP,r'^(varangian|hoplite|sentinel|vanguard|mameluke|cataphract|hospitaller|border.rider|icon.bearer|byzantine|lord.)'),(Path('C:/Users/danjo/Downloads'),r'^(Varangian|Hoplite|Sentinel|Vanguard|Mameluke|Cataphract|Hospitaller|Border.Rider|Icon.Bearer|Byzantine|SHCDE|Lord.)')]:
 if base.exists():roots += [p for p in base.iterdir() if p.is_dir() and re.search(pattern,p.name,re.I) and p!=OUT]
roots=[p.resolve() for p in roots if p.exists() and not p.is_symlink()]
suffixes={'.png','.jpg','.jpeg','.gif','.mp4','.webm','.mov','.avi','.bmp','.tga','.webp'}
rows=[];rootbytes=Counter();parents=Counter();groups=Counter();suffixbytes=Counter();nonmedia=Counter();errors=[];seen=set()
for root in roots:
 for folder,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=[d for d in dirs if d not in {'.git','node_modules','venv','.venv','__pycache__'} and not (Path(folder)/d).is_symlink()]
  for name in names:
   p=Path(folder)/name
   if p.is_symlink():continue
   try:st=p.stat()
   except OSError as e:errors.append({'path':str(p),'error':str(e)});continue
   ext=p.suffix.lower()
   if ext not in suffixes:
    if ext in {'.blend','.blend1','.zip','.bphys'}:nonmedia[ext]+=st.st_size
    continue
   key=str(p).lower()
   if key in seen:continue
   seen.add(key);row={'path':str(p),'root':str(root),'bytes':st.st_size,'mtime_ns':st.st_mtime_ns,'nlink':st.st_nlink,'suffix':ext};rows.append(row);rootbytes[str(root)]+=st.st_size;parents[str(p.parent)]+=st.st_size;suffixbytes[ext]+=st.st_size
   rel=p.relative_to(root).parts;groups[str(root.joinpath(*rel[:min(3,len(rel)-1)]))]+=st.st_size
 for_label=rootbytes[str(root)];print('SCANNED',str(root),round(for_label/2**30,3),'GiB',flush=True)
with gzip.open(OUT/'inventory.json.gz','wt',encoding='utf-8') as f:json.dump(rows,f,separators=(',',':'))
summary={'state':'READ_ONLY_NOTHING_DELETED','scanned_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':shutil.disk_usage('C:/').free,'media_count':len(rows),'media_bytes':sum(x['bytes'] for x in rows),'suffix_bytes':dict(suffixbytes),'top_roots':rootbytes.most_common(18),'top_directories':parents.most_common(45),'top_groups':groups.most_common(25),'native_archives_not_candidates':dict(nonmedia),'errors':errors}
(H/'INVENTORY_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(OUT/'roots.json').write_text(json.dumps([str(p) for p in roots],indent=2)+'\n');print('SUMMARY',json.dumps({k:v for k,v in summary.items() if k not in ['top_roots','top_groups','errors']},indent=2))
