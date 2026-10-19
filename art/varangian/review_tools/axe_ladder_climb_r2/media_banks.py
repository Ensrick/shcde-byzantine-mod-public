"""Canonical native tile banks; reuse only byte-identical earlier captures."""
import io,math
from PIL import Image,ImageDraw
from common import M,sha

def make_banks(view,native):
    bankdir=M/'banks'/view;bankdir.mkdir(parents=True,exist_ok=True);banks=[]
    for start in range(0,145,20):
        end=min(start+20,145);sheet=Image.new('RGB',(1280,math.ceil((end-start)/4)*344),(225,228,230));d=ImageDraw.Draw(sheet)
        for i,f in enumerate(range(start,end)):
            col=i%4;row=i//4;sheet.paste(native[f],(col*320,row*344));d.text((col*320+6,row*344+324),f'{view} / native frame {f:03} / {f/30:.3f}s',fill=(15,15,15))
        q=bankdir/f'{start:03}-{end-1:03}.jpg';buffer=io.BytesIO();sheet.save(buffer,format='JPEG',quality=94,subsampling=0);data=buffer.getvalue()
        if q.exists():assert q.read_bytes()==data,'Existing bank does not match this exact native sequence'
        else:q.write_bytes(data)
        banks.append(dict(view=view,path=str(q),sha256=sha(q),frames=[start,end-1],native_tile_pixels=320))
    return banks
