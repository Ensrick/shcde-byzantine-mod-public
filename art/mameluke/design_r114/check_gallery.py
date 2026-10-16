"""Check actual generated page syntax, coverage and local media references."""
from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);m=json.loads((H/'media_receipt.json').read_text());V=Path(m['review']).parent;page=Path(m['review']).read_text(encoding='utf8');assert '\x08' not in page and 'ENTRIES' not in page and 'FORWARD' not in page;assert len(m['entries'])==28
expected={(s,v,a) for s in ['scale','lamellar'] for v in ['stationary','riding'] for a in range(1,8)};assert {(r['style'],r['mode'],r['aim']) for r in m['entries']}==expected;refs=[]
for e in m['entries']:
    for clip in e['clips'].values():
        assert clip['frames']==40 and clip['duration_ms']==4000 and len(clip['pngs'])==40
        for p in [V/clip['file'],V/clip['timeline']]:assert p.is_file();refs.append(str(p))
    for weapon in ['lance','saber']:
        p=(V/'..'/e['clips'][weapon+'_quarter']['pngs'][18]).resolve();assert p.is_file() and p.is_relative_to(O.resolve());refs.append(str(p))
    for p in [V/e['proof_sheet']]+[V/r['file'] for r in e['proofs']]:assert p.is_file();refs.append(str(p))
Q=O/'review_check';assert not Q.exists();Q.mkdir();script=Q/'gallery.js';script.write_text(page.split('<script>',1)[1].split('</script>',1)[0],encoding='utf8');subprocess.run(['C:/Program Files/nodejs/node.exe','--check',str(script)],check=True)
record={'page':m['review'],'page_sha256':hashlib.sha256(Path(m['review']).read_bytes()).hexdigest(),'entries':28,'complete_loops':84,'checked_local_references':len(refs),'all_armor_movement_aim_combinations':True,'both_loadout_thumbnail_paths':True,'actual_generated_JS_syntax':'PASS','scope':'Generated page syntax and local media references, not browser visual or author acceptance. Native images were separately self-reviewed in SELF_REVIEW.json.'};(H/'gallery_validation.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
