"""Verify reviewed media and source preservation; make a checksummed native backup."""
from pathlib import Path
import hashlib,json,shutil,zipfile
from PIL import Image
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r111');R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(n,x):(H/n).write_bytes((json.dumps(x,indent=2)+'\n').encode('utf-8'))
inspection=json.loads((H/'VISUAL_INSPECTION_LOG.json').read_text());assert inspection['actual_pixel_inspection_complete'] and len(inspection['sheets'])==16
for row in inspection['sheets']:assert sha(row['path'])==row['sha256']
media=json.loads((H/'media_receipt.json').read_text());root=Path(media['review']).parent;assert len(media['entries'])==8
for n,digest in media['files'].items():assert sha(root/n)==digest
images=[];banks={};counts={};native_receipts={}
for style in ['scale','lamellar']:
    native=json.loads((H/(style+'_scene_receipt.json')).read_text());assert not native['failed_fit_samples'] and sha(native['scene'])==native['scene_sha256']
    assert sum(row['samples'] for row in native['checks'].values())==604
    banks[style]={'scene':native['scene'],'sha256':native['scene_sha256'],'presets':list(native['presets'])};native_receipts[style]=sha(H/(style+'_scene_receipt.json'))
    rendered=json.loads((H/(style+'_render_receipt.json')).read_text());assert len(rendered['images'])==336
    for row in rendered['images']:
        assert sha(row['path'])==row['sha256'] and row['native_sha256']==native['scene_sha256'] and row['render_pose_error']<2e-5
        images.append(row)
    counts[style]={'native_half_frame_samples':604,'actual_equipped_build_samples':sum(len(z['contacts']) for z in native['checks'].values()),'raw_images':336,'save_reopened':True}
assert len(images)==672 and sum(row['stage']=='loop' for row in images)==600
gifs={}
for file in root.glob('*.gif'):
    if file.name.endswith('_both_armor_types.gif'):
        stroke=file.name.removesuffix('_both_armor_types.gif');entry=next(e for e in media['entries'] if e['stroke']==stroke)
    else:entry=next(e for e in media['entries'] if any(v['file']==file.name for v in e['views'].values()))
    expected=round(entry['duration_seconds']*40)
    with Image.open(file) as gif:
        assert gif.n_frames==expected;hashes=[];duration=0
        for i in range(gif.n_frames):
            gif.seek(i);duration+=gif.info['duration'];hashes.append(hashlib.sha256(gif.convert('RGB').tobytes()).hexdigest())
        assert duration==round(entry['duration_seconds']*2000) and hashes[:expected//2]==hashes[expected//2:]
    gifs[file.name]={'sha256':sha(file),'frames':expected,'duration_ms':duration,'second_cycle_identical':True}
assert len(gifs)==20
preserved={}
for revision in [108,109,110]:
    path=H.parent/('design_r'+str(revision))/'CURRENT_REVIEW.json';record=json.loads(path.read_text());preserved['R'+str(revision)]={}
    for style,z in record['native_banks'].items():
        assert sha(z['scene'])==z['sha256'];preserved['R'+str(revision)][style]=z['sha256']
captures=json.loads((H/'capture_receipt.json').read_text())
for value in captures.values():assert sha(value['scene'])==value['sha256'] and sha(value['cache'])==value['cache_sha256']
integrity=json.loads((H/'native_asset_integrity.json').read_text())
for style,row in integrity['banks'].items():assert row['sha256']==banks[style]['sha256']
review={'reviewer':'Sol (ChatGPT Codex), self-review; no independent reviewer','date':'2026-10-15','method':'Actually opened all16 full chronological native timeline/angle-grip sheets through view_image. These cover all600 unique PNG animation observations and72 static proofs. GIFs are additionally fully decoded for counts/timing/byte-identical repeated cycles. Chronological image inspection, not realtime playback or author acceptance.','inspection':inspection,'banks':banks,'counts':counts,'native_asset_integrity_sha256':sha(H/'native_asset_integrity.json'),'native_receipt_hashes':native_receipts,'preserved_prior_banks':preserved,'observations':'Complete windup, delivery, follow-through and recovery retained from existing sources. Rider stays seated, head/torso remain connected, whole horse and held weapon remain in frame in reviewed views. Original fists/fingers and palette/texture details retained. Cuff fit and missing scale sleeve Twist skin corrected on separate copies; original artwork/actors preserved. No source attack pose/clock changes used.','actual_GIF_validation':gifs,'raw_unique_loop_images':600,'static_proofs':72,'source_motion_changed':False,'remaining':'Author verdict, other finish/team/solid-horse palettes, all exported facings/lighting, bow/death/cheer adoption, sprite/runtime/game integration. Existing covered-forearm/lining, underarm and waist findings remain separate. Sampled physical checks are not continuous whole-body collision certification.','author_review':'pending','installed':False}
review['observed_open_fit']=json.loads((H/'OPEN_FIT_OBSERVATIONS.json').read_text())
write('SELF_REVIEW.json',review)
write('CURRENT_REVIEW.json',{'review':str(root/'index.html'),'native_banks':banks,'scope':'Eight complete current-outfit attacks: saber down/up and lance forward/down for scale and lamellar. Source motion and clocks retained; original hands unchanged.','native_presets':'Mameluke_R111_presets; core.activate selects p.actor and exact source guard; body/cuff palette roles mirrored.','local_fit':'Separate native wrist cuff copies with4mm relief; scale sleeve native forearm Twist weighting on a copy, complete reference surface error below0.5micrometre. No source motion layer.','author_review':'pending','installed':False,'next_after_author_approval':'Mounted bow audit on both current outfits/loadouts, then deaths/cheer and full finish/team/horse gallery; see CURRENT_CHECKLIST.md.'})
# Pin actual delivered recipes and current external helper dependencies, without
# implying these completion-time helper hashes are per-job runtime tracing.
dependencies=[H.parent/'design_r108/adopt.py',H.parent/'design_r108/bank.py',H.parent/'design_r99/motion.py',H.parent/'design_r88/guard.py',H.parent/'design_r93/fit.py',H.parent/'design_r100/fit_cuff.py',H.parent/'design_r70/grip_contacts.py',H.parent/'design_r67/bulk_surface.py',R/'art/cataphract/candidates/right_arm_guard_r1/controls.py',R/'art/cataphract/candidates/rear_trim_r7/common.py',R/'art/cataphract/review/shield_collision_r71/contact_geometry.py',R/'art/tools/gear_kit.py',R/'art/hoplite/sprites/render_sprites.py',R/'art/hoplite/sprites/sprite_config.json']
write('dependency_receipt.json',{'captured':'2026-10-15 at finalization','local_recipes':{p.name:sha(p) for p in H.glob('*.py')},'external_helpers':{str(p):sha(p) for p in dependencies},'scope':'Current files pinned for reproduction. Each native job separately retains its actual local source snapshot/input_hashes/logs; source guard and render config were explicitly hash-checked during execution.'})
archive=O/'Mameluke_R111_Melee_Review_Backup.zip';assert not archive.exists()
files={}
for z in banks.values():files['native/'+Path(z['scene']).name]=Path(z['scene'])
for p in H.rglob('*'):
    if p.is_file() and '__pycache__' not in p.parts:files['recipes/'+p.relative_to(H).as_posix()]=p
for folder in ['frames','review','self_review','run_inputs']:
    for p in (O/folder).rglob('*'):
        if p.is_file():files[folder+'/'+p.relative_to(O/folder).as_posix()]=p
for p in O.glob('*.npz'):files['captures/'+p.name]=p
total=sum(p.stat().st_size for p in files.values());free=shutil.disk_usage(O).free;assert free>total*1.3+2*1024**3
manifest={name:{'sha256':sha(p),'bytes':p.stat().st_size} for name,p in files.items()}
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for name,p in files.items():z.write(p,name)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name,record in manifest.items():
        with z.open(name) as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==record['sha256']
write('backup_receipt.json',{'archive':str(archive),'sha256':sha(archive),'bytes':archive.stat().st_size,'members':len(manifest)+1,'uncompressed_input_bytes':total,'free_bytes_before':free,'crc_verified':True,'every_member_sha256_verified':True,'included':'Both final native banks; full raw/review/self-review media; all recipes/receipts/logs; source caches and run input snapshots.','failed_native_preservation':'Rejected/failed/intermediate native scenes remain unchanged in the owned CodexArt folder; source hashes/logs/recipes preserved. They are not duplicated into this final-native backup.','author_review':'pending','installed':False})
print('Eight complete native attacks verified and backed up:',root/'index.html')
