from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,argparse
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/shield_collision_r71');p=argparse.ArgumentParser();p.add_argument('--view');p.add_argument('--shape',choices=['round','teardrop'],required=True);args=p.parse_args();receipt={};W=W/args.shape
for name in ['game','right','opposite']:
 if args.view and name!=args.view:continue
 frames=[];paths=sorted((W/'full'/name).glob('p*.png'));assert len(paths)==97
 for path in paths:
  im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(40,42,44));bg.alpha_composite(im);im=bg.convert('RGB');ImageDraw.Draw(im).text((10,8),f'{args.shape} / {name} / {(int(path.stem[1:])-1)/40:.2f}s',fill='white');frames.append(im)
 samples=Image.new('RGB',(900,900))
 for i,f in enumerate([0,12,24,36,48,60,72,84,96]):samples.paste(frames[f].resize((300,300)),(i%3*300,i//3*300))
 palette=samples.quantize(colors=128);dest=H/f'{args.shape}_shield_death_{name}_r71.gif'
 encoded=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames];encoded[0].save(dest,save_all=True,append_images=encoded[1:],duration=50,loop=0,optimize=False)
 sheet=Image.new('RGB',(1800,4080),(40,42,44));draw=ImageDraw.Draw(sheet)
 with Image.open(dest) as gif:
  assert gif.n_frames==97
  for i in range(97):
   gif.seek(i);x=i%6*300;y=i//6*240;sheet.paste(gif.convert('RGB').resize((225,225)),(x+35,y+15));draw.text((x+10,y+3),f'{i*2+1:03d} / {i*.05:.2f}s',fill='white')
 sheet.save(H/f'{args.shape}_timeline_{name}_r71.jpg',quality=93)
 audit=W/'decoded_audit';audit.mkdir(exist_ok=True)
 with Image.open(dest) as gif:
  for block,start in enumerate(range(0,97,25)):
   tile=Image.new('RGB',(1500,1500),(40,42,44));d=ImageDraw.Draw(tile)
   for i in range(start,min(start+25,97)):
    gif.seek(i);x=(i-start)%5*300;y=(i-start)//5*300;tile.paste(gif.convert('RGB').resize((290,290)),(x+5,y+10));d.text((x+8,y+2),f'{i*2+1:03d} / {i*.05:.2f}s',fill='white')
   tile.save(audit/f'{name}_{block}.jpg',quality=94)
 receipt[name]={'path':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'frames':97,'duration_ms':4850,'pixels':480,'bytes':dest.stat().st_size}
(H/(args.shape+'_media_receipt_'+args.view+'.json' if args.view else args.shape+'_media_receipt.json')).write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
