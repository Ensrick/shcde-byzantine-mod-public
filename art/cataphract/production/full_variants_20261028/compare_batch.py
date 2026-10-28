"""Compare actual C# composed bytes to whole native mixed-look reference pixels."""
from pathlib import Path
import argparse,json,struct
import numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3]
p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--review');a=p.parse_args();D=Path(a.input);rows=[];panels=[]
def encode(v):return np.rint(np.clip(np.where(v<=.0031308,v*12.92,1.055*np.maximum(v,0)**(1/2.4)-.055),0,1)*255).astype(np.uint8)
def display(rgba):
    rgba=rgba.astype(float)/255.;return np.rint(np.clip(rgba[:,:,:3]*rgba[:,:,3:]+.14*(1-rgba[:,:,3:]),0,1)*255)
for face in range(8):
    source=np.load(D/f'f{face}_reference.npz');v=source['rgba'].astype(np.float32);origin=source['origin'];team=source['team'].astype(np.float32)
    full=np.zeros((768,768,4),np.float32);field=np.zeros((768,768),np.float32);x,y=origin;full[y:y+v.shape[0],x:x+v.shape[1]]=v;field[y:y+v.shape[0],x:x+v.shape[1]]=team
    native=full.reshape(384,2,384,2,4).mean((1,3));team=field.reshape(384,2,384,2).mean((1,3));alpha=native[:,:,3]
    straight=np.divide(native[:,:,:3],alpha[:,:,None],out=np.zeros_like(native[:,:,:3]),where=alpha[:,:,None]>0);expected=np.dstack([encode(straight),np.rint(alpha*255).astype(np.uint8)])
    data=(D/'csharp'/f'f{face}.cfr').read_bytes();magic,w,h,l,t=struct.unpack('<4s4i',data[:20]);assert magic==b'CFR1' and len(data)==20+w*h*8
    actual=np.zeros_like(expected);mask=np.zeros_like(expected);actual[t:t+h,l:l+w]=np.frombuffer(data[20:20+w*h*4],np.uint8).reshape(h,w,4);mask[t:t+h,l:l+w]=np.frombuffer(data[20+w*h*4:],np.uint8).reshape(h,w,4)
    covered=alpha>.05;opaque=alpha>.99;delta=np.abs(actual.astype(float)-expected.astype(float));mask_expected=np.rint(np.divide(team,alpha,out=np.zeros_like(team),where=alpha>0)*255).clip(0,255);md=np.abs(mask[:,:,0].astype(float)-mask_expected)
    row={'facing':face,'opaque_RGB_mean_255':float(delta[:,:,:3][opaque].mean()),'covered_RGB_mean_255':float(delta[:,:,:3][covered].mean()),'max_RGB_255':int(delta[:,:,:3][covered].max()),'alpha_max_255':int(delta[:,:,3].max()),'opaque_mask_mean_255':float(md[opaque].mean()),'mask_max_255':int(md[covered].max())};rows.append(row)
    if a.review:
        panel=Image.new('RGB',(384*3,414),(32,33,36));ImageDraw.Draw(panel).text((8,5),f'Facing {face}: whole native / actual C# mixed components / difference x8',fill='white')
        for i,im in enumerate([display(expected),display(actual),np.minimum(255,np.abs(display(actual)-display(expected))*8)]):panel.paste(Image.fromarray(im.astype(np.uint8)),(i*384,30))
        panels.append(panel)
        expected_tint=expected.copy();actual_tint=actual.copy()
        for image,eligibility in [(expected_tint,mask_expected/255.),(actual_tint,mask[:,:,0]/255.)]:
            image[:,:,:3]=np.rint(image[:,:,:3]*(1-eligibility[:,:,None]+eligibility[:,:,None]*np.array([1.,.90,.18]))).clip(0,255).astype(np.uint8)
        O=Path(a.review);O.mkdir(parents=True,exist_ok=True)
        mask_panel=Image.new('RGB',(384*3,414),(32,33,36));ImageDraw.Draw(mask_panel).text((8,5),f'Facing {face}: whole native / C# parts; yellow team diagnostic / team-field difference',fill='white')
        for i,im in enumerate([display(expected_tint),display(actual_tint),np.repeat(md[:,:,None],3,axis=2)]):mask_panel.paste(Image.fromarray(im.astype(np.uint8)),(i*384,30))
        mask_panel.save(O/f'mask_{face}.jpg',quality=94)
if a.review:
    O=Path(a.review);O.mkdir(parents=True,exist_ok=True)
    for start in [0,4]:
        sheet=Image.new('RGB',(1152,414*4),(32,33,36))
        for k,panel in enumerate(panels[start:start+4]):sheet.paste(panel,(0,414*k))
        sheet.save(O/f'cross_look_{start//4}.jpg',quality=94)
(D/'mixed_pixel_comparison.json').write_text(json.dumps({'status':'OFFLINE_NATIVE_COMPARISON_ONLY','rows':rows,'scope':'One pose,all8 facings,lamellar/fire-gilded/White horse/triangular gold heraldry on Yellow; no shadows in this decoder comparison. Not Unity/game/performance coverage.'},indent=2)+'\n')
print(json.dumps(rows,indent=2))
