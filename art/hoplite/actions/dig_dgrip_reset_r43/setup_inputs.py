"""Preserve the downloaded reset source, with confined ZIP extraction."""
import hashlib,io,json,shutil,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];D=Path('C:/Users/danjo/Downloads')
out=H/'source';out.mkdir(exist_ok=True)
zip_path=D/'shovel-low-poly.zip'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write_entry(name,data):
    dest=(out/name).resolve()
    if not dest.is_relative_to(out.resolve()):raise ValueError('ZIP path leaves source folder')
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise ValueError('Source already exists '+str(dest))
    dest.write_bytes(data)
    return {'path':dest.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':sha(dest)}
entries=[]
with zipfile.ZipFile(zip_path) as z:
    for e in z.infolist():
        if e.is_dir():continue
        data=z.read(e)
        if e.filename.endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(data)) as inner:
                for v in inner.infolist():
                    if v.is_dir():continue
                    entries.append(write_entry('model/'+v.filename,inner.read(v)))
        else:entries.append(write_entry(e.filename,data))
reference=D/'81qkcTIKEwL._AC_UF350,350_QL80_.png'
shutil.copy2(reference,H/'human_dgrip_reference.png')
doc={'schema':'hoplite_dgrip_source_inputs/1','archive':{'path':str(zip_path),'sha256':sha(zip_path),'bytes':zip_path.stat().st_size},'reference':{'original':str(reference),'path':(H/'human_dgrip_reference.png').relative_to(ROOT).as_posix(),'sha256':sha(reference)},'files':entries,'author_direction':'Throw out old shovel model, pose and dig animations; start fresh with the downloaded end-grip shovel and human photo. RIGHT hand on end grip; maintain human wrists/elbows and LEFT underhand shaft support. Reclaim obsolete scoped artifacts where safely recoverable.','scope':'Fresh one-pose review first. Old dig is retired from new development; existing game installation and unrelated approved Hoplite actions preserved.','license':'Author-supplied download; inspect included source/license metadata before game promotion.'}
(H/'source_inputs.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
with (ROOT/'WORK_LOG.md').open('ab') as f:f.write(b'\n2026-10-09 Sol Hoplite R43 CLAIM: Author supersedes interrupted R42 correction: discard old shovel, dig poses and motions for new development; fresh D-grip tool and supplied human reference, RIGHT end grip. Own dig_dgrip_reset_r43/, scoped retired-dig cleanup receipt, U-HOP/U-HOP-02/DIG_CURRENT/DESIGN rows. Preserve model appearance, unrelated approved actions, source anatomical guards and installed B4; no game/export.\n')
print(json.dumps(doc,indent=2))
