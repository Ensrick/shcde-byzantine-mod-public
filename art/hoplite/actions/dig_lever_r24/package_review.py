"""Package existing final R24 evidence; never save or alter a Blender scene."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

H=Path(__file__).resolve().parent
REPO=H.parents[3]
OUT=H/'out'
REVIEW=REPO/'art/hoplite/review/dig_lever_r24'

def sha(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def record(path):
    path=Path(path)
    return {'path':path.resolve().relative_to(REPO).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}

def portable(value):
    if isinstance(value,dict): return {k:portable(v) for k,v in value.items()}
    if isinstance(value,list): return [portable(v) for v in value]
    if isinstance(value,str):
        for prefix in (str(REPO)+'/',str(REPO)+'\\',REPO.as_posix()+'/'): value=value.replace(prefix,'')
        return value.replace('\\','/')
    return value

def receipt(source,name):
    data=portable(json.loads(source.read_text()))
    data['raw_receipt']=record(source)
    target=REVIEW/name
    target.write_text(json.dumps(data,indent=2)+'\n')
    return record(target)

def diagnostic_sheet(root):
    data=json.loads((root/'render_manifest.json').read_text())
    selected=(1,54,83,109,155,189,193)
    views=('front','right','front34')
    canvas=Image.new('RGB',(840,310*len(selected)),(219,217,209))
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
    pins=[]
    for row,frame in enumerate(selected):
        item=next(r for r in data['records'] if r['frame']==frame)
        for col,view in enumerate(views):
            path=root/item['views'][view]['image']
            if sha(path)!=item['views'][view]['sha256']: raise ValueError('Changed diagnostic image')
            with Image.open(path) as image:
                canvas.paste(image.convert('RGB').resize((280,280),Image.Resampling.LANCZOS),(col*280,row*310+30))
            draw.text((col*280+5,row*310+7),f"{view} | shield hidden | {item['t']:.2f}s",font=font,fill=(28,28,28))
            pins.append(record(path))
    target=REVIEW/'arms_unobstructed_r24.png'
    canvas.save(target)
    return {'media':record(target),'source_images':pins,'scope':'Render-only shield hiding; equipped candidate unchanged.'}

def main():
    REVIEW.mkdir(parents=True,exist_ok=True)
    config=json.loads((H/'package_inputs.json').read_text())
    candidate=OUT/'hoplite_lever_r24.blend'
    checks=json.loads((OUT/config['checks']).read_text())
    if not checks['mechanical_checks_passed']: raise ValueError('Mechanical checks failed')
    if sha(candidate)!=checks['candidate_sha256'] or sha(candidate)!=config['candidate_sha256']:
        raise ValueError('Saved candidate changed')
    source=H.parent/'dig_r20/out/key/p14.blend'
    master=H.parents[1]/'sleeve_join_r1/model/hoplite_sleeve_join.blend'
    if sha(source)!='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4': raise ValueError('Protected p14 changed')
    if sha(master)!='9e711895fa6b36ef92ebe4ec672f7b6d1623de31c13ac27604e402624357384c': raise ValueError('Protected master changed')
    reports=[receipt(OUT/config['checks'],'reopened_checks.json')]
    for folder,name in ((config['renders'],'render_manifest.json'),(config['diagnostics'],'diagnostic_render_manifest.json')):
        path=OUT/folder/'render_manifest.json'; data=json.loads(path.read_text())
        if data['source_sha256']!=sha(candidate) or data['render_script_sha256']!=sha(H/'render_review.py'):
            raise ValueError('Stale rendered review')
        reports.append(receipt(path,name))
    reports.append(receipt(OUT/config['inspection']/'inspection_manifest.json','inspection_manifest.json'))
    path=REVIEW/'media_manifest.json'; media=portable(json.loads(path.read_text()))
    if media['candidate_scene_sha256']!=sha(candidate) or media['gif_duration_ms']!=3200: raise ValueError('Wrong media timing/source')
    path.write_text(json.dumps(media,indent=2)+'\n')
    diagnostic=diagnostic_sheet(OUT/config['diagnostics'])
    references=[record(p) for p in sorted((H/'reference').glob('*')) if p.suffix in ('.json','.md','.py')]
    manifest={
        'schema':'hoplite_dig_lever_r24_review/1','date':'2026-10-07','state':'PROPOSED',
        'author_approved':False,'installed':False,'scope':'Complete equipped shove, lower-hand-supported lever, loaded side release and empty recovery; author review pending.',
        'candidate':record(candidate),'fps':60,'duration_s':3.2,
        'baseline':{'scene':record(source),'key':record(H.parents[1]/'review/dig_motion_r21/protected_baseline_key.json'),
                    'repaired_master':record(master),'tag':'hoplite-dig-primed-v14','commit':'6e98a28b','approved_detail':'Primed pose and both complete grasps only.'},
        'rejected_predecessor':{'revision':'R23','commit':'e4d1527c','reason':'Author says squatting, insufficient arms, then requests lever and side toss.'},
        'recipe_inputs':[record(H/n) for n in ('cycle.json','build_cycle.py','arm_solver.py','validate_cycle.py','render_review.py','assemble_review.py','inspect_frames.py','package_review.py','package_inputs.json')],
        'reports':reports,'references':references,
        'human_reference':{'research_receipt':record(H.parent/'dig_motion_r21/reference/research_receipt.json'),
                           'source':record(REPO/'art/reference_workflow/sources/kaykit_tools_1_1/Rig_Medium_Tools.glb'),
                           'license':record(REPO/'art/reference_workflow/sources/kaykit_tools_1_1/LICENSE_animations.txt'),
                           'adapted_detail':'Inspected handle-down/blade-up and lateral release mechanics; original narrow grips and one-handed recovery not copied.'},
        'media':[record(REVIEW/n) for n in ('dig_lever_r24_multiview.gif','dig_lever_r24_phases.png','dig_lever_r24_hand_strips.png','media_manifest.json','changes.md')],
        'unobstructed_diagnostic':diagnostic,
        'checks':{'full_and_half_samples':checks['sample_count'],'native_frames':checks['full_frame_samples'],
                  'max_full_grip_position_m':checks['maxima']['full_hand_position_error_m']['value'],
                  'max_half_grip_position_m':checks['maxima']['half_hand_position_error_m']['value'],
                  'phase_mesh_crossing_pairs':checks['mesh_triangle_crossing_pairs'],
                  'original_assets_rests_fingers_lengths_feet_shield_mount_endpoints_preserved':True},
        'observations':config['observations'],
        'review_scope':'All rendered timestamps and shield-hidden selected poses; native mesh contacts and mechanical checks are separate. No universal collision or natural-motion claim.',
        'preview_ground':{'top_z_m':0,'bottom_z_m':-.22,'saved_in_candidate':False},
        'shared_animation_status':'Full native human rig is reusable candidate data, but no approved new shared full dig bank has been promoted.',
        'installed_dig_fill':'B4','protected_sources_saved':False,
    }
    (REVIEW/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('R24_PACKAGE_DONE',json.dumps(record(REVIEW/'manifest.json')))

if __name__=='__main__': main()
