"""Compare peg-layer options against the rejected mounting without changing it."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
import numpy as np
import preview_rack_r1 as rack
import preview_rack_r3 as r3

HERE=Path(__file__).resolve().parent;ART=HERE/'review/rack_r4'
OUT=HERE/'_work/rack_r4';OUT.mkdir(parents=True,exist_ok=True)
base,prop,_=r3.load_inputs()

def composed(count,dy=0,mode='depth',show_near=True):
    floor=rack.polygon([(12,63),(25,51),(114,91),(94,105)],base.size)
    floor=floor.transform(base.size,Image.Transform.AFFINE,(1,0,-rack.BASE[0],0,1,-rack.BASE[1]))
    a=np.array(base);native_shadow=(a[:,:,:3].max(2)<=5)&(a[:,:,3]<220)
    a[native_shadow]=0;a[:,:,3][np.asarray(floor)>0]=0;wood=Image.fromarray(a)
    shade=rack.shadow_layer(count);shade.putalpha(ImageChops.multiply(shade.getchannel('A'),floor))
    ground=base.copy();ground.alpha_composite(shade);ground.alpha_composite(wood)
    far=Image.new('RGBA',base.size);hidden=Image.new('L',base.size)
    name={0:'calibrated',-2:'raised_2px',-4:'raised_4px'}[dy]
    full=Image.open(ART/f'{name}_full.png').getchannel('A')
    visible=Image.open(ART/f'{name}_visible.png').getchannel('A')
    delta=ImageChops.subtract(full,visible)
    for i in range(8,count):
        x,y=rack.CENTERS[i];y+=dy
        far.alpha_composite(prop,(x-32,y-32))
        h=Image.new('L',base.size)
        h.paste(delta if mode=='depth' else prop.getchannel('A'),(x-32,y-32))
        hidden=ImageChops.lighter(hidden,h)
    spine=rack.polygon([(17,7),(21,7),(112,52),(112,58),(18,13)],base.size)
    spine=spine.transform(base.size,Image.Transform.AFFINE,(1,0,-rack.BASE[0],0,1,-rack.BASE[1]))
    hidden=ImageChops.subtract(hidden,spine)
    wood.putalpha(ImageChops.multiply(wood.getchannel('A'),ImageChops.invert(hidden)))
    ground.alpha_composite(far);ground.alpha_composite(wood)
    if show_near:
        for i in range(min(count,8)):
            x,y=rack.CENTERS[i];ground.alpha_composite(prop,(x-32,y-32))
    return ground

def main():
    sheet=Image.new('RGB',(rack.W*4*3,(rack.H*4+40)*2),rack.BG[:3]);d=ImageDraw.Draw(sheet)
    for i,(dy,mode) in enumerate([(0,'depth'),(-2,'depth'),(-4,'depth'),(0,'silhouette'),(-2,'silhouette'),(-4,'silhouette')]):
        im=composed(16,dy,mode,False)
        x=(i%3)*rack.W*4;y=(i//3)*(rack.H*4+40)
        sheet.paste(rack.panel(im),(x,y+40));d.text((x+10,y+10),f'R2 delta y={dy} / {mode}',font=rack.FONT,fill='white')
    sheet.save(OUT/'mount_options.png')
    # Readable model-mask proof, same 64px camera as approved prop.
    proof=Image.new('RGB',(64*8*3,64*8+40),rack.BG[:3]);d=ImageDraw.Draw(proof)
    for i,name in enumerate(['calibrated','raised_2px','raised_4px']):
        im=prop.copy();rod=Image.open(ART/f'{name}_visible.png').convert('RGBA')
        colored=Image.new('RGBA',rod.size,(220,150,55,0));colored.putalpha(rod.getchannel('A'));im.alpha_composite(colored)
        proof.paste(rack.panel(im,8),(i*512,40));d.text((i*512+10,10),name,font=rack.FONT,fill='white')
    proof.save(OUT/'visible_support_proof.png')
    print(OUT)

if __name__=='__main__':main()
