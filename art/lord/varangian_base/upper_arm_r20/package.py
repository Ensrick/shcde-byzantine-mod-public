"""Package complete15fps body-coverage reviews; preserve source render pixels."""
import json,hashlib,sys,shutil
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);out=root/'packaged';out.mkdir(exist_ok=True);dest=Path('C:/Users/danjo/Downloads/Lord_Upperarms_R20');dest.mkdir(exist_ok=True);receipt={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for view in ['quarter','front']:
 paths=sorted((root/view).glob('frame_*.png'));assert len(paths)==31
 images=[Image.open(p).convert('RGB') for p in paths];dur=[round((i+1)*1000/15/10)*10-round(i*1000/15/10)*10 for i in range(31)]
 gif=out/f'Lord_Upperarms_R20_{view}.gif';q=[im.quantize(colors=128) for im in images];q[0].save(gif,save_all=True,append_images=q[1:],duration=dur,loop=0,disposal=2,optimize=False);assert Image.open(gif).n_frames==31;shutil.copy2(gif,dest/gif.name)
 pages=[]
 for page in range(2):
  canvas=Image.new('RGB',(1040,1260),(40,40,40));draw=ImageDraw.Draw(canvas)
  for cell,i in enumerate(range(page*16,min((page+1)*16,31))):
   x=(cell%4)*260;y=(cell//4)*315;draw.text((x+5,y+5),f'{view} frame {240+i*4}',fill='white');im=images[i].copy();im.thumbnail((250,285));canvas.paste(im,(x+(260-im.width)//2,y+22))
  path=out/f'{view}_page_{page+1}.png';canvas.save(path);pages.append(str(path))
 receipt[view]=dict(render_frames=31,sample_fps=15,native_fps=60,duration_ms=sum(dur),gif_sha256=sha(gif),source_frame_hashes={p.name:sha(p) for p in paths},contact_pages=pages)
for view in ['front','quarter','rear']:
 p=Path('C:/CodexArtBackups/lord-varangian/upper_arm_r20/restored_v3')/(view+'.png');shutil.copy2(p,dest/('close_'+view+'.png'))
shutil.copy2(root/'quarter/frame_000.png',dest/'whole_model.png')
(out/'transport.json').write_text(json.dumps(receipt,indent=2));print('Packaged both complete31-frame15fps walking coverage views; native60fps action untouched.')
