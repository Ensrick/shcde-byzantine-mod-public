"""Clean vector spear artwork and read-only native comparisons; no installation."""
from pathlib import Path
import argparse, hashlib, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

STATES = ('normal', 'hover', 'active', 'disabled')
SCALE = 8
SIZE = (60, 70)

def shape_points():
    points = [(3, 3), (56, 3), (56, 41)]
    for start, control, end in [((56, 41), (51, 55), (30, 66)), ((30, 66), (9, 55), (3, 41))]:
        for i in range(1, 49):
            t = i / 48
            points.append(tuple((1-t)**2*start[j]+2*(1-t)*t*control[j]+t*t*end[j] for j in range(2)))
    return points

def polygon(points):
    im = Image.new('L', (60*SCALE, 70*SCALE)); ImageDraw.Draw(im).polygon([(round(x*SCALE), round(y*SCALE)) for x,y in points], fill=255)
    return im

def line(im, points, color, width):
    ImageDraw.Draw(im).line([(round(x*SCALE), round(y*SCALE)) for x,y in points], fill=color, width=round(width*SCALE), joint='curve')

def spear_layer():
    """One continuous shaft and leaf-shaped head, with no photo-mask pixels."""
    im = Image.new('RGBA', (60*SCALE,70*SCALE))
    line(im, [(12,47),(39,23)], (87,61,25,180), 3.3)
    line(im, [(12,46),(39,22)], (151,119,58,255), 2.7)
    line(im, [(11.7,45.5),(38.7,21.5)], (225,206,142,255), .9)
    # Compact spearhead points well inside the top/right shield border.
    points = [(48,12),(42,23),(36,28),(35,24),(40,18)]
    draw = ImageDraw.Draw(im); draw.polygon([(round(x*SCALE),round(y*SCALE)) for x,y in points], fill=(214,195,126,255))
    draw.polygon([(48*SCALE,12*SCALE),(40*SCALE,22*SCALE),(36*SCALE,28*SCALE),(35*SCALE,24*SCALE),(40*SCALE,18*SCALE)], fill=(234,220,161,255))
    line(im,[(47.7,12.3),(38,24.5)],(163,139,75,255), .65)
    return im

def render_states():
    mask = polygon(shape_points()); mask_array = np.asarray(mask).astype(float)/255
    h,w=70*SCALE,60*SCALE; yy,xx=np.mgrid[:h,:w]; y=yy/SCALE; x=xx/SCALE
    # Broad restrained boards, not the sharp photograph grain from the failed icon.
    light=.95-.008*y + .045*np.sin(y*.48) + .012*np.sin(x*.18+y*.30)
    palette={'normal':(110,76,42),'hover':(106,53,58),'active':(153,25,36),'disabled':(68,62,55)}
    out={}; spear=spear_layer()
    for state in STATES:
        rgb=np.clip(np.array(palette[state])[None,None,:]*light[:,:,None],0,255).astype('uint8')
        body=Image.fromarray(np.dstack([rgb,np.asarray(mask)]),'RGBA')
        # Native outlines are a soft translucent halo around a thin lit edge.
        border=Image.new('RGBA',body.size)
        closed=shape_points()+[shape_points()[0]]
        if state in ('hover','active'):
            halo_alpha=Image.new('L',body.size); line(halo_alpha,closed,100 if state=='hover' else 120,3.2)
            halo_alpha=halo_alpha.filter(ImageFilter.GaussianBlur(.6*SCALE))
            halo=Image.new('RGBA',body.size,(228,217,182,0));halo.putalpha(halo_alpha);border.alpha_composite(halo)
            line(border,closed,(228,217,182,175 if state=='hover' else 205),1.1)
            line(body,[(4,4),(55,4)],(141,86,82,220) if state=='active' else (139,99,97,220),.8)
        else:
            line(body,closed,(51,32,17,230) if state=='normal' else (36,33,29,210),1.2)
            line(body,[(4,4),(55,4)],(137,104,67,190) if state=='normal' else (78,72,63,150),.9)
        shadow=Image.new('RGBA',body.size); shadow_alpha=mask.filter(ImageFilter.GaussianBlur(1*SCALE)); shadow.putalpha(shadow_alpha.point(lambda v:round(v*.55)))
        shifted=Image.new('RGBA',body.size)
        if state in ('normal','disabled'):shifted.alpha_composite(shadow,(SCALE,2*SCALE))
        shifted.alpha_composite(body); shifted.alpha_composite(border)
        weapon=spear.copy()
        shifted.alpha_composite(weapon)
        if state=='disabled':
            a=np.array(shifted);a[:,:,3]=(a[:,:,3].astype(float)*.70).astype('uint8');shifted=Image.fromarray(a)
        final=shifted.resize(SIZE,Image.Resampling.LANCZOS)
        a=np.array(final);a[a[:,:,3]==0]=0;final=Image.fromarray(a)
        out[state]=final
    return out, mask, spear

def native_sprites(folder):
    manifest=json.loads((folder/'manifest.json').read_text())
    result={}
    for r in manifest:
        # Actual native atlas stores premultiplied RGB and its Unity texture is
        # forwarded directly. PNGs use straight RGB and the game premultiplies
        # them in LoadImageFile. Undo native PMA for Pillow's straight-alpha
        # compositor; otherwise the reference halo is darkened a second time.
        a=np.array(Image.open(folder/r['file']).convert('RGBA'));alpha=a[:,:,3].astype(float)
        scale=np.divide(255,alpha,out=np.zeros_like(alpha),where=alpha>0)
        a[:,:,:3]=np.clip(np.rint(a[:,:,:3].astype(float)*scale[:,:,None]),0,255).astype('uint8')
        result[(r['tab'],r['state'])]=Image.fromarray(a)
    return result

def comparison(native, installed, proposed, out):
    columns=['Crusader','Arab','Bedouin','Installed / rejected','Proposed clean spear']
    images=[{s:native[(tab,s)] for s in STATES} for tab in ('crusader','arab','bedouin')]+[installed,proposed]
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
    sheet=Image.new('RGB',(1020,790),(35,31,27));d=ImageDraw.Draw(sheet)
    d.text((16,8),'Icon artwork comparison — 4x menu size, with actual 30 x 35 menu-size icons beside it',font=font,fill=(238,226,202))
    d.text((16,31),'Native alpha normalized / installed files / uninstalled proposal. Offline sampler, not a game screenshot.',font=small,fill=(187,179,161))
    for col,title in enumerate(columns):d.text((75+188*col,59),title,font=small,fill=(238,226,202))
    for row,state in enumerate(STATES):
        y=88+170*row;d.text((8,y+58),'selected' if state=='active' else state,font=small,fill=(238,226,202))
        for col,bank in enumerate(images):
            x=76+188*col;im=bank[state]
            # Both forms are filtered the same way to the game's30x35 resource footprint.
            ui=im.resize((30,35),Image.Resampling.BILINEAR)
            big=ui.resize((120,140),Image.Resampling.NEAREST)
            tile=Image.new('RGBA',big.size,(60,55,47,255));tile.alpha_composite(big);sheet.paste(tile.convert('RGB'),(x,y))
            thumb=Image.new('RGBA',ui.size,(60,55,47,255));thumb.alpha_composite(ui);sheet.paste(thumb.convert('RGB'),(x+132,y+48))
    sheet.save(out/'native_comparison.png')
    strip=Image.new('RGB',(600,245),(35,31,27));d=ImageDraw.Draw(strip)
    d.text((10,8),'Actual menu size: native Crusader / Arab / Bedouin / installed / proposed',font=small,fill=(238,226,202))
    for row,state in enumerate(STATES):
        d.text((10,45+row*45),'selected' if state=='active' else state,font=small,fill=(238,226,202))
        for col,bank in enumerate(images):
            ui=bank[state].resize((30,35),Image.Resampling.BILINEAR);tile=Image.new('RGBA',ui.size,(60,55,47,255));tile.alpha_composite(ui);strip.paste(tile.convert('RGB'),(135+col*82,38+row*45))
    strip.save(out/'menu_size_comparison.png')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--native',required=True);ap.add_argument('--baseline',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    proposed,mask,spear=render_states()
    for s,im in proposed.items():im.save(out/('tab_'+s+'.png'))
    # A real geometric gap guard, including the complete shaft/head raster footprint.
    inner=mask.filter(ImageFilter.MinFilter(2*3*SCALE+1));weapon=np.asarray(spear)[:,:,3]>0
    gap_ok=bool(np.all(np.asarray(inner)[weapon]>0));assert gap_ok,'Spear overlaps three-source-pixel inner boundary'
    print('PASS: complete continuous vector spear stays inside shield by at least3source pixels; all4states rendered.')
    installed={s:Image.open(Path(a.baseline)/('tab_'+s+'.png')).convert('RGBA') for s in STATES}
    old_alpha={s:np.array(im)[:,:,3] for s,im in installed.items()}
    old_deltas={s:int(np.count_nonzero(old_alpha[s]!=old_alpha['normal'])) for s in ('hover','active')}
    assert all(v==0 for v in old_deltas.values()),'Expected rejected invariant-alpha baseline changed'
    new_alpha={s:np.array(im)[:,:,3] for s,im in proposed.items()}
    new_deltas={s:int(np.count_nonzero(new_alpha[s]!=new_alpha['normal'])) for s in ('hover','active')}
    assert all(v>200 for v in new_deltas.values()),'Native-style outward state halo missing'
    print('RED rejected invariant alpha:',old_deltas,'; GREEN outward state halo:',new_deltas)
    comparison(native_sprites(Path(a.native)),installed,proposed,out)
    (out/'checks.json').write_text(json.dumps({'states':4,'canvas':[60,70],'uiSize':[30,35],'completeSpearGapSourcePixels':3,'gapPass':gap_ok,'oldStateAlphaDeltas':old_deltas,'newStateAlphaDeltas':new_deltas,'nativePreviewAlpha':'unpremultiplied before Pillow filtering/compositing; actual native provider forwards texture directly','nativePixelsInProposal':False,'installed':False,'liveHighlightVerification':False},indent=2)+'\n')

if __name__=='__main__':main()
