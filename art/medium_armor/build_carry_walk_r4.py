"""Extend approved carry R3 over the native 16 primary/intermediate walking poses.

The worker is native 2D art: track its upper-body translation, remove the shield,
restore original forearm pixels, and composite the approved eight-direction prop.
No new human pose, model, animation timing, or game files are authored here.
"""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from preview_carry_r2 import body,RECORDS,background,NAMES
from preview_carry_r3 import CENTERS,LIMITS

HERE=Path(__file__).resolve().parent
OUT=HERE/'_native/carry_walk_r4';OUT.mkdir(parents=True,exist_ok=True)
ART=HERE/'review/carry_r3';BASE=HERE/'_native/carry_r3'
W,H=110,146
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def translated(im,dx,dy):
 out=Image.new(im.mode,im.size);out.paste(im,(dx,dy));return out

def native_mask(slot,alt):
 name=f'body_armourer-{slot}'+('x' if alt else '')
 rec=RECORDS[name];im=Image.open(HERE/'_native/carry_masks'/(name+'_m.png')).convert('RGBA')
 out=Image.new('RGBA',(W,H));out.paste(im,(round(46-rec['pivot']['x']*rec['rect']['width']),round(112-(1-rec['pivot']['y'])*rec['rect']['height'])))
 return out

def track(reference,target):
 a=np.asarray(reference).astype(float);b=np.asarray(target).astype(float)
 weights=(a[:,:,3]>180).astype(float);weights[:35]=0;weights[85:]=0
 weights[:,12:82]*=1
 scores=[]
 for dy in range(-5,6):
  for dx in range(-5,6):
   shifted=np.asarray(translated(target,-dx,-dy)).astype(float)
   score=np.sum(np.abs(a-shifted).mean(axis=2)*weights)/max(1,weights.sum())
   scores.append((score,dx,dy))
 return min(scores)

def main():
 atlas=Image.new('RGBA',(W*16,H*16));masks=Image.new('RGBA',atlas.size)
 records=[];cycles=[[] for _ in range(8)]
 references={f:body(128+f) for f in range(8)}
 for phase in range(16):
  for alt in [False,True]:
   for facing in range(8):
    slot=128+phase*8+facing;native=body(slot,alt);empty=body(phase*8+facing,alt)
    score,dx,dy=track(references[facing],native)
    remove=translated(Image.open(BASE/f'shield_remove_f{facing}_phase0.png').convert('L'),dx,dy)
    foreground=translated(Image.open(BASE/f'arm_keep_f{facing}_phase0.png').convert('L'),dx,dy)
    arr=np.asarray(native)
    blue=(arr[:,:,2].astype(float)>arr[:,:,0]*1.25)&(arr[:,:,2].astype(float)>arr[:,:,1]*1.03)&(arr[:,:,2]>35)&(arr[:,:,3]>25)
    blue[:40+dy]=False;blue[93+dy:]=False
    # Cover moving blue edges without widening deletion over the hands.
    extra=Image.fromarray(blue.astype('uint8')*255).filter(ImageFilter.MaxFilter(3))
    remove=ImageChops.lighter(remove,extra)
    keep=np.array(foreground);keep[blue]=0
    if facing in [3,4,5,6]:
     warm=(arr[:,:,0].astype(float)>arr[:,:,2]*1.12)&(arr[:,:,0].astype(float)>=arr[:,:,1]*.96)
     cutoff={3:55,4:60,5:64,6:61}[facing]+dy
     keep[cutoff:][~warm[cutoff:]]=0
    foreground=Image.fromarray(keep)
    clean=native.copy();clean.paste((0,0,0,0),(0,0,W,H),remove)
    if facing in LIMITS:
     region=Image.new('L',(W,H));ImageDraw.Draw(region).polygon([(x+dx,y+dy) for x,y in LIMITS[facing]],fill=255)
     # The shield hides the moving upper thighs too. Restore the same-phase
     # empty-worker clean plate below the torso; a fixed waist cutoff left
     # rectangular gaps as the shield and legs moved through the cycle.
     ImageDraw.Draw(region).rectangle((0,80+dy,W,H),fill=255)
     clean.paste(empty,(0,0),ImageChops.multiply(remove,region))
    # Retain the coherent native carry shadow. Pasting a second walking
    # silhouette into only the old shadow's pixels produced jagged holes.
    prop=Image.open(ART/f'carry_f{facing}_native.png').convert('RGBA')
    cx,cy=CENTERS[facing];layer=Image.new('RGBA',(W,H));layer.alpha_composite(prop,(cx+dx-32,cy+dy-32))
    if facing in [0,1,2,7]:result=layer.copy();result.alpha_composite(clean)
    else:result=clean.copy();result.alpha_composite(layer)
    arm=Image.new('RGBA',(W,H));arm.paste(native,(0,0),foreground);result.alpha_composite(arm)
    mask=np.array(native_mask(slot,alt));a=np.asarray(result)[:,:,3]
    original_mask=mask.copy();native_alpha=arr[:,:,3]
    # Native G is the foot-clipping ramp; fit it in the shared pivot canvas.
    yy,xx=np.where((native_alpha>220)&(mask[:,:,1]>0))
    slope,intercept=np.polyfit(yy,mask[yy,xx,1],1) if len(yy)>10 else (2.,0.)
    g=np.clip(np.rint(np.arange(H)*slope+intercept),0,255).astype('uint8')
    replacement=np.asarray(remove)>0
    if facing not in [0,1,2,7]:replacement|=np.asarray(layer)[:,:,3]>0
    else:replacement|=(np.asarray(layer)[:,:,3]>0)&(np.asarray(clean)[:,:,3]<200)
    mask[:,:,0][replacement]=0;mask[:,:,1][replacement]=np.broadcast_to(g[:,None],(H,W))[replacement]
    arm_pixels=np.asarray(foreground)>0;mask[arm_pixels]=original_mask[arm_pixels]
    mask[:,:,3]=a;mask[a==0]=0
    key=f'{slot}'+('x' if alt else '')
    result.save(OUT/f'{key}.png');Image.fromarray(mask).save(OUT/f'{key}_m.png')
    index=(phase*2+int(alt))*8+facing;x=index%16*W;y=index//16*H
    atlas.paste(result,(x,y));masks.paste(Image.fromarray(mask),(x,y))
    assert not a[0,:].any() and not a[-1,:].any() and not a[:,0].any() and not a[:,-1].any()
    records.append({'slot':slot,'alternate':alt,'atlas_index':index,'translation':[dx,dy],'matching_error':round(score,3),'sha256':sha(OUT/f'{key}.png'),'alpha_bounds':result.getbbox()})
    cycles[facing].append(result)
 atlas.save(OUT/'carry.png');masks.save(OUT/'carry_m.png')
 font=ImageDraw.ImageDraw(Image.new('RGB',(1,1)))
 for f,frames in enumerate(cycles):
  views=[background(im.crop((0,18,W,138)),3) for im in frames]
  palette=views[0].quantize(colors=256)
  indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in views]
  indexed[0].save(OUT/f'walk_f{f}.gif',save_all=True,append_images=indexed[1:],duration=50,loop=0,disposal=2,optimize=False)
 sheet=Image.new('RGB',(W*3*4,120*3*2),(77,76,70))
 for f in range(8):sheet.paste(background(cycles[f][8].crop((0,18,W,138)),3),((f%4)*W*3,(f//4)*120*3))
 sheet.save(OUT/'all_directions.png')
 for page in range(4):
  contact=Image.new('RGB',(77*2*8,94*2*8),(77,76,70))
  for f in range(8):
   for col in range(8):
    contact.paste(background(cycles[f][page*8+col].crop((8,24,85,118)),2),(col*154,f*188))
  contact.save(OUT/f'review_all_frames_{page}.png')
 (HERE/'carry_walk_r4_receipt.json').write_text(json.dumps({'status':'Full native walk composite candidate; not installed; visual review pending','frames':records,'frame_count':256,'native_loop_ms':1600,'canvas':[W,H],'pivot_pixels_top':[46,112],'ppu':64,'atlas_size':list(atlas.size),'source_prop_revision':'approved carry R3','source_native_pose_edited':False,'team_mask':'Original worker channels preserved outside replacement; steel team weight zero; native G ramp extended','shadow':'Old low-alpha ground shadow replaced with same-phase empty-worker shadow; opaque feet retained','limitations':'2D pose-aware composition, not a geometric arm collision proof'},indent=2))
 print('256 native walk frames and masks assembled; eight 32-frame GIFs ready for inspection.')

if __name__=='__main__':main()
