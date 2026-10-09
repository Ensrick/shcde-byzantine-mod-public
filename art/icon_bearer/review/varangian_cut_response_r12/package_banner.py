"""Aligned close banner review, using actual Cycles pixels at source timing."""
import argparse,hashlib,json,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser();ap.add_argument('--baseline',required=True);ap.add_argument('--candidate',required=True);ap.add_argument('--out',required=True)
a=ap.parse_args();base=Path(a.baseline);cand=Path(a.candidate);out=Path(a.out)
b=json.loads((base/'render_receipt.json').read_text());c=json.loads((cand/'render_receipt.json').read_text())
assert b['candidate_sha256']=='54f4ddfd6061cd4c763017af6a93b5299cf755d5a4358d06602df0d7cec8f1c0'
assert b['source_frames']==c['source_frames'] and b['views']==c['views'] and c['views'][0][0]=='banner'
media=json.loads((out/'media_receipt.json').read_text());assert media['candidate_sha256']==c['candidate_sha256']
font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/arial.ttf'),13);tiles=[]
for i in range(len(c['frames'])):
    tile=Image.new('RGB',(576,400),'#222426');d=ImageDraw.Draw(tile)
    for j,(folder,label) in enumerate(((base,'previous R11'),(cand,'more response'))):
        im=Image.open(folder/f'banner_{i:03}.png').convert('RGB');tile.paste(im.resize((288,384),Image.Resampling.LANCZOS),(j*288,0));d.text((j*288+6,384),label,font=font,fill='white')
    tiles.append(tile)
atlas=Image.new('RGB',(1152,500))
for i,t in enumerate(tiles):atlas.paste(t.resize((144,100)),(i%8*144,i//8*100))
palette=atlas.quantize(colors=96,method=Image.Quantize.MEDIANCUT)
indexed=[t.quantize(palette=palette,dither=Image.Dither.NONE) for t in tiles]
dest=out/'response_compare_banner.gif';dur=media['fast_gif_durations_ms']
indexed[0].save(dest,save_all=True,append_images=indexed[1:],loop=0,duration=dur,disposal=2,optimize=False)
with Image.open(dest) as gif:
    assert gif.n_frames==len(tiles)
    for i,dt in enumerate(dur):gif.seek(i);assert gif.info['duration']==dt
assert dest.stat().st_size<5_000_000
sheet=Image.new('RGB',(1152,500))
for i,t in enumerate(tiles):sheet.paste(t.resize((144,100)),(i%8*144,i//8*100))
sheet.save(out/'sheet_banner_compare.jpg',quality=94)
media['files'].update({p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in (dest,out/'sheet_banner_compare.jpg')})
media['banner_close_render_receipt']=c;media['baseline_banner_close_render_receipt']=b
(out/'media_receipt.json').write_text(json.dumps(media,indent=2)+'\n')
print('Verified aligned banner close review',dest.stat().st_size)
