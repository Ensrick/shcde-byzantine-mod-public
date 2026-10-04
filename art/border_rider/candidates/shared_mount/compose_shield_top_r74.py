"""Matched native fitting comparison and full-cycle close playback."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/shield_top_r74'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text());assert r['preservation_checks_pass'] and len(r['checks'])==39
    for path,h in r['frames'].items():
        assert sha(OUT/path)==h,path
        with Image.open(OUT/path) as im:assert im.getchannel('A').getbbox() is not None,path
    tilt=tuple(r['chosen_tilt_deg']);compar=Image.new('RGB',(1280,1352),media.BG)
    for row,view in enumerate(('front_left','rear_left')):
        for col,version in enumerate(('before','after')):
            label='Before' if version=='before' else f'After: {abs(tilt[0])-8} degrees more: top edge inward'
            compar.paste(media.panel(OUT/'_frames'/version/view/'20.png',label,640),(col*640,row*676))
    compar.save(OUT/'comparison.jpg',quality=96)
    profile=Image.new('RGB',(1280,676),media.BG)
    for col,version in enumerate(('before','after')):
        label='Before: shield edge' if version=='before' else f'Upper edge tipped inward {tilt[0]-8} degrees more'
        profile.paste(media.panel(OUT/'_frames'/version/'shield_side'/'20.png',label,640),(col*640,0))
    profile.save(OUT/'profile_comparison.jpg',quality=96)
    blink=[media.panel(OUT/'_frames'/version/'shield_side'/'20.png','Before (R73)' if version=='before' else 'After: upper edge 5 degrees farther inward',640).convert('P',palette=Image.Palette.ADAPTIVE,colors=128) for version in ('before','after')]
    blink[0].save(OUT/'profile_blink.gif',save_all=True,append_images=blink[1:],duration=1000,loop=0,disposal=2,optimize=False)

    panels=[]
    for phase in r['shot_table']:
        im=Image.new('RGB',(896,484),media.BG)
        for i,v in enumerate(('front_left','rear_left')):im.paste(media.panel(OUT/'_frames'/'after'/v/f'{phase:02d}.png',v.replace('_',' '),448),(448*i,0))
        panels.append(im)
    media.save_gif(panels,OUT/'shooting.gif')
    for view in ('front_left','rear_left'):
        sheet=Image.new('RGB',(1024,688),media.BG)
        ImageDraw.Draw(sheet).text((12,4),f'{view}: {abs(tilt[0])} degrees: top edge inward, complete cycle',font=media.FONT,fill=(238,233,221))
        for p in range(1,33):sheet.paste(media.panel(OUT/'_frames'/'after'/view/f'{p:02d}.png',f'{p:02d}',128),(((p-1)%8)*128,32+((p-1)//8)*164))
        sheet.save(OUT/f'{view}_phases.jpg',quality=96)
    sheet=Image.new('RGB',(1280,712),media.BG)
    for i,(name,degrees) in enumerate(r['aims']):sheet.paste(media.panel(OUT/'_frames'/'aims'/f'{name}.png',name.replace('_',' '),320),((i%4)*320,(i//4)*356))
    sheet.save(OUT/'eight_aims.jpg',quality=96)
    metrics=dict(selected_top_pitch_degrees=abs(tilt[0]),additional_since_r73_degrees=tilt[0]-8,face_yaw_degrees=tilt[2],outward_slide_m=tilt[3],upper_slide_m=tilt[4],distal_slide_m=tilt[1],checked_aim_phase_pairs=len(r['checks']),selected_max_shield_crossings=max(max(x['candidates'][str(tilt)]['contacts'].values()) for x in r['checks']),
        max_original_fist_error_m=max(x['r68_fist_error_m'] for x in r['checks']),
        full_draw_absolute_upper_inward_m={x['aim']:x['candidates'][str(tilt)]['absolute_upper_inward_m'] for x in r['checks'] if x['phase']==20},
        full_draw_upper_edge_inward_m={x['aim']:x['candidates'][str(tilt)]['upper_edge_inward_m'] for x in r['checks'] if x['phase']==20},
        native_phases=32,source_duration_ms=1950,body_geometry_and_rig_unchanged_during_fitting=True,
        author_review='pending',contact_free=False,installed=False)
    (OUT/'verification_metrics.json').write_text(json.dumps(metrics,indent=2))
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),gif_sha256=sha(OUT/'shooting.gif'),gif_bytes=(OUT/'shooting.gif').stat().st_size,
        duration_ms=1950,no_generated_inbetweens=True),indent=2))
    print(json.dumps(metrics,indent=2))
if __name__=='__main__':main()
