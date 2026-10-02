"""Prepare private source copies for the Downloads equipment comparison."""
import argparse,hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent
NAMES=['procedural-helmet-test-10.zip','helmet.zip','medieval-russian-helmet.zip','helmet-mask.zip','helmet-test.zip','medieval-mace-shield-and-helmet(1).zip','early-medieval-nasal-helmet.zip']
parser=argparse.ArgumentParser();parser.add_argument('--downloads',type=Path,default=Path.home()/'Downloads');args=parser.parse_args();root=args.downloads.resolve()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def unzip(path,target):
 target.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(path) as z:
  for info in z.infolist():assert (target/info.filename).resolve().is_relative_to(target.resolve()),info.filename
  z.extractall(target)
def unrar(path,target):
 target.mkdir(parents=True,exist_ok=True)
 exe=shutil.which('7z') or 'C:/Program Files/7-Zip/7z.exe'
 listing=subprocess.run([exe,'l','-slt',str(path)],capture_output=True,text=True,check=True).stdout.partition('----------')[2]
 for line in listing.splitlines():
  if line.startswith('Path = '):assert (target/line[7:]).resolve().is_relative_to(target.resolve()),line
 subprocess.run([exe,'x',str(path),'-o'+str(target),'-y','-bso0','-bsp0'],check=True)
records=[]
for i,name in enumerate(NAMES):
 source=root/name;digest=sha(source);dest=OUT/'_source'/f'{i+1:02d}_{source.stem}';unzip(source,dest)
 for nested in list(dest.rglob('*.zip')):unzip(nested,nested.with_suffix(''))
 models=[str(p.resolve()) for p in dest.rglob('*') if p.suffix.lower() in ('.blend','.fbx','.obj','.dae','.glb','.gltf')]
 if i==3:models=[p for p in models if Path(p).suffix=='.glb']
 assert models,name;assert sha(source)==digest
 records.append({'id':f'H{i+1}','download':str(source),'sha256':digest,'root':str(dest.resolve()),'models':models})
for i,(name,texture) in enumerate([('Medieval+shields.blend','textures.rar'),('VikingShield.fbx','VikingShield_Textures_1k.rar')]):
 source=root/name;dest=OUT/'_source'/f'S{i+1}';archive=root/texture
 unrar(archive,dest if i==0 else dest/'textures')
 records.append({'id':f'S{i+1}','download':str(source),'sha256':sha(source),'root':str(dest.resolve()),'models':[str(source)],'texture_archive':str(archive),'texture_archive_sha256':sha(archive)})
(OUT/'inventory.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print('Private copies prepared. Downloads originals untouched.')
