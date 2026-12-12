"""Local fitting diagnostic; does not change R2 outputs or source assets."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops
import numpy as np
import preview_rack_r1 as rack

HERE=Path(__file__).resolve().parent
ART=HERE/'review/rack_r3'
OUT=HERE/'_work/rack_r3';OUT.mkdir(parents=True,exist_ok=True)
rack.ART=HERE/'review/rack_r2'
PROP=Image.open(rack.ART/'lamellar_rack_native_finished.png').convert('RGBA')
BASE=Image.open(HERE/'_native/rack_r1/native_rack_clean_plate.png').convert('RGBA')
VISIBLE=Image.open(ART/'peg_visible.png').getchannel('A')
FULL=Image.open(ART/'peg_unoccluded.png').getchannel('A')
HIDDEN=ImageChops.subtract(FULL,VISIBLE)

def composed(n,shift=(0,5),occlude=True):
    floor=rack.polygon([(12,63),(25,51),(114,91),(94,105)],BASE.size)
    floor=floor.transform(BASE.size,Image.Transform.AFFINE,(1,0,-rack.BASE[0],0,1,-rack.BASE[1]))
    a=np.array(BASE);native_shadow=(a[:,:,:3].max(2)<=5)&(a[:,:,3]<220)
    a[native_shadow]=0;a[:,:,3][np.asarray(floor)>0]=0;wood=Image.fromarray(a)
    shade=rack.shadow_layer(n);shade.putalpha(ImageChops.multiply(shade.getchannel('A'),floor))
    ground=BASE.copy();ground.alpha_composite(shade);ground.alpha_composite(wood)
    far=Image.new('RGBA',BASE.size);hidden=Image.new('L',BASE.size)
    for i in range(8,min(n,16)):
        x,y=rack.CENTERS[i];x+=shift[0];y+=shift[1]
        far.alpha_composite(PROP,(x-32,y-32))
        h=Image.new('L',BASE.size);h.paste(HIDDEN,(x-32,y-32));hidden=ImageChops.lighter(hidden,h)
    if occlude:
        spine=rack.polygon([(17,7),(21,7),(112,52),(112,58),(18,13)],BASE.size)
        spine=spine.transform(BASE.size,Image.Transform.AFFINE,(1,0,-rack.BASE[0],0,1,-rack.BASE[1]))
        hidden=ImageChops.subtract(hidden,spine)
        wood.putalpha(ImageChops.multiply(wood.getchannel('A'),ImageChops.invert(hidden)))
    ground.alpha_composite(far);ground.alpha_composite(wood)
    for i in range(min(n,8)):
        x,y=rack.CENTERS[i];ground.alpha_composite(PROP,(x-32,y-32))
    return ground

def main():
    sheet=Image.new('RGB',(rack.W*4*3,(rack.H*4+40)*2),rack.BG[:3]);d=ImageDraw.Draw(sheet)
    variants=[('R2', (0,0),False),('Down 5, same wood',(0,5),False),('Down 5, support occlusion',(0,5),True),('Down 3, support occlusion',(0,3),True),('Down 7, support occlusion',(0,7),True),('Native reference',None,False)]
    for i,(label,shift,occ) in enumerate(variants):
        out=rack.original(16) if shift is None else composed(16,shift,occ)
        x=(i%3)*rack.W*4;y=(i//3)*(rack.H*4+40)
        sheet.paste(rack.panel(out),(x,y+40));d.text((x+10,y+10),label,font=rack.FONT,fill='white')
    sheet.save(OUT/'mount_options.png')
    composed(9).save(OUT/'stage9.png')
    print(OUT/'mount_options.png')

if __name__=='__main__':main()
