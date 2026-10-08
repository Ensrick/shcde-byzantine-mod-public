"""Fixed-pivot eight-facing review with the existing geometric shadow recipe."""
import json,sys,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/hoplite/sprites'));import finish_sprites as fs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'render_receipt.json').read_text());assert sha(r['scene'])==r['sha256']
root=Path(r['root']);raw=root/'raw';out=root/'finished';out.mkdir(exist_ok=True)
review=root/'review';review.mkdir(exist_ok=True);rows=[];topologies={};union=None
for row in r['rows']:
 key=row['key'];body=Image.open(raw/row['image']).convert('RGBA');assert body.size==(384,384)
 data=np.load(raw/(key+'.shadow.npz'));name=str(data['topology']);pts=data['pts32'].astype(np.float64)/32
 if name not in topologies:topologies[name]=np.load(raw/name)
 cover=fs.shadow_coverage(pts,topologies[name],body.size,r['shadow']['supersample'])
 layer=Image.new('RGBA',body.size);layer.putalpha(cover.point(lambda v:round(v*r['shadow']['alpha']/255)))
 final=Image.alpha_composite(layer,body);bounds=final.getchannel('A').getbbox()
 assert bounds and min(bounds[:2])>2 and max(bounds[2:])<382,(key,bounds)
 dest=out/row['image'];assert not dest.exists();final.save(dest)
 if union is None:union=list(bounds)
 else:union=[min(union[0],bounds[0]),min(union[1],bounds[1]),max(union[2],bounds[2]),max(union[3],bounds[3])]
 rows.append({'key':key,'bounds':list(bounds),'sha256':sha(dest),'shadow_triangles':len(topologies[name])})
 if len(rows)%64==0:print('R120 finished',len(rows),flush=True)
# One shared crop across every phase/facing: pivot remains fixed, never recenter.
box=[union[0]-8,union[1]-8,union[2]+8,union[3]+8];w=box[2]-box[0];h=box[3]-box[1]
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13);boards=[]
for f in r['frames']:
 board=Image.new('RGB',(w*4,(h+22)*2+24),(58,69,52));draw=ImageDraw.Draw(board)
 draw.text((6,4),f'Approved Vanguard cheer / native camera / 1x sprite pixels / phase {f}',font=font,fill='white')
 for facing in range(8):
  im=Image.open(out/f'p{f:03d}_d{facing}.png').convert('RGBA').crop(box)
  x=(facing%4)*w;y=24+(facing//4)*(h+22)
  draw.text((x+6,y+2),f'Direction {facing}',font=font,fill='white');board.paste(im,(x,y+22),im)
 boards.append(board)
atlas=Image.new('RGB',(boards[0].width*7,boards[0].height*6))
for i,im in enumerate(boards):atlas.paste(im,(i%7*im.width,i//7*im.height))
palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE)
qs=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in boards]
dur=[round((i+1)*100/12)*10-round(i*100/12)*10 for i in range(42)];assert sum(dur)==3500
gifpath=review/'vanguard_celebration_all_eight_r120.gif';assert not gifpath.exists()
qs[0].save(gifpath,save_all=True,append_images=qs[1:],duration=dur,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
g=Image.open(gifpath);assert g.n_frames==42
for i in range(42):
 g.seek(i);assert g.info['duration']==dur[i] and ImageChops.difference(g.convert('RGB'),qs[i].convert('RGB')).getbbox() is None
for band in range(3):
 subset=boards[band*16:(band+1)*16];sheet=Image.new('RGB',(boards[0].width*2,boards[0].height*math.ceil(len(subset)/2)),(35,35,35))
 for j,im in enumerate(subset):sheet.paste(im,(j%2*im.width,j//2*im.height))
 sheet.save(review/f'all_phases_{band+1}.jpg',quality=96)
boards[19].resize((boards[19].width*2,boards[19].height*2),Image.Resampling.NEAREST).save(review/'raised_all_eight_2x.png')
receipt={'sha256':r['sha256'],'frames':42,'facings':8,'finished_count':336,'fixed_crop':box,'board_size':list(boards[0].size),'native_pixels_per_m':r['camera']['px_per_m'],'preview':str(gifpath),'preview_sha256':sha(gifpath),'preview_bytes':gifpath.stat().st_size,'loop_ms':3500,'all_gif_decoded_pixels_and_durations_exact':True,'shadow_recipe':r['shadow'],'rows':rows,'limits':'Camera-facing diagnostic only; eight-sample beauty plus canonical geometric shadow. No team mask/atlas/native assignment/install. Body pixels untouched; existing red materials preserved.'}
(HERE/'finish_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('R120 composed complete eight-facing preview',gifpath,flush=True)
