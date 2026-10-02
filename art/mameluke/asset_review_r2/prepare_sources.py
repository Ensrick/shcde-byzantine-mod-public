"""Extract additional downloaded gear privately, without editing Downloads."""
import hashlib,json,zipfile,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
DOWNLOADS=Path.home()/'Downloads'
IDS=sys.argv[1:]
ROWS=json.loads((HERE/'inventory.json').read_text()) if IDS and (HERE/'inventory.json').exists() else []
for key,name in [('H8','medieval-guard.zip'),('H9','fantasy-scaled-armor.zip'),('H10','procedural-chinese-armor-test-4.zip'),('H11','196488-armor-for-man-and-horse.zip'),('H13','kulah-khud-mughal-helmet-top.zip')]:
    if IDS and key not in IDS:continue
    src=DOWNLOADS/name;root=HERE/'_source'/key;root.mkdir(parents=True,exist_ok=True)
    def extract(path,target):
        target.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(path) as z:
            for entry in z.infolist():
                dest=(target/entry.filename).resolve()
                if not dest.is_relative_to(target.resolve()):raise ValueError(entry.filename)
            z.extractall(target)
    extract(src,root)
    for path in list((root/'source').rglob('*')):
        if path.suffix.lower()=='.zip':extract(path,path.parent/path.stem)
        if path.suffix.lower()=='.rar':
            dest=path.parent/path.name.split('.')[0];dest.mkdir(exist_ok=True)
            subprocess.run([r'C:\Program Files\7-Zip\7z.exe','x','-y',str(path),'-o'+str(dest)],check=True,capture_output=True)
    models=[str(p) for p in root.rglob('*') if p.suffix.lower() in ('.blend','.fbx','.obj','.dae','.glb')]
    row={'id':key,'download':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'root':str(root),'models':models}
    ROWS=[r for r in ROWS if r['id']!=key]+[row];print(key,models)
(HERE/'inventory.json').write_text(json.dumps(ROWS,indent=2),encoding='utf-8')
