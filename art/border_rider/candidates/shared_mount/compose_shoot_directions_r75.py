"""Native directional playbacks, complete phase sheets and source hashes."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/shoot_directions_r75'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text())
    assert r['checks_pass'] and len(r['frames'])==512
    for p,h in r['frames'].items():assert sha(OUT/p)==h,p
    labels={'forward':'Forward','forward_right':'Forward right','right':'Right','rear_right':'Rear right','rear':'Rear','rear_left':'Rear left','left':'Left','forward_left':'Forward left'}
    aims=[n for n,d in r['aims']]
    for name in aims:
        sheet=Image.new('RGB',(1024,688),media.BG)
        ImageDraw.Draw(sheet).text((12,4),labels[name]+' — all 32 phases',font=media.FONT,fill=(238,233,221))
        for p in range(1,33):sheet.paste(media.panel(OUT/'_frames'/'front_left'/name/f'{p:02d}.png',f'{p:02d}',128),(((p-1)%8)*128,32+((p-1)//8)*164))
        sheet.save(OUT/f'{name}_phases.jpg',quality=96)
        panels=[]
        for phase in r['shot_table']:
            im=Image.new('RGB',(896,484),media.BG)
            for k,v in enumerate(('front_left','rear_left')):
                im.paste(media.panel(OUT/'_frames'/v/name/f'{phase:02d}.png',labels[name]+' / '+v.replace('_',' '),448),(k*448,0))
            panels.append(im)
        media.save_gif(panels,OUT/f'{name}.gif')
        rear=Image.new('RGB',(1024,688),media.BG)
        ImageDraw.Draw(rear).text((12,4),labels[name]+' - rear view, all 32 phases',font=media.FONT,fill=(238,233,221))
        for phase in range(1,33):rear.paste(media.panel(OUT/'_frames'/'rear_left'/name/f'{phase:02d}.png',f'{phase:02d}',128),(((phase-1)%8)*128,32+((phase-1)//8)*164))
        rear.save(OUT/f'{name}_rear_phases.jpg',quality=96)
    for group,names in [('forward_and_right',aims[:4]),('rear_and_left',aims[4:])]:
        panels=[]
        for p in r['shot_table']:
            im=Image.new('RGB',(768,840),media.BG)
            for i,n in enumerate(names):im.paste(media.panel(OUT/'_frames'/'front_left'/n/f'{p:02d}.png',labels[n],384),((i%2)*384,(i//2)*420))
            panels.append(im)
        media.save_gif(panels,OUT/f'{group}.gif')
    sheet=Image.new('RGB',(1536,1644),media.BG)
    for i,n in enumerate(aims):sheet.paste(media.panel(OUT/'_frames'/'front_left'/n/'21.png',labels[n]),((i%3)*512,(i//3)*548))
    sheet.save(OUT/'full_draw_eight_aims.jpg',quality=96)
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),native_phases=32,shot_duration_ms=1950,generated_inbetweens=False,
        gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in OUT.glob('*.gif')}),indent=2))
if __name__=='__main__':main()
