"""Package unchanged render frames for complete-motion visual review."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);out=root/'packaged';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();receipt={}
for view in (sys.argv[2:] or ['front_left','rear_left']):
 folder=root/view;paths=sorted(folder.glob('frame_*.png'));assert len(paths)==91,(view,len(paths))
 images=[Image.open(p).convert('RGB') for p in paths]
 # Exact source clock30fps in aggregate, using GIF's10ms duration quantization.
 durations=[round((i+1)*1000/30/10)*10-round(i*1000/30/10)*10 for i in range(91)]
 gif=out/f'Lord_Idle_R18_{view}.gif';palette=[im.quantize(colors=96) for im in images]
 palette[0].save(gif,save_all=True,append_images=palette[1:],duration=durations,loop=0,disposal=2,optimize=False)
 pages=[]
 for page in range(5):
  canvas=Image.new('RGB',(1040,1260),(40,40,40));draw=ImageDraw.Draw(canvas)
  for cell,i in enumerate(range(page*20,min((page+1)*20,91))):
   x=(cell%4)*260;y=(cell//4)*252;draw.text((x+5,y+4),f'{view} source frame {660+2*i}',fill='white');im=images[i].copy();im.thumbnail((250,230));canvas.paste(im,(x+(260-im.width)//2,y+20))
  path=out/f'{view}_page_{page+1}.png';canvas.save(path);pages.append(str(path))
 reopened=Image.open(gif);assert reopened.n_frames==91
 receipt[view]=dict(render_frames=91,native_source_frames=list(range(660,841,2)),gif_frames=reopened.n_frames,duration_ms=sum(durations),gif=str(gif),gif_sha256=sha(gif),frame_hashes={p.name:sha(p) for p in paths},contact_pages=pages)
(out/'transport.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('Packaged91 exact render frames/view; GIF durations preserve three-second idle clock.')
