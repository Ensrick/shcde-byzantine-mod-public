"""Review shield facings and eight native team colors from the final atlas."""
import csv,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    atlas=ROOT/'atlas/Sentinel/body_archer';manifest=json.loads((atlas/'manifest.json').read_text())
    rows={int(r['slot']):r for r in csv.DictReader((atlas/'frames.tsv').open(),delimiter='\t') if r['alt']=='0'}
    palette=[r for r in json.loads((HERE.parent/'review/team_palette_r64/native_palette.json').read_text())['colours'] if 1<=r['index']<=8]
    patterns=('Chi Rho','Flower','Crescent/star','Tetragrammatic cross','Cross/disks','Star','Diamonds')
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14);checked=[]
    def crop(slot,rgb):
        row=rows[slot];page=manifest['pages'][int(row['page'])]
        box=(int(row['x']),int(page['height'])-int(row['y'])-int(row['h']),int(row['x'])+int(row['w']),int(page['height'])-int(row['y']))
        with Image.open(atlas/page['name']) as im:c=np.array(im.crop(box).convert('RGBA'))
        with Image.open(atlas/page['mask']) as im:m=np.array(im.crop(box).convert('RGBA'))
        assert np.array_equal(c[:,:,3],m[:,:,3]);a=m[:,:,:1]/255
        c[:,:,:3]=np.rint(c[:,:,:3]*((1-a)+a*np.array(rgb))).clip(0,255).astype(np.uint8)
        checked.append(slot);return Image.fromarray(c)
    files=[]
    for mode in ('teams','facings'):
        canvas=Image.new('RGB',(156*8,178*7),(42,45,48));draw=ImageDraw.Draw(canvas)
        for bank,name in enumerate(patterns):
            for col in range(8):
                color=palette[col] if mode=='teams' else next(c for c in palette if c['index']==1)
                slot=43008+bank*8192+(6 if mode=='teams' else col)
                image=crop(slot,color['rgb']);x=col*156+(156-image.width)//2;y=bank*178+45
                canvas.paste(image,(x,y),image)
                label=color.get('name',str(color['index'])) if mode=='teams' else 'direction '+str(col)
                draw.text((col*156+4,bank*178+3),name,font=font,fill='white')
                draw.text((col*156+4,bank*178+22),label,font=font,fill='white')
        file=ROOT/('atlas_'+mode+'.jpg');canvas.save(file,quality=98)
        files.append({'file':file.name,'sha256':sha(file),'mode':mode,'sprites':56})
    report={'files':files,'atlas_manifest_sha256':sha(atlas/'manifest.json'),'slots_sampled':sorted(set(checked)),
        'patterns':7,'team_colors':8,'facings':8,'scale':'unaltered atlas texels; runtime ppu retains0.85 size','author_acceptance':'pending'}
    (ROOT/'gallery_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Final-atlas galleries generated')
if __name__=='__main__':main()
