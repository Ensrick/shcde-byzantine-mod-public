"""Trace original motifs in metres on the kite face, never stretch round UV art."""
import hashlib,json,math,shutil,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[2];O=Path('C:/CodexArtReviews/vanguard-r126')
for p in [H/'references',H/'artwork',O]:p.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
contract=json.loads((R/'art/hoplite/shield_icon_candidate/patterns_round3/edit_contract.json').read_text())['references']
ref=H/'references/images4.jpg'
if not ref.exists():ref=Path(contract['tetragrammatic_cross']['path'])
assert sha(ref)==contract['tetragrammatic_cross']['sha256']
if ref.resolve()!=(H/'references/images4.jpg').resolve():shutil.copy2(ref,H/'references/images4.jpg')
svg=H/'references/four_discs_cross.svg'
if not svg.exists():svg=R/'art/shared_gear/shield_icons/four_discs_cross.svg'
assert sha(svg)==contract['four_discs_cross']['sha256']
if svg.resolve()!=(H/'references/four_discs_cross.svg').resolve():shutil.copy2(svg,H/'references/four_discs_cross.svg')
W=.521019608;Z0=-.815146685;HT=1.163746745;N=1536;M=round(N*HT/W)
GOLD=(241,190,106,255);CZ=.045
def pixel(x,z):return ((x/W+.5)*(N-1),(1-(z-Z0)/HT)*(M-1))
def draw_poly(draw,points):draw.polygon([pixel(x,z) for x,z in points],fill=GOLD)
def bars(draw,width):
    h=width/2
    draw_poly(draw,[(-W,CZ-h),(W,CZ-h),(W,CZ+h),(-W,CZ+h)])
    draw_poly(draw,[(-h,Z0-.05),(h,Z0-.05),(h,Z0+HT+.05),(-h,Z0+HT+.05)])
px=np.array(Image.open(ref).convert('RGB'))/255;mask=(px[:,:,0]>.5)&(px[:,:,1]>.30)&(px[:,:,2]<.30)
records=[];checks={'units':'shield-local metres; bitmap pixels per metre equal within rounding','rejected_round_texture_axis_stretch':HT/W,'x_pixels_per_metre':(N-1)/W,'z_pixels_per_metre':(M-1)/HT,'cross_center_z':CZ,'sources':{str(p.relative_to(R)):sha(p) for p in [H/'references/images4.jpg',H/'references/four_discs_cross.svg']},'glyphs':[]}
for key in ['cross_bs_gold','four_discs_gold']:
    image=Image.new('RGBA',(N,M));draw=ImageDraw.Draw(image)
    bars(draw,.041475409836 if key=='cross_bs_gold' else .05)
    if key=='cross_bs_gold':
        scale=.0015
        for sx,sz,box in [(-1,1,(125,115,190,198)),(1,1,(258,115,322,198)),(-1,-1,(125,249,190,330)),(1,-1,(258,249,322,330))]:
            x0,y0,x1,y1=box;yy,xx=np.where(mask[y0:y1,x0:x1]);xx+=x0;yy+=y0
            assert len(xx)>500
            cx=(xx.min()+xx.max()+1)/2;cy=(yy.min()+yy.max()+1)/2
            tx=sx*.118;tz=CZ+sz*.118
            for y in range(y0,y1):
                x=x0
                while x<x1:
                    if not mask[y,x]:x+=1;continue
                    start=x
                    while x<x1 and mask[y,x]:x+=1
                    draw_poly(draw,[(tx+(a-cx)*scale,tz+(cy-b)*scale) for a,b in [(start,y),(x,y),(x,y+1),(start,y+1)]])
            checks['glyphs'].append({'source_box':box,'source_ink_bbox':[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],'metres_per_source_pixel_x':scale,'metres_per_source_pixel_z':scale,'center':[tx,tz]})
    else:
        # The original SVG circle has radius102.3; uniform rescale to the
        # accepted kite's R25 35.28mm radius, retain circular shape and spacing.
        root=ET.parse(svg).getroot();paths=root.findall('{http://www.w3.org/2000/svg}path');assert len(paths)==5 and all('A102.3' in p.attrib['d'] for p in paths[1:])
        radius=.03528
        for sx,sz in [(-1,1),(1,1),(-1,-1),(1,-1)]:draw_poly(draw,[(sx*.118+radius*math.cos(i*math.tau/96),CZ+sz*.118+radius*math.sin(i*math.tau/96)) for i in range(96)])
        checks['discs']={'radius_x':radius,'radius_z':radius,'source_svg_radius':102.3,'centres_x_offsets':[-.118,.118],'centres_z_offsets':[-.118,.118],'bar_width':.05}
    out=H/'artwork'/(key+'.png');image.save(out)
    records.append({'key':key,'path':out.relative_to(R).as_posix(),'sha256':sha(out),'source':(H/'references'/('images4.jpg' if key=='cross_bs_gold' else 'four_discs_cross.svg')).relative_to(R).as_posix(),'method':'Original glyph outlines, uniform physical scale; translated to kite quarters. Cross bars extend to native face edges, no whole-image aspect stretch.'})
old=json.loads((R/'art/vanguard/appearance_r125/artwork_manifest.json').read_text())
selected=[]
for row in old:
    if row['key'] in ['chi_rho','diamond_ring','scalloped_star','tetragrammatic_cross','four_discs_cross']:continue
    replacement=next((r for r in records if r['key']==row['key']),None)
    row=dict(replacement or row);row['keep_boss']=row['key'].startswith(('chevrons_','diagonal_'))
    if row['key']=='chi_rho_gold':row['method']='Original author PNG retained byte-for-byte, gold only, uniform physical mapping.'
    selected.append(row)
assert len(selected)==9 and all(r['keep_boss']==r['key'].startswith(('chevrons_','diagonal_')) for r in selected)
assert checks['glyphs'] and all(g['metres_per_source_pixel_x']==g['metres_per_source_pixel_z'] for g in checks['glyphs'])
assert abs(checks['x_pixels_per_metre']/checks['z_pixels_per_metre']-1)<.001
(H/'artwork_manifest.json').write_text(json.dumps(selected,indent=2)+'\n');(H/'layout_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print('Prepared nine retained options; two cross originals traced at uniform physical scale; forbidden variants omitted.')
