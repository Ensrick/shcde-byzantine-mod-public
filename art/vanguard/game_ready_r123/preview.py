"""Review actual finished pixels, masks, eight directions, and old/new appearance."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

def tint(im,mask,colour):
    a=np.array(im.convert('RGBA'));r=np.array(mask.convert('RGBA'))[:,:,0:1]/255
    a[:,:,:3]=np.rint(a[:,:,:3]*((1-r)+r*np.array(colour)/255)).astype(np.uint8)
    return Image.fromarray(a)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args()
    plan=json.loads(a.plan.read_text());root=Path(plan['output']);out=root/'review';out.mkdir(exist_ok=True)
    groups=[]
    for g in plan['groups']:
        d=root/'frames'/g['name'];meta=d/'frames.json'
        if not meta.exists():continue
        m=json.loads(meta.read_text());bounds=[f['finished_bounds'] for f in m['frames']]
        box=(min(b[0] for b in bounds)-4,min(b[1] for b in bounds)-4,max(b[2] for b in bounds)+4,max(b[3] for b in bounds)+4)
        frames=[]
        for phase in range(32):
            sheet=Image.new('RGB',((box[2]-box[0])*3,(box[3]-box[1])+20),(122,104,74));draw=ImageDraw.Draw(sheet)
            for n,facing in enumerate([2,3,5]):
                f=next(f for f in m['frames'] if f['phase']==phase and f['facing']==facing)
                im=tint(Image.open(d/f['image']),Image.open(d/f['mask']),(230,45,35)).crop(box)
                bg=Image.new('RGBA',im.size,(122,104,74,255));bg.alpha_composite(im)
                sheet.paste(bg.convert('RGB'),(n*im.width,20));draw.text((n*im.width+2,2),g['name']+' '+str(facing),fill='white')
            frames.append(sheet.resize((sheet.width*2,sheet.height*2),Image.Resampling.NEAREST))
        duration=203 if g['kind']=='idle' else (42 if g['name'].startswith('walk') else 21)
        frames[0].save(out/(g['name']+'.gif'),save_all=True,append_images=frames[1:],duration=duration,loop=0,disposal=2)
        cell_w=max(130,box[2]-box[0]+8);cell_h=max(150,box[3]-box[1]+24)
        sheet=Image.new('RGB',(8*cell_w,4*cell_h+22),(42,39,35));draw=ImageDraw.Draw(sheet)
        draw.text((5,5),g['name']+' - exact game pixels, approximate team palette',fill='white')
        for y,(label,colour) in enumerate([('Red',(230,45,35)),('Blue',(45,85,220)),('Green',(60,170,60)),('Yellow',(235,200,40))]):
            for facing in range(8):
                f=next(f for f in m['frames'] if f['phase']==0 and f['facing']==facing)
                im=tint(Image.open(d/f['image']),Image.open(d/f['mask']),colour);im=im.crop(im.getchannel('A').getbbox())
                assert im.width<cell_w and im.height<cell_h-18
                bg=Image.new('RGBA',im.size,(122,104,74,255));bg.alpha_composite(im)
                sheet.paste(bg.convert('RGB'),(facing*cell_w+2,22+y*cell_h+18));draw.text((facing*cell_w+2,22+y*cell_h),label+' '+str(facing),fill='white')
        sheet.save(out/(g['name']+'_teams.png'));groups.append(g['name'])
    (out/'review_inventory.json').write_text(json.dumps({'groups':groups,'limits':'Exact final sprite pixels, approximate team palette. Agent must open/inspect these images; generation is not a visual verdict.'},indent=2)+'\n')
    print('Previewed',groups,flush=True)

if __name__=='__main__':main()
