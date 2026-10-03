"""Eight-side review from real Cycles frames, with the existing R38 bow anchors."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_anchor_r38 as bow
OUT=HERE.parents[1]/'review/all_sides_r48'
ORDER=[3,2,1,0,7,6,5,4]
NAMES={3:'Front',2:'Front right',1:'Right',0:'Rear right',7:'Rear',6:'Rear left',5:'Left',4:'Front left'}
BG=(45,48,52,255);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
FILES={};USED={}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def label(im,text):
    im=im.convert('RGBA');canvas=Image.new('RGBA',(im.width,im.height+32),BG);canvas.alpha_composite(im)
    ImageDraw.Draw(canvas).text((8,im.height+6),text,font=FONT,fill='white')
    return canvas.convert('RGB')

def gif(frames,dest,durations,overview=False):
    # Palette samples include windup, draw and release, preventing a palette
    # chosen only from rest from losing changing equipment colours.
    samples=[frames[i] for i in (0,len(frames)//3,2*len(frames)//3,len(frames)-1)]
    sample=Image.new('RGB',(frames[0].width*2,frames[0].height*2),BG[:3])
    for i,im in enumerate(samples):sample.paste(im,((i%2)*im.width,(i//2)*im.height))
    palette=sample.quantize(colors=192,method=Image.Quantize.MEDIANCUT)
    indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
    indexed[0].save(dest,save_all=True,append_images=indexed[1:],duration=durations,loop=0,optimize=True,disposal=2)
    with Image.open(dest) as im:
        total=sum((im.seek(i) or im.info['duration']) for i in range(im.n_frames))
    assert total==sum(durations),(dest,total)
    if overview and dest.stat().st_size>=5_000_000:
        factor=(4_300_000/dest.stat().st_size)**.5
        resized=[im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS) for im in frames]
        return gif(resized,dest,durations,overview=True)
    assert dest.stat().st_size<5_000_000,(dest,dest.stat().st_size)
    FILES[dest.name]={'sha256':sha(dest),'duration_ms':total,'size_bytes':dest.stat().st_size}
    print(dest.name,dest.stat().st_size,flush=True)

def package(kind,views,durations,title):
    count=len(next(iter(views.values())))
    for h,images in views.items():gif(images,OUT/f'{kind}_side{h+1}.gif',durations)
    grid=[];size=288;height=round(views[3][0].height*size/views[3][0].width)
    for i in range(count):
        im=Image.new('RGB',(size*4,height*2+32),BG[:3]);ImageDraw.Draw(im).text((8,6),title,font=FONT,fill='white')
        for j,h in enumerate(ORDER):im.paste(views[h][i].resize((size,height),Image.Resampling.LANCZOS),((j%4)*size,32+(j//4)*height))
        grid.append(im)
    gif(grid,OUT/f'{kind}_all_sides.gif',durations,overview=True)
    # Key phases are real output images, without interpolating or repainting.
    still=grid[count//3];still.save(OUT/f'{kind}_all_sides.jpg',quality=95)

def bows():
    bow.REPORT=json.loads((bow.OUT/'manifest.json').read_text(encoding='utf-8'))
    assert not bow.REPORT['probe']
    table=bow.REPORT['shot_table'];assert len(table)==39
    USED[str(bow.OUT/'manifest.json')]=sha(bow.OUT/'manifest.json')
    USED[str(bow.OUT/'review_checks.json')]=sha(bow.OUT/'review_checks.json')
    for family in ('standing','moving'):
        views={h:[] for h in range(8)}
        for h in range(8):
            for t in range(0,3900,50):
                upper=table[(t//50)%len(table)]-1;lower=(t//(100 if family=='standing' else 25))%32
                offset,residual=bow.alignment(family,h,h,upper,lower,432)
                assert residual<=.708
                im=Image.new('RGBA',(432,432),BG)
                im.alpha_composite(bow.layer(family,h,lower,432));im.alpha_composite(bow.layer('upper',h,upper,432),dest=offset)
                views[h].append(label(im,f'{NAMES[h]} / {t/1000:.2f}s'))
                for section,index in ((family,lower),('upper',upper)):
                    p=bow.OUT/'layers'/section/f'f{h}'/f'{index:02d}.png'
                    USED.setdefault(str(p),sha(p))
        package('bow_'+family,views,[50]*78,'Bow: '+('standing' if family=='standing' else 'riding')+' / all eight sides / R38 source')

def spears():
    for kind,receipt_name,indices,durations,title in (
        ('low_thrust','low_thrust_receipt.json',list(range(1,49,2)),[80,80,90]*8,'Latest low thrust / R47'),
        ('earlier_spear_cycle','earlier_spear_receipt.json',list(range(1,19)),[100]*18,'Earlier upper spear cycle / R40')):
        receipt=json.loads((OUT/receipt_name).read_text(encoding='utf-8'));USED[str(OUT/receipt_name)]=sha(OUT/receipt_name)
        views={h:[] for h in range(8)}
        for h in range(8):
            for f in indices:
                p=OUT/'frames'/kind/f'h{h}'/f'{f:02d}.png'
                assert sha(p)==receipt['rendered_files_sha256'][str(p.relative_to(OUT))]
                with Image.open(p) as im:
                    assert im.size==(480,480);box=im.getchannel('A').getbbox();assert box is not None
                    assert min(box)>0 and max(box)<480,('Clipped full figure',p,box)
                    views[h].append(label(im,f'{NAMES[h]} / frame {f:02d}'))
        package(kind,views,durations,title+' / all eight sides')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if '--spears-only' not in sys.argv:bows()
    if '--bows-only' not in sys.argv:spears()
    for path,digest in USED.items():assert sha(Path(path))==digest,('Source changed',path)
    mode='bows' if '--bows-only' in sys.argv else ('spears' if '--spears-only' in sys.argv else 'all')
    (OUT/f'{mode}_media_receipt.json').write_text(json.dumps({'operation':'Labels/background/resize and GIF timing on actual Cycles output; no anatomy edits or generated inbetweens.',
        'composer_sha256':sha(Path(__file__)),'media':FILES,'source_files_sha256':USED,'author_review':'pending','installed':False,
        'bow_clock_note':'Two complete 1.95s shots. The independent horse clock resets at the 3.9s GIF boundary, matching R38 preview; this is not a common gait/shot loop period.'},indent=2),encoding='utf-8')

if __name__=='__main__':main()
