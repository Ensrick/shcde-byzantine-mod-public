"""Compare real C# packet output with the whole native Cycles reference."""
from pathlib import Path
import argparse,json,struct
import numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028'
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);a=p.parse_args()
data=W/f'transport_fields_{a.attempt}';decoded=W/f'native_csharp_{a.attempt}'
O=Path(f'C:/CodexArtReviews/byzantine-cataphract-variant-transport-20261028/attempt{a.attempt}')
def byte(v):return np.rint(v).clip(0,255).astype(np.uint8)
def average(v):return v.reshape(384,2,384,2,v.shape[2]).mean(axis=(1,3))
def encode(v):return np.where(v<=.0031308,v*12.92,1.055*np.maximum(v,0)**(1/2.4)-.055)
def backed(im):
    v=im.astype(float)/255.;alpha=v[:,:,3:4]
    return byte((v[:,:,:3]*alpha+np.array([52,55,58])/255*(1-alpha))*255)
rows=[];sheets=[]
for f in range(8):
    source=np.load(data/f'f{f}.npz');rgba=average(source['reference'].astype(float));team=average(source['reference_mask'].astype(float))[:,:,0]
    alpha=rgba[:,:,3];expected=np.zeros((384,384,4),np.uint8);expected[:,:,:3]=byte(encode(rgba[:,:,:3]/np.maximum(alpha[:,:,None],1e-20))*255);expected[:,:,3]=byte(alpha*255);expected[alpha==0]=0
    mask=byte(team/np.maximum(alpha,1e-20)*255)
    raw=(decoded/f'f{f}.cfr').read_bytes();magic,w,h,left,top=struct.unpack('<4s4i',raw[:20]);assert magic==b'CFR1' and len(raw)==20+w*h*8
    actual=np.zeros_like(expected);actual[top:top+h,left:left+w]=np.frombuffer(raw[20:20+w*h*4],np.uint8).reshape(h,w,4)
    actual_mask=np.zeros_like(expected);actual_mask[top:top+h,left:left+w]=np.frombuffer(raw[20+w*h*4:],np.uint8).reshape(h,w,4)
    diff=np.abs(actual.astype(int)-expected.astype(int));active=expected[:,:,3]>12;opaque=expected[:,:,3]>250
    display_delta=np.abs(backed(actual).astype(int)-backed(expected).astype(int));md=np.abs(actual_mask[:,:,0].astype(int)-mask.astype(int))
    fixed=opaque&(mask==0);eligible=opaque&(mask>250)
    rows.append({'facing':f,'opaque_RGB_mean':float(diff[:,:,:3][opaque].mean()),'RGB_max_active':int(diff[:,:,:3][active].max()),'alpha_max':int(diff[:,:,3].max()),'display_RGB_mean_subject':float(display_delta[active].mean()),'display_channels_over8':int((display_delta[active]>8).sum()),'mask_R_mean_subject':float(md[active].mean()),'mask_R_max':int(md.max()),'opaque_fixed_pixels':int(fixed.sum()),'opaque_fixed_mask_changed':int((actual_mask[:,:,0][fixed]!=0).sum()),'opaque_fully_team_pixels':int(eligible.sum()),'scope':'Real C# decode/sort/linear composition/half/depth quantization/downsample. Body only, zero shadow; no Unity/game test.'})
    if f%4==0:sheet=Image.new('RGB',(1152,1536),(52,55,58))
    for col,v in enumerate([backed(expected),backed(actual),np.clip(display_delta*12,0,255).astype(np.uint8)]):sheet.paste(Image.fromarray(v),(col*384,f%4*384))
    if f%4==3:
        path=O/f'whole_vs_csharp_{f//4}.jpg';sheet.save(path,quality=96);sheets.append(str(path))
(W/f'native_pixel_comparison_{a.attempt}.json').write_text(json.dumps({'status':'OFFLINE_NATIVE_PIXEL_COMPARISON_NOT_GAME_OR_FULL_VARIANT_QUALIFICATION','rows':rows,'sheets':sheets},indent=2)+'\n')
print(json.dumps(rows,indent=1))
