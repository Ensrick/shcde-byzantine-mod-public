"""Delete only exact verified R34 PNG intermediates after complete visual QA."""
from pathlib import Path
import hashlib,json
OWN=Path(__file__).resolve().parent
ROOT=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34').resolve()
OUT=Path('C:/Users/danjo/Downloads/Lord_Boot_Gold_R34').resolve()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
review=json.loads((OWN/'VISUAL_REVIEW.json').read_text());media=json.loads((OUT/'MEDIA.json').read_text())
assert review['status']=='SELF-REVIEW COMPLETE; AUTHOR PENDING' and review['decoded_frames_inspected']==180
for name,h in media['files'].items():assert sha(OUT/name)==h,('Review file changed',name)
targets=[]
for view in ['quarter','right_quarter','left_side']:
    folder=(ROOT/('review__'+view)/(view+'_walk')).resolve();assert folder.parent.parent==ROOT and not folder.is_symlink()
    r=json.loads((folder.parent/'render.json').read_text());assert media['native_sha256']==r['source_sha256'];assert media['videos'][view]['all_frames_decoded'] and media['videos'][view]['all_frames_contact_sheeted']
    actual=list(folder.iterdir());assert len(actual)==60 and {p.name for p in actual}==set(r['frames'])
    for p in actual:
        assert p.resolve().parent==folder and p.is_file() and not p.is_symlink() and p.suffix=='.png';assert sha(p)==r['frames'][p.name];targets.append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size})
# All files are prevalidated before the first deletion. Preserve every native,
# recipe, log, manifest, video, still and contact sheet; no recursive operation.
receipt={'status':'PREVALIDATED','scope':'Only this R34 revision generated sixty PNG walk frames per view','targets':targets,'reclaimed_bytes':sum(p['bytes'] for p in targets),'retained_media_sha256':sha(OUT/'MEDIA.json'),'visual_review_sha256':sha(OWN/'VISUAL_REVIEW.json')}
p=ROOT/'CLEANUP.json';assert not p.exists();p.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
for row in targets:Path(row['path']).unlink()
assert all(not Path(row['path']).exists() for row in targets)
receipt['status']='COMPLETE VERIFIED';p.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
(OWN/'CLEANUP.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('Reclaimed',receipt['reclaimed_bytes'],'bytes of verified own render intermediates')
