"""Bounded review sheets from actual linked C# compositor pixels; no scene edits."""
from pathlib import Path
import argparse,hashlib,json,os,struct,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont

H=Path(__file__).resolve().parent;R=H.parents[3]
p=argparse.ArgumentParser();p.add_argument('--dll',required=True);p.add_argument('--action',required=True);p.add_argument('--out',required=True);a=p.parse_args()
O=Path(a.out).resolve();review_root=Path('C:/CodexArtReviews').resolve()
assert O.is_relative_to(review_root) and O!=review_root,'Use an owned disposable review directory'
assert not O.exists(),'Preserve existing review evidence; choose a fresh owned directory'
O.mkdir(parents=True)
palette=np.array(next(v['rgb'] for v in json.loads((R/'art/sentinel/review/team_depth_r65/native_palette.json').read_text(encoding='utf8'))['colours'] if v['index']==1))
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',MSBUILDDISABLENODEREUSE='1')
error=(O/'compositor.log').open('wb')
child=subprocess.Popen(['dotnet',str(Path(a.dll).resolve()),str(Path(a.action).resolve())],cwd=R,env=env,stdout=subprocess.PIPE,stderr=error,creationflags=subprocess.CREATE_NO_WINDOW)
def read(count):
    parts=[];remaining=count
    while remaining:
        block=child.stdout.read(remaining)
        if not block:raise RuntimeError('Incomplete compositor stream; preserve compositor.log')
        parts.append(block);remaining-=len(block)
    return b''.join(parts)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14)
sheet_rows=8;pages={};outputs=[]
names=[f'{style} / {shape}' for style in ['lamellar','scale'] for shape in ['teardrop','round','triangle']]
def publish(look,page):
    canvas=pages.pop(look);name=f'{look:02d}_{page:02d}.jpg';canvas.save(O/name,quality=93)
    outputs.append({'file':name,'sha256':hashlib.sha256((O/name).read_bytes()).hexdigest(),'bytes':(O/name).stat().st_size})
try:
    magic,phases,count,looks,width,height,ground=struct.unpack('<4s6i',read(28));assert magic==b'CAR1' and looks==6 and width==height and width in (384,512)
    crop=(80,30,310,330) if width==384 else (24,48,488,448)
    tile_w,tile_h=crop[2]-crop[0],crop[3]-crop[1]+28
    for sample in range(count):
        page=sample//sheet_rows;row=sample%sheet_rows
        if row==0:
            for look in range(looks):
                pages[look]=Image.new('RGB',(tile_w*8,tile_h*min(sheet_rows,count-sample)+32),(44,46,50))
                ImageDraw.Draw(pages[look]).text((8,6),f'{Path(a.action).name} | {names[look]} | steel / Black horse / Red | native-size C# output',font=font,fill='white')
        for face in range(8):
            for look in range(looks):
                phase,actual_face,actual_look,w,h,x,y=struct.unpack('<7i',read(28));assert actual_face==face and actual_look==look and 0<w<=width and 0<h<=height and 0<=x<=width-w and 0<=y<=height-h
                rgba=np.frombuffer(read(w*h*4),np.uint8).reshape(h,w,4).copy();mask=np.frombuffer(read(w*h*4),np.uint8).reshape(h,w,4)
                assert np.array_equal(rgba[:,:,3],mask[:,:,3]),'Native mask alpha drift'
                eligibility=mask[:,:,0:1]/255.;rgba[:,:,:3]=np.rint(rgba[:,:,:3]*(1-eligibility+eligibility*palette)).clip(0,255).astype(np.uint8)
                image=Image.new('RGBA',(width,height),(44,46,50,255));image.alpha_composite(Image.fromarray(rgba),(x,y));image=image.crop(crop).convert('RGB')
                tile_x=face*tile_w;tile_y=32+row*tile_h
                pages[look].paste(image,(tile_x,tile_y+26));ImageDraw.Draw(pages[look]).text((tile_x+4,tile_y+4),f'phase {phase} / face {face}',font=font,fill='white')
        if row==sheet_rows-1 or sample==count-1:
            for look in range(looks):publish(look,page)
    assert not child.stdout.read(1),'Unexpected compositor tail'
    assert child.wait(timeout=30)==0,'Compositor failed; preserve log'
    (O/'sheets.json').write_text(json.dumps({'action':str(Path(a.action).resolve()),'phases':phases,'sample_phases':count,'facings':8,'appearance_cases':6,'sheets':outputs,'limits':'Finite temporal sampling across complete action, one steel finish/horse/team. No rendered source alteration or game acceptance.'},indent=2)+'\n',encoding='utf8')
    print(f'{len(outputs)} sheets; {count} source phases x8 facings x6 style/shield-envelope looks; no full-frame tree retained.')
finally:
    if child.poll() is None:child.terminate();child.wait(timeout=30)
    error.close()
