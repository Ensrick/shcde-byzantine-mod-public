"""Stage corrected market icon sizing and isolated Medium/Leather rack appearance."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image

HERE=Path(__file__).resolve().parent;REPO=HERE.parent.parent
ART=REPO/'art/medium_armor';OUT=HERE/'package/ByzantineArmorerUI'
OUT.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
approved=json.loads((ART/'gui/manifest.json').read_text())
assert approved['author_verdict']=='Excellent, use that' and approved['revision']=='GUI R3'
for icon in approved['icons']:
    assert sha(ART/'gui'/icon['file'])==icon['sha256']==sha(ART/icon['source'])
current=json.loads((ART/'gui/r13/manifest.json').read_text())
assert current['revision']=='GUI R13' and current['selected_view']=='normal_50mm'
assert current['status']=='author-requested native market sizing correction; pending in-game verdict'
assert current['source_scene_sha256']==sha(ART/current['source_scene'])
assert current['render_receipt_sha256']==sha(ART/'gui_r10_render_receipt.json')
assert current['icon_receipt_sha256']==sha(ART/'gui_r10_icon_receipt.json')
assert current['camera']['lens_mm']==50 and abs(current['camera']['horizontal_fov_degrees']-39.59775)<.001
files=[]
def stage(src,relative):
    target=OUT/relative;target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,target);assert sha(src)==sha(target)
    files.append({'path':relative,'sha256':sha(target),'bytes':target.stat().st_size,'source':str(src.relative_to(REPO)).replace('\\','/')})
stage(HERE/'bin/Release/net481/ByzantineArmorerUI.dll','ByzantineArmorerUI.dll')
stage(HERE/'armorer-ui/info.json','info.json')
assert len(current['assets'])==10
for asset in current['assets']:
    source=ART/asset['source']
    assert sha(source)==asset['sha256']
    with Image.open(source) as im:assert list(im.size)==asset['dimensions']
    stage(source,asset['path'])
walk=json.loads((ART/'carry_walk_r4_receipt.json').read_text())
assert walk['frame_count']==256 and len(walk['frames'])==256
assert len({f['atlas_index'] for f in walk['frames']})==256
for frame in walk['frames']:
    key=str(frame['slot'])+('x' if frame['alternate'] else '')
    assert sha(ART/'_native/carry_walk_r4'/f'{key}.png')==frame['sha256']
for name in ['carry.png','carry_m.png']:
    stage(ART/'_native/carry_walk_r4'/name,'assets/world/'+name)
for n in range(1,17):
    source=ART/'_native/rack_r4'/f'lamellar_rack_stage_{n:02}.png'
    with Image.open(source) as im:assert im.size==(152,124)
    stage(source,f'assets/world/rack_{n:02}.png')
credits=OUT/'CREDITS.txt'
credits.write_text('Armor: Viking lamellar armor by nordwar, CC BY 4.0.\nhttps://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4\nhttps://creativecommons.org/licenses/by/4.0/\nModified torso/shoulders; R10 50mm GUI camera with softer R11 contour. Approved R3 sideways carry prop and R4 rack garment/mounting.\nNative worker, rack, button images N017/N018 and Heavy icon: Firefly Studios game assets; local installation only.\nFull walk composites extend the approved static carry appearance; in-game author review pending.\n',encoding='utf-8')
files.append({'path':'CREDITS.txt','sha256':sha(credits),'bytes':credits.stat().st_size,'source':'generated attribution'})
actual={str(p.relative_to(OUT)).replace('\\','/') for p in OUT.rglob('*') if p.is_file()}
assert actual=={r['path'] for r in files},'Unreceipted package file'
manifest={'schema':'byzantine_armorer_ui_package/1','plugin':'ByzantineArmorerUI','version':'0.2.4','art_manifest_sha256':sha(ART/'gui/r13/manifest.json'),'approved_R10_manifest_sha256':sha(ART/'gui/r10/manifest.json'),'prior_R3_checkpoint_manifest_sha256':sha(ART/'gui/manifest.json'),'camera_revision_receipt_sha256':sha(ART/'gui_r10_render_receipt.json'),'carry_receipt_sha256':sha(ART/'carry_walk_r4_receipt.json'),'files':files,
    'scope':'0.2.4 adds the shared Medium recruitment stock/debit API for Icon Bearer and Cataphract. Install with Garrison 0.5.4 and Units 0.1.40 for checked equipment receipts. 0.2.3 corrects the trade icon to a lossless 81x84 crop displayed at 70x73 (neighbors 35x36), keeping native margins and all previous button images. Leather and Medium occupy separate display piles; only Armory animation frames 161..176 use lamellar; native Leather 129..144 and other goods outside the Armory remain unchanged. Medium uses the actual native mode-57 market panel and controls, gold display, back and previous/next navigation between Leather and Heavy. Market ownership does not dim its inventory icon. Five-unit trades (Shift 25), native successful-trade sound. Stronger Heavy production checked image restored; Medium retains its softer R11 selection. Approved R10 camera/model, 256 carry frames, 16 rack stages and base yield of two before productivity bonus unchanged. Singleplayer; Medium auto-trading is not implemented.',
    'checks':'Zero-warning net481 build; 37 selection, 2758 economy, 4989 visual-plan and 17474 market assertions. Native cycle table, successful-trade sound path, managed command callsites and native XAML bindings audited. All 29 art/credit files unchanged from 0.2.3. 1512 controlled production-source Garrison checks exercise the real Medium ledger/API, bulk purchase and market/recruitment regressions. Native Armory file selection and building-animation ID decoding audited. All legal mixed Leather/Medium inventories checked against the four-rack display budget. Runtime hooks and screen rendering require in-game validation; game not launched by agent.'}
(HERE/'package/manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(f'Armorer 0.2.4 package: {len(files)} files; R13 market sizing, distinct Leather/Medium rack routing, 256 carry frames and 16 R4 rack stages staged and hashed.')
