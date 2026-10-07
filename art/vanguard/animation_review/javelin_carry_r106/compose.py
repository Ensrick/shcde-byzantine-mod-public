"""Complete 6.5-second loop, independently decoded GIF pixels and timings."""
import json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;kind=sys.argv[1];m=json.loads((HERE/f'manifest_{kind}.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17);out=Path(m['raw_render_root'])/'review';out.mkdir(parents=True,exist_ok=True)
for view in sys.argv[2:] or ('front_quarter','side','rear_quarter','sword_side'):
    r=json.loads((HERE/f'{kind}_{view}_receipt.json').read_text());assert r['sha256']==m['sha256'];frames=[]
    for f in r['frames']:
        im=Image.open(Path(r['render_root'])/f'p{f:03d}.png').convert('RGBA');panel=Image.new('RGB',(512,542),(35,35,35));panel.paste(im,(0,30),im.getchannel('A'));ImageDraw.Draw(panel).text((10,5),f'Vanguard {kind} 3-javelin R106 / {view} / {f}',fill='white',font=font);frames.append(panel)
    count=len(frames);assert count==(m['frames'][1]-m['frames'][0])//2;bands=math.ceil(count/8);atlas=Image.new('RGB',(4096,542*bands),(35,35,35))
    for i,im in enumerate(frames):atlas.paste(im,(i%8*512,i//8*542))
    palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);qs=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames];duration=[round((i+1)*100/r['preview_fps'])*10-round(i*100/r['preview_fps'])*10 for i in range(count)];assert sum(duration)==round(count*100/r['preview_fps'])*10
    dest=out/f'vanguard_javelin3_{kind}_{view}_r106.gif';qs[0].save(dest,save_all=True,append_images=qs[1:],duration=duration,loop=0,disposal=2,optimize=False,palette=palette.getpalette());gif=Image.open(dest);assert gif.n_frames==count
    for i,q in enumerate(qs):gif.seek(i);assert gif.info['duration']==duration[i];assert ImageChops.difference(gif.convert('RGB'),q.convert('RGB')).getbbox() is None
    for b in range(bands):
        sheet=Image.new('RGB',(1024,542),(35,35,35))
        for j in range(min(8,count-b*8)):sheet.paste(frames[b*8+j].resize((256,271)),(j%4*256,j//4*271))
        sheet.save(out/f'qa_{view}_{b+1}.jpg',quality=94)
    print(view,count,'decoded frames',sum(duration),'ms')
