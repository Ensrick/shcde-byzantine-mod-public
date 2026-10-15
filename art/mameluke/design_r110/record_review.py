"""Record the actual agent image inspection and verify delivered source/media."""
from pathlib import Path
import json,hashlib
from PIL import Image
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r110');root=O/'review'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((H/'media_receipt.json').read_text());names=[e['id'] for e in m['entries']];assert len(names)==4
images=[];native={}
for style in ['scale','lamellar']:
    b=json.loads((H/(style+'_scene_receipt.json')).read_text());assert sha(b['scene'])==b['scene_sha256'];native[style]=b['scene_sha256']
    r=json.loads((H/(style+'_render_receipt.json')).read_text());assert len(r['images'])==142
    for x in r['images']:assert sha(x['path'])==x['sha256'] and x['native_sha256']==b['scene_sha256'] and x['render_pose_error']<2e-5;images.append(x)
assert sum(x['stage']=='loop' for x in images)==256 and sum(x['stage']=='proof' for x in images)==28
for name,digest in m['files'].items():assert sha(root/name)==digest
inspected={}
for ident in names:
    for suffix in ['unique_decoded','proofs']:
        p=root/(ident+'_'+suffix+'.jpg');inspected[p.name]=sha(p)
gifs={}
for p in root.glob('*.gif'):
    with Image.open(p) as gif:
        assert gif.n_frames==64;duration=0;frames=[]
        for i in range(64):gif.seek(i);duration+=gif.info['duration'];frames.append(hashlib.sha256(gif.convert('RGB').tobytes()).hexdigest())
        assert duration==1600 and frames[:32]==frames[32:]
        gifs[p.name]={'sha256':sha(p),'bytes':p.stat().st_size,'decoded_frames':64,'duration_ms':duration,'second_cycle_identical_to_first':True}
assert len(gifs)==9
comparison=json.loads((H/'lamellar_cuff_comparison.json').read_text())
assert sha(comparison['before'])==comparison['before_sha256'] and sha(comparison['after'])==comparison['after_sha256']
inspected['lamellar_cuff_before_after.jpg']=sha(root/'lamellar_cuff_before_after.jpg')
review={'reviewer':'Sol (ChatGPT Codex), self-review; no independent reviewer','date':'2026-10-14','all_complete_loops_and_static_proofs_inspected':True,'method':'Actually opened all four chronological unique decoded sheets, covering32 native phases in both cameras per action, and all four seven-view production proof sheets via view_image. Every second complete GIF cycle is also decoded and byte-identical to the first; all9 GIF timings/counts verified. Also opened native right-grip/right-side scale saber and first scale/lamellar quarter frames. This is frame-sequence inspection, not a claim of real-time playback or author approval.','inspected_sheets':inspected,'native_banks':native,'raw_loop_images':256,'static_proofs':28,'individual_complete_GIFs':8,'unique_decoded_motion_phases_inspected':256,'total_individual_GIF_decoded_frames_verified':512,'combined_comparison_GIF':True,'GIFs':gifs,'observations':'Complete galloping gait and joins read continuously in the chronological frames. Rider remains seated; hand grips, shield, held/stowed weapon and original outfit textures remain stable. Full horse and lance in frame. No new visible body separation, cuff gap or uncontrolled weapon drift in these views. Native source/saved checks support sampled binding and timing preservation.','remaining':'Original covered forearm/lining overlaps, scale underarm opening and original gallop rear seam remain separately OPEN; source model is retained. Sampled geometry and static sequence review are not continuous/all-body collision certification. Final coats, all palette/team variants, eight exported facings and game playback remain unverified.','author_review':'pending','installed':False}
review['method']+=' Also actually opened the matched native lamellar cuff before/after close-up.'
review['local_changes']={'scale_lance':'2.5-degree native wrist roll toward neutral; original source meshes and fist retained.','lamellar_lance':'Original source wrist/fist; separate original-bracer copy with2.5mm distal cuff relief, source bracer remains unchanged for saber.'}
review['open_observed_waist_fit']=json.loads((H/'OPEN_WAIST_FIT.json').read_text())
review['observations']+=' Actual scale grip proof also exposes small waist trim through the sash; recorded OPEN, not passed or hidden. Other inherited local fit concerns remain open.'
review['additional_matched_baseline_renders']=1
(H/'SELF_REVIEW.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
print('284 native images and9 complete original-time GIFs verified;8 full inspection sheets actually opened.')
