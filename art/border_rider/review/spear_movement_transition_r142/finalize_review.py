"""Bind complete native proposal/evidence/media; never grant author approval."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent;R=O.parents[3];BG=(139,139,139)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def panel(p,size):
    a=Image.open(p).convert('RGBA');b=Image.new('RGBA',a.size,BG+(255,));b.alpha_composite(a)
    return b.convert('RGB').resize(size,Image.Resampling.LANCZOS)
def main():
    arm=json.loads((O/'armproof_manifest.json').read_text(encoding='utf-8'));font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
    by={(r['label'],r['view']):r for r in arm['frames']}
    labels={'before_attentive':'Previous attentive: forward','after_attentive':'New attentive: upright','lower_mid':'Lowering midpoint','gallop':'Forward gallop','raise_mid':'Raising midpoint'}
    sheet=Image.new('RGB',(440*len(labels),464*3),BG);d=ImageDraw.Draw(sheet)
    for y,view in enumerate(arm['views']):
        for x,label in enumerate(labels):
            row=by[label,view];sheet.paste(panel(O/row['file'],(440,440)),(x*440,y*464+24));d.text((x*440+8,y*464+2),labels[label]+' / '+view,font=font,fill=(25,25,25))
    dest=O/'whole_arm_before_after.jpg';sheet.save(dest,quality=94)
    evidence=['inputs.json','attentive_native_receipt.json','entry_gallop_stop_native_receipt.json','independent_native_verification.json',
        'entry_gallop_stop_cape_provenance.json','attentive_cape_provenance.json','movement_shot_receipt.json','movement2_shot_receipt.json','attentive_shot_receipt.json',
        'entry_gallop_stop_full_render_manifest.json','attentive_full_render_manifest.json','entry_gallop_stop_full_layout_manifest.json','attentive_full_layout_manifest.json','armproof_manifest.json']
    for name in ['movement2_shot_receipt.json','attentive_shot_receipt.json']:
        data=json.loads((O/name).read_text(encoding='utf-8'));assert not any(data['max_contacts'].values())
        assert sha(Path(data['candidate']))==data['candidate_sha256']
        assert sha(Path(data['native_samples']))==data['native_samples_sha256']
    native=json.loads((O/'independent_native_verification.json').read_text(encoding='utf-8'));assert native['sources_unchanged']
    assert [a['whole_and_half_phases'] for a in native['actions']]==[641,289]
    frame_count=0
    for name in ('entry_gallop_stop_full_render_manifest.json','attentive_full_render_manifest.json','armproof_manifest.json'):
        data=json.loads((O/name).read_text(encoding='utf-8'))
        for row in data['frames']:assert sha(O/row['file'])==row['sha256'];frame_count+=1
    media=[dest.name]
    for name in ('entry_gallop_stop_full_layout_manifest.json','attentive_full_layout_manifest.json'):
        data=json.loads((O/name).read_text(encoding='utf-8'))
        for row in data['outputs']:assert sha(O/row['file'])==row['sha256'];media.append(row['file'])
    report={'schema':'border-rider-r142-complete-native-review/1','date':'2026-10-10','state':'PROPOSED — author review pending',
        'scope':'Only upright attentive carry and complete spear movement entry/stop audition, original relaxed source retained.',
        'sources':{'movement':'movement2_shot_receipt.json','attentive':'attentive_shot_receipt.json'},
        'native_phase_checks':930,'checked_cloth_frames':{'movement':176,'attentive':352},'cloth_surface_crossings':0,
        'actual_native_render_frames':frame_count,'background_rgb':BG,
        'evidence':{p:sha(O/p) for p in evidence},'media':{p:sha(O/p) for p in media},
        'recipes':{p.name:sha(p) for p in O.glob('*.py')},
        'protected_shield_approval':'art/border_rider/review/sentinel_shields_r141/AUTHOR_APPROVAL_2026-10-10.json',
        'protected_shield_approval_sha256':sha(R/'art/border_rider/review/sentinel_shields_r141/AUTHOR_APPROVAL_2026-10-10.json'),
        'first_movement_cape_bake':'Diagnostic retained:173 armor triangle pairs; additional exact animated armor collider cleared them in the separate second bake.',
        'native_body_endpoints_match':True,'cloth_loop_endpoints_certified':False,'runtime_routes_changed':False,'sprites_exported':False,'installed':False,
        'remaining':['Author playback verdict','Cloth/gait joins for arbitrary entry/cancel/stop phase','Native shared-clock routing and interrupt coverage',
            'Final directional/coats/shields export and live acceptance','Separate shooting duplicate/back-spear corrections']}
    (O/'review_manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('R142 complete native review bound:',frame_count,'native renders;930 pose checks;528 cloth frames;author review pending')
if __name__=='__main__':main()
