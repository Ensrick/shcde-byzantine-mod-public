"""Pin the three supplied views and remove only disposable obsolete dig files."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];A=H.parent;D=Path('C:/Users/danjo/Downloads')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
refs=[]
for view,name in [('front_right','Gemini_Generated_Image_e19au0e19au0e19a.jpg'),('left','Gemini_Generated_Image_xgkte0xgkte0xgkt.jpg'),('right','Gemini_Generated_Image_dw7510dw7510dw75.jpg')]:
    p=D/name;dest=H/('reference_'+view+'.jpg');shutil.copy2(p,dest)
    refs.append({'view':view,'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest),'original':str(p),'provenance':'Author-provided Gemini-generated reference derived from the downloaded garden photograph; visual guide, not measured biomechanics.'})
(H/'reference_views.json').write_text(json.dumps({'views':refs,'author_description':'Diagonal frontal view slightly to his right, left-side profile and right-side profile. Identify arm, leg, head and shovel landmarks and match across all views.'},indent=2)+'\n',encoding='utf-8')
# Bound the inventory to dig action/review folders; do not scan millions of
# unrelated sprite files. Never delete source/approved/reference files or
# anything tracked, staged, currently active, or linked by a retained receipt.
tracked=set(subprocess.check_output(['git','ls-files','-z','--','art/hoplite/actions','art/hoplite/review'],cwd=ROOT).decode('utf-8').split('\0'))
roots=[p for parent in [A,ROOT/'art/hoplite/review'] for p in parent.iterdir() if p.is_dir() and p.name.startswith('dig') and p!=H]
files=[];sizes=[]
for parent in roots:
    total=0
    for base,dirs,names in os.walk(parent):
        dirs[:]=[v for v in dirs if v!='.git']
        for name in names:
            p=Path(base)/name;rel=p.relative_to(ROOT).as_posix();size=p.stat().st_size;total+=size
            if rel in tracked:continue
            if name.endswith(('.blend1','.blend2')) or '__pycache__' in p.parts:
                files.append({'path':rel,'bytes':size,'sha256':sha(p),'reason':'Untracked automatic Blender backup or compiled Python cache; editable source/checkpoints retained.'})
    sizes.append({'path':parent.relative_to(ROOT).as_posix(),'bytes':total})
before=shutil.disk_usage(ROOT).free
for row in files:
    p=(ROOT/row['path']).resolve()
    if not p.is_relative_to((ROOT/'art/hoplite').resolve()) or p.is_symlink():raise ValueError('Cleanup target outside owned Hoplite scope')
    if sha(p)!=row['sha256']:raise ValueError('Cleanup target changed')
    p.unlink()
doc={'schema':'hoplite_obsolete_dig_cleanup/1','scope':'Only untracked automatic backups/caches in retired dig folders. Tracked review/source/canonical native files and all non-dig assets retained. No Git LFS cache pruning.','removed':files,'removed_bytes':sum(v['bytes'] for v in files),'free_bytes_before':before,'free_bytes_after':shutil.disk_usage(ROOT).free,'directory_inventory':sorted(sizes,key=lambda v:v['bytes'],reverse=True)}
(H/'cleanup_receipt.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'removed_bytes':doc['removed_bytes'],'files':len(files),'largest_retired_dig_folders':doc['directory_inventory'][:12]},indent=2),flush=True)
