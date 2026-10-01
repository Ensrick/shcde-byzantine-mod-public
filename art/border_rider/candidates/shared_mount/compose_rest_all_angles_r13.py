"""Eight-angle GIF review, preserving the carrier table and actual renders."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'/'rest_all_angles_r13'
REPO=ROOT.parents[3]
BG=(54,57,62,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)

def main():
    report=json.loads((ROOT/'manifest.json').read_text())
    for rel,sha in {**report['source_sha256'],**report['additional_current_run_helper_sha256']}.items():
        assert hashlib.sha256((REPO/rel).read_bytes()).hexdigest()==sha,rel
    views=report['views'];phases=report['phases_rendered'];table=report['idle_table']
    images={};sheets={};minimum_margin=448;render_count=0
    for phase in phases:
        grid=Image.new('RGB',(1024,568),BG[:3])
        for i,view in enumerate(views):
            tile=Image.new('RGBA',(448,484),BG)
            raw=Image.open(ROOT/'frames'/view/f'{phase:02d}.png').convert('RGBA')
            box=raw.getchannel('A').point(lambda p:255 if p>16 else 0).getbbox()
            assert box is not None,(view,phase)
            minimum_margin=min(minimum_margin,box[0],box[1],448-box[2],448-box[3]);render_count+=1
            tile.alpha_composite(raw)
            ImageDraw.Draw(tile).text((12,451),view.replace('_',' ').title(),fill='white',font=FONT)
            images[view,phase]=tile.convert('RGB')
            small=tile.crop((0,0,448,448)).resize((256,256),Image.Resampling.LANCZOS)
            x,y=(i%4)*256,(i//4)*284
            grid.paste(small,(x,y));ImageDraw.Draw(grid).text((x+10,y+260),view.replace('_',' ').title(),fill='white',font=SMALL)
        sheets[phase]=grid
    def save_gif(frames,path):
        # Fixed palette across the loop avoids per-frame palette flashing.
        sampler=Image.new('RGB',(frames[0].width,frames[0].height*4))
        for i,p in enumerate((0,len(frames)//3,2*len(frames)//3,len(frames)-1)):
            sampler.paste(frames[p],(0,i*frames[0].height))
        palette=sampler.quantize(colors=128)
        quant=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
        quant[0].save(path,save_all=True,append_images=quant[1:],duration=report['entry_duration_ms'],loop=0,optimize=True,disposal=1)
        with Image.open(path) as gif:
            duration=0
            for n in range(gif.n_frames):gif.seek(n);duration+=gif.info.get('duration',0)
        assert duration==report['duration_ms'],(path,duration)
        return {'duration_ms':duration,'bytes':path.stat().st_size,'resolution':list(frames[0].size)}
    outputs={}
    for view in views:outputs[view]=save_gif([images[view,p] for p in table],ROOT/f'{view}.gif')
    outputs['all_angles']=save_gif([sheets[p] for p in table],ROOT/'all_angles.gif')
    if outputs['all_angles']['bytes']>5_000_000:
        for width in (896,768,640):
            size=(width,round(568*width/1024))
            outputs['all_angles']=save_gif([sheets[p].resize(size,Image.Resampling.LANCZOS) for p in table],ROOT/'all_angles.gif')
            if outputs['all_angles']['bytes']<=5_000_000:break
    sheets[1].save(ROOT/'all_angles_still.jpg',quality=95)
    # Inspect beginning, the middle of the fidget and recovery from all angles.
    for phase in (1,8,16,24):sheets[phase].save(ROOT/f'phase_{phase:02d}.jpg',quality=95)
    hashes={rel:hashlib.sha256((ROOT/rel).read_bytes()).hexdigest() for rel in report['rendered_files']}
    assert minimum_margin>0,minimum_margin
    (ROOT/'package_check.json').write_text(json.dumps({'animations':outputs,'rendered_file_sha256':hashes,
        'render_count':render_count,'minimum_alpha_margin_px':minimum_margin},indent=2))
    print('R13 review:',outputs)

if __name__=='__main__':main()
