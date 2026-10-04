"""Freeze local design sources and extract the author's downloaded sabre."""
from pathlib import Path
import hashlib,shutil,subprocess,json
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
src=HERE.parent/'design_r1/_work/Mameluke_Design_R1.blend'
dest=HERE/'_source/baseline.blend';expected='e19e3f84079010e272663a75ec026bd32682617545e49a5f0e42d517b7a1c6fe'
dest.parent.mkdir(exist_ok=True);(HERE/'_work').mkdir(exist_ok=True)
if not dest.exists():
 assert sha(src)==expected;shutil.copy2(src,dest)
assert sha(dest)==expected
archive=Path('C:/Users/danjo/Downloads/mameluke-saber.zip')
assert sha(archive)=='b7a6318a63bc00821c0bcb0d83eb1132820fb5e448942b6edb33d69554938515'
root=HERE/'_source/sabre';model=root/'model/Mameluke_Saber.dae'
if not model.exists():
 seven='C:/Program Files/7-Zip/7z.exe'
 subprocess.run([seven,'x','-y',str(archive),f'-o{root}'],check=True,capture_output=True)
 subprocess.run([seven,'x','-y',str(root/'source/Mameluke_Saber.zip'),f'-o{root / "model"}'],check=True,capture_output=True)
assert model.exists()
files=[{'file':str(p.relative_to(HERE)),'sha256':sha(p)} for p in sorted(root.rglob('*')) if p.is_file()]
receipt={'baseline_sha256':expected,'sabre_archive':str(archive),'sabre_archive_sha256':sha(archive),
 'source_title':'Mameluke Saber','author':'Arnold Konrad (akonrad)',
 'source_url':'https://sketchfab.com/3d-models/mameluke-saber-5d340ce5705d48169561315ff048b12c',
 'recorded_license':'CC Attribution-NonCommercial; NoAI',
 'source_context':'Author describes an 1831 British General officer Mameluke-pattern saber; visual donor, not a verified medieval replica.',
 'changes':'Original geometry, UVs and supplied PBR maps; opaque DAE material repair, uniform scaling and native hand attachment. No image-generation or model-training use.',
 'private_files':files}
(HERE/'source_receipt.json').write_text(json.dumps(receipt,indent=2))
print('Verified frozen R1 source and downloaded sabre; receipt written.')
