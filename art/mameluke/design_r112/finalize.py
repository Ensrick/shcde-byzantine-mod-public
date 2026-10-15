"""Validate selected source/media and write honestly scoped review metadata."""
from pathlib import Path
import json,hashlib
from PIL import Image
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112');R=H.parents[3]/'shcde-byzantine-mod'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(n):return json.loads((H/n).read_text())
def write(n,x):(H/n).write_text(json.dumps(x,indent=2)+'\n')
media=read('media_receipt.json');inspection=read('VISUAL_INSPECTION_LOG.json');contact=read('contact_audit.json');source=read('capture_boundary_receipt.json');rows=[];natives=[]
integrity=read('native_art_integrity.json');assert len(integrity['cases'])==4
for style in ['scale','lamellar']:
    p=H/(style+'_selected_render_receipt.json')
    if not p.exists():p=H/(style+'_render_receipt.json')
    z=json.loads(p.read_text());rows+=z['images'];natives+=z['native']
assert len(rows)==720 and len(natives)==4
for row in rows:assert sha(row['path'])==row['sha256']
seen={p['path']:p['sha256'] for sheet in inspection['inspected'] for p in sheet['source_pngs']}
assert len(inspection['inspected'])==24 and len(seen)==720 and seen=={r['path']:r['sha256'] for r in rows}
for sheet in inspection['inspected']:assert sha(sheet['path'])==sheet['sha256']
for z in natives:assert sha(z['scene'])==z['sha256']
for mode in ['stationary','riding']:
    z=source[mode+'_forward'];assert sha(z['cache'])==z['sha256'] and z['samples']==46
assert len(contact['observations'])==368
gifs=[]
for e in media['entries']:
    for view,z in e['views'].items():
        p=O/'review'/z['file'];assert sha(p)==z['sha256'];dur=0
        with Image.open(p) as gif:
            assert gif.n_frames==40
            for i in range(gif.n_frames):gif.seek(i);dur+=gif.info['duration'];gif.convert('RGB').load()
        assert dur==4000;gifs.append({'file':str(p),'sha256':sha(p),'frames':40,'duration_ms':dur})
assert len(gifs)==16
preserved={}
for rev in [108,109,110,111]:
    path=H.parent/('design_r'+str(rev))/'CURRENT_REVIEW.json';z=json.loads(path.read_text());preserved[str(rev)]={}
    for style,a in z['native_banks'].items():assert sha(a['scene'])==a['sha256'];preserved[str(rev)][style]=a['sha256']
config=R/'art/hoplite/sprites/sprite_config.json';assert sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
write('SELF_REVIEW.json',{'reviewer':'Sol (ChatGPT Codex), self-review, not independent','method':inspection['method'],'actual_visual_coverage':{'sheets':24,'selected_loop_PNGs':640,'static_proofs':80,'full_4_second_GIFs_decoded':16},'inspection_receipt_sha256':sha(H/'VISUAL_INSPECTION_LOG.json'),'source_sample_coverage':{'per_style_mode':46,'native_setup_cases':4,'original_arm_hand_finger_and_seat_replay':184,'cuff_hand_side_observations':368},'contact_audit_sha256':sha(H/'contact_audit.json'),'nonzero_cuff_observations':len(contact['nonzero']),'observations':inspection['observations'],'boundary_correction':read('boundary_correction.json'),'boundary_readback_sha256':sha(H/'boundary_readback.json'),'preserved_approved_banks':preserved,'actual_GIFs':gifs,'current_production_config_sha256':sha(config),'limitations':'Forward aim only. Native initial-pose review setups require supplied sampled replay; not baked game timelines. Ten-fps review sampling of existing30fps source. Other seven aims, arbitrary gait/aim clocks, facings/layers/joins, whole-body continuous contacts and all palette/coats/export/runtime/game gates remain open. Existing lining/underarm/waist findings are retained.','author_review':'pending','installed':False})
write('CURRENT_REVIEW.json',{'review':media['review'],'scope':'Eight complete forward bow previews: scale/lamellar, standing/riding, with saber/lance loadouts. Both carry a drawn bow and sheathed saber; only lance loadouts carry the diagonal under-shield back lance.','native_setups':[{'scene':z['scene'],'sha256':z['sha256'],'style':z['setup']['style'],'mode':z['setup']['mode'],'cache':z['setup']['cache']['cache'],'cache_sha256':z['setup']['cache']['sha256']} for z in natives],'native_playback':'Initial-pose native setups; outfit.apply/replay.py plus supplied source caches reproduce captured complete actions. These files are not baked action banks.','source_motion':'Approved original complete4s R58 body/bow motion, current R111 artwork. Separate native65 rig on copied identical-rest artwork; no current guard limits disabled. Only two discrete modulo-boundary samples on three copied rear-armor surfaces are corrected; original source files remain intact.','media':{'GIFs':16,'loop_PNG_slots':640,'proofs':80,'duration_seconds':4,'preview_fps':10},'author_review':'pending','installed':False,'self_review_receipt_sha256':sha(H/'SELF_REVIEW.json'),'next':'Review the forward fitting; remaining seven relative aims standing/riding on both styles/loadouts, independent gait/aim phase and layer audit, then current-outfit deaths/cheer and full finish/team/solid-coat gallery before export/integration.'})
print(json.dumps({'review':media['review'],'source_cases':4,'complete_forward_combinations':8,'nonzero_cuff_observations':len(contact['nonzero']),'author_review':'pending'}))
verdict=read('SELF_REVIEW.json');verdict['known_fit']=read('OPEN_FIT_OBSERVATIONS.json');verdict['native_art_integrity_sha256']=sha(H/'native_art_integrity.json');verdict['left_cuff_localization_sha256']=sha(H/'left_cuff_localization.json');write('SELF_REVIEW.json',verdict)
current=read('CURRENT_REVIEW.json');current['known_fit']=read('OPEN_FIT_OBSERVATIONS.json');current['self_review_receipt_sha256']=sha(H/'SELF_REVIEW.json');write('CURRENT_REVIEW.json',current)
