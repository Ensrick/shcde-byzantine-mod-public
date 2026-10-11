"""Exact owned scene/evidence backup; read back every ZIP entry before receipt."""
from pathlib import Path
import hashlib,json,zipfile
H=Path(__file__).resolve().parent;R=H.parents[3]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
assert not (H/'backup_manifest.json').exists()
rec=read(H/'medium_d_receipt.json');down=read(H/'fit_c_receipt.json');fit=read(H/'fit_c_checks.json');check=read(H/'medium_d_checks.json');review=read(H/'self_review.json')
assert not fit['hard_board_crossings'] and not check['hard_board_crossings'] and not check['rein_body_crossings']
assert review['author_review']=='PENDING' and review['native_views_inspected']==328
paths=[p for p in H.rglob('*') if p.is_file() and not any(k in p.name for k in ['.index','.lock']) and p.suffix!='.pyc']
paths+=[R/down['source'],R/rec['source']]
failed=read(H.parent/'current_shield_downward_r104/checks.json');assert sha(R/failed['candidate'])==failed['candidate_sha256'];paths.append(R/failed['candidate'])
catalog=read(H.parent/'shield_packages_r100/catalog.json');entry=next(e for e in catalog['entries'] if e['key']=='almond_kite/chevrons_white');assert sha(R/entry['library'])==entry['sha256'];paths.append(R/entry['library'])
for q in ['art/tools/gear_kit.py','art/cataphract/candidates/rear_trim_r7/common.py','art/cataphract/review/shield_collision_r71/contact_geometry.py','art/cataphract/review/shield_packages_r100/load.py','art/cataphract/review/shield_packages_r100/catalog.json','art/hoplite/sprites/render_sprites.py','art/hoplite/sprites/sprite_config.json','art/cataphract/review/current_shield_lance_r103/checks.json','art/cataphract/review/current_shield_lance_r103/_work/original_evaluated_signatures.json','art/cataphract/review/current_shield_downward_r104/checks.json','art/cataphract/review/current_shield_downward_r104/_work/original_evaluated_signatures.json']:
 paths.append(R/q)
paths=sorted(set(paths));hashes={p.relative_to(R).as_posix():sha(p) for p in paths}
dest=Path('C:/CodexArtBackups/cataphract/shield_forearm_fit_r105')/rec['candidate_sha256'][:16]/'shield_forearm_correction.zip';assert not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_STORED) as z:
 for p in paths:z.write(p,p.relative_to(R).as_posix())
 z.writestr('ENTRY_HASHES.json',json.dumps(hashes,indent=2))
with zipfile.ZipFile(dest) as z:
 assert len(z.namelist())==len(hashes)+1
 for name,digest in hashes.items():
  h=hashlib.sha256()
  with z.open(name) as f:
   for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
  assert h.hexdigest()==digest,name
assert all(sha(R/name)==digest for name,digest in hashes.items())
out={'path':str(dest),'sha256':sha(dest),'entries':len(hashes)+1,'all_entries_read_back':True,'all_source_paths_still_exact':True,'entry_hashes':hashes,'scope':'Owned R105 failed probes/candidates, corrected downward C/forward D scenes, two original approved sources, exact shield library/dependencies, raw native images and full-action review. Original source files and foreign work untouched; no install.'}
(H/'backup_manifest.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('R105 verified backup entries',len(hashes)+1,'sha',out['sha256'])
