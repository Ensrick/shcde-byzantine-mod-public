"""Preserve exact native sources/diagnostics with complete ZIP readback."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
checks=read(H/'checks.json');review=read(H/'self_review.json');assert review['native_views_inspected']==197
recipe=read(H/'recipe_manifest.json');assert all(sha(R/p)==v for p,v in recipe['inputs'].items())
assert all(sha(R/p)==v for p,v in recipe['post_render_tools'].items())
assert all(sha(R/p)==v for p,v in recipe['comparison_inputs'].items())
catalog=read(H.parent/'shield_packages_r100/catalog.json');assert all(sha(R/e['library'])==e['sha256'] for e in catalog['entries'])
other=read(H.parent/'shield_packages_r100/backup_manifest.json');assert sha(Path(other['path']))==other['sha256']
sources=[R/checks['source'],R/checks['candidate']];assert sha(sources[0])==checks['source_sha256'] and sha(sources[1])==checks['candidate_sha256']
out=Path('C:/CodexArtBackups/cataphract/current_shield_downward_r104')/checks['candidate_sha256'][:16]/'current_actor_shield_review.zip';assert not out.exists();out.parent.mkdir(parents=True,exist_ok=True)
owned=[p for p in H.rglob('*') if p.is_file() and p.name not in ['backup_manifest.json'] and p.suffix!='.index'];extra=[R/p for p in recipe['inputs'] if not (R/p).is_relative_to(H)];extra+=sources;extra+= [H.parent/'shield_packages_r100/backup_manifest.json']
items={p.relative_to(R).as_posix():p for p in owned+extra};digests={n:sha(p) for n,p in items.items()}
items.update({p:R/p for p in recipe['comparison_inputs']});digests={n:sha(p) for n,p in items.items()}
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
 for name,p in sorted(items.items()):z.write(p,name)
with zipfile.ZipFile(out) as z:
 assert len(z.namelist())==len(items)
 for name,digest in digests.items():
  h=hashlib.sha256()
  with z.open(name) as f:
   for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
  assert h.hexdigest()==digest,name
assert all(sha(p)==digests[n] for n,p in items.items())
receipt={'path':str(out),'sha256':sha(out),'entries':len(items),'all_entries_read_back':True,'scope':'Exact original R94 downward native source, isolated R104 native gear diagnostic, recipes/dependencies/signatures/logs/197 native views and review media; R100 libraries remain in separately verified131-entry package backup. Compatibility diagnostic; no correction or promotion. No public asset upload/install.','r100_library_backup':{'path':other['path'],'sha256':other['sha256'],'verified_during_r104':True},'entry_hashes':digests}
(H/'backup_manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8');print('R104 verified backup',len(items),'entries',out,receipt['sha256'])
