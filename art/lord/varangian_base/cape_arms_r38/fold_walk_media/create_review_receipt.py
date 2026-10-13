"""Record completed transport and the agent's actual all-frame sheet inspection."""
from pathlib import Path
import sys, datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
import media_common_v3 as c

views={}
sheets=[]
for view in c.VIEWS:
    out=c.BANK_ROOT/'review_v3'/view
    media=c.read_json(out/'MEDIA.json')
    transport=media['videos'][view]
    c.require(media['native_sha256']=='e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53'
              and media['views']==[view] and media['decoded_frames']==60
              and transport['all_frames_decoded'] and transport['all_frames_contact_sheeted']
              and transport['frames']==60 and transport['fps']==30 and transport['duration_seconds']==2.0
              and transport['dimensions']==[480,576], 'Incomplete requested review: '+view)
    video=out/(view+'_walk.mp4')
    c.require(c.sha(video)==media['files'][video.name] and video.stat().st_size==transport['bytes'], 'Changed verified movie')
    render=c.BANK_ROOT/'media_fold_walk_v3'/('review__'+view)/'render.json'
    c.require(c.sha(render)==transport['source_render_receipt_sha256'], 'Changed source render receipt')
    for name in media['sheets']:
        c.require(c.sha(out/name)==media['files'][name], 'Changed inspected sheet')
        sheets.append({'path':str(out/name),'sha256':c.sha(out/name),'decoded_frames':20})
    views[view]={'video':str(video),'sha256':c.sha(video),'bytes':video.stat().st_size,
                 'media_receipt':str(out/'MEDIA.json'),'media_sha256':c.sha(out/'MEDIA.json'),
                 'render_receipt':str(render),'render_sha256':c.sha(render),
                 'mean_abs_rgb_error_255':transport['mean_abs_rgb_error'],
                 'maximum_frame_mean_abs_rgb_error_255':transport['max_frame_mean_abs_rgb_error'],
                 'source_frames':60,'decoded_frames':60,'fps':30,'seconds':2,'dimensions':[480,576]}
native=c.read_json(c.BANK_ROOT/'NATIVE_INPUTS_V3.json')['native_inputs']
report={'schema':'R38 fold002 complete motion review: final wrapper V3',
        'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status':'COMPLETE VERIFIED TWO-VIEW REVIEW MEDIA; CAPE NATURALNESS AND AUTHOR ACCEPTANCE PENDING',
        'source':native['source'],'source_sha256':native['source_sha256'],
        'actor_source':native['actor_source'],'actor_source_sha256':native['actor_source_sha256'],
        'native_raw_sha256':native['native_samples_sha256'],'native_recorded_samples':481,
        'native_selected_samples':[360,480],'scene_actor_review_phases':[240,360],
        'displayed_scene_frames':list(c.FRAMES),'displayed_actual_raw_frames':list(range(360,480,2)),
        'loop_residual_maximum_m':native['native_wrap_gap_m'],'loop_residual_rms_m':.001706266426,
        'synthetic_closure':False,'views':views,'total_mp4_bytes':sum(v['bytes'] for v in views.values()),
        'source_walk_pngs_verified':120,'decoded_video_frames_verified':120,
        'native_rendered_stills_verified':2,'personally_inspected_all_frame_sheets':sheets,
        'personal_inspection':'All120 decoded frames inspected as six full-resolution chronological sheets; selected original PNGs inspected separately. This is sheet inspection and verified cadence, not a claim of real-time video playback.',
        'selected_native_pngs_personally_seen':{
            'right_side':'Original still and scene240,246,270,300,330; adopted bytes are identical.',
            'rear_quarter':'Original still and scene252,270,300,330,358.'},
        'visual_observations':[
            'No large body disappearances, missing purple pants or missing gold boots are visible in the reviewed pixels.',
            'The lower cape trails behind the legs with changing long folds; the rear view gives a clearer drape than the side view.',
            'The lifted front collar strip and angular upper/waist folds remain prominent through the side cycle. This is not declared an accepted natural cape correction.',
            'The cape occludes much of the shoulders and back; capeless ArmV2 review and geometry/contact audits remain the appropriate evidence for arm fit.'
        ],
        'provenance':{'freeze':str(c.OWN/'FREEZE_V3.json'),'freeze_sha256':c.sha(c.OWN/'FREEZE_V3.json'),
                      'native_binding':str(c.BANK_ROOT/'NATIVE_INPUTS_V3.json'),
                      'native_binding_sha256':c.sha(c.BANK_ROOT/'NATIVE_INPUTS_V3.json'),
                      'side_method':'Exact actual V1 PNG bytes adopted with new correct per-image provenance; original121 actor/121integer+120half replay/UV/protected appearance proof explicitly reused.',
                      'rear_method':'Fresh serial headless native rendering after same actual actor/replay/UV/protected appearance checks; no native solve or save.',
                      'preserved_refusals':'V1 full-bank wrong top-level intent refused; V2 still sample assumption refused before new pixels; frozen bytes retained.',
                      'inherited_codec_dependency':'video_io imports original frozen media_common for equal numerical constants; its exact file hash is in FREEZE_V3 adoption authority and original FREEZE.',
                      'minor_wording':'Some frozen V3 schema labels still say V2; actual V3 paths/hashes are authority.'},
        'independent_review':'Read-only reviewer found no current native/source/PNG/recipe/transport blocker in V3 side recovery; no new jobs or edits performed by reviewer.',
        'native_saves':0,'native_solves':0,'desktop_use':False,'game_launch':False,'Downloads_output':False,
        'limits':'Lossy H264/JPG. These source/transport/pixel results do not establish contact safety, a seamless cloth loop, natural movement, game integration, or author acceptance. Root-owned contact/source audits are separate.',
        'review_writer_sha256':c.sha(__file__),'notes':str(c.OWN/'RECOVERY_NOTES.md')}
c.write_new_json(c.OWN/'PIXEL_REVIEW.json',report)
c.write_new_json(c.BANK_ROOT/'PIXEL_REVIEW.json',report)
print('Complete review receipt',c.sha(c.OWN/'PIXEL_REVIEW.json'),flush=True)
print('Total two MP4 bytes',report['total_mp4_bytes'],flush=True)
