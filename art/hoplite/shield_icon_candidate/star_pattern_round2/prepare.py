"""Upright vector reconstruction of the tilted screenshot, on original shield UVs."""
from pathlib import Path
import math,json,hashlib
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[1]
SOURCE=HOPLITE/'shield_icon_candidate/star_pattern_round1/scalloped_star/hoplite_scalloped_star.blend'
REF=Path('C:/Users/danjo/Downloads/Screenshot 2026-10-01 174839.png')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_bytes((json.dumps(d,indent=2)+'\n').encode('utf-8'))
RX,RZ=.279,.5022
def ellipse(r):return [(RX*r*math.cos(i*2*math.pi/480),RZ*r*math.sin(i*2*math.pi/480)) for i in range(480)]
def scallop():
    points=[]
    for i in range(480):
        a=i*2*math.pi/480;r=.841-.072*math.sin(4*a)**2
        points.append((RX*r*math.cos(a),RZ*r*math.sin(a)))
    return points
star=[]
for i in range(16):
    a=math.pi/2+i*math.pi/8;r=.838 if i%2==0 else .235
    star.append((RX*r*math.cos(a),RZ*r*math.sin(a)))
# Paint overlay: gold outer pinstripe, gold scallops, dark eight-point star.
# Transparent areas retain the underlying team field and shaded band.
layers=[(ellipse(.984),'#d9b94b'),(ellipse(.950),None),(ellipse(.879),'#d9b94b'),(scallop(),None),(star,'#718a97')]
for i in range(8):layers.append(([(0,0),star[(2*i)%16],star[(2*i+1)%16]],'#a5b7bd'))
n=1024;s=4;im=Image.new('RGBA',(n*s,n*s));draw=ImageDraw.Draw(im)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">','<title>Upright scalloped eight-point star: transparent team field and border band</title>']
for i,(points,fill) in enumerate(layers):
    uv=[((x+.3075)/1.23*n,(.5-z/1.107)*n) for x,z in points];coords=' '.join(f'{x:.4f},{y:.4f}' for x,y in uv)
    draw.polygon([(x*s,y*s) for x,y in uv],fill=fill if fill else (0,0,0,0))
    if fill is None:
        mask=f'<mask id="hole{i}" maskUnits="userSpaceOnUse"><rect width="1024" height="1024" fill="white"/><polygon points="{coords}" fill="black"/></mask>'
        prior=''.join(svg[2:]);svg=[*svg[:2],mask,f'<g mask="url(#hole{i})">{prior}</g>']
    else:svg.append(f'<polygon points="{coords}" fill="{fill}"/>')
svg.append('</svg>');(HERE/'scalloped_star.svg').write_bytes(('\n'.join(svg)+'\n').encode('utf-8'))
im.resize((n,n),Image.Resampling.LANCZOS).save(HERE/'scalloped_star.png')
# A separate linear multiplier changes the field's brightness in the border
# band. This shade stays eligible for team tint; gold/star alpha does not.
u=(np.arange(n)+.5)/n;v=1-(np.arange(n)+.5)/n
x=(1.23*u-.3075)[None,:];z=(1.107*v-.5535)[:,None]
r=np.sqrt((x/RX)**2+(z/RZ)**2)
tone=np.where((r>=.875)&(r<=.957),.47,1.)
Image.fromarray(np.rint(tone*255).astype('uint8'),'L').save(HERE/'field_tone.png')
contract={'request':'Excellent, can you make the star pattern a bit lighter and clearer against the team color?', 'base':str(SOURCE),'base_sha256':sha(SOURCE),'allowed':'Only lighten the two blue-gray star tones in the packed shield paint artwork; gold, alpha, pattern geometry, band shade and team mask remain exact.', 'protected':'All existing geometry, UVs, weights, modifiers, mounts, rig/fingers, other materials and all animations. All preceding pattern scenes unchanged, including star round 1.', 'target':{'object':'Byzantine_Left_Forearm_Shield','slot':0,'paint_faces':384,'paint_vertices':432,'uv_layer':'UVMap'},'patterns':['scalloped_star'],'references':{'scalloped_star':{'path':str(REF),'sha256':sha(REF),'usage':'User screenshot read as visual reference only, unchanged and not packed. Upright symmetric vector interpretation of a tilted low-resolution design; dark star/gold trim retained, formerly contrasting field/band both follow team color. Publisher/license not established here.'}},'field_tone_sha256':sha(HERE/'field_tone.png'),'band_linear_multiplier':.47,'geometry_frame':'Original physical X/Z shield frame, exact inherited UV affine relation. Screenshot perspective/tilt is not baked into vectors.','status':'Round 1 pattern accepted with Excellent, subject to requested lighter-star correction; round 2 tone pending review'}
write(HERE/'edit_contract.json',contract)
cfg=json.loads((HOPLITE/'shield_icon_candidate/patterns_round2/sprite_config.candidate.json').read_text(encoding='utf-8'));write(HERE/'sprite_config.candidate.json',cfg)
print('Prepared upright eight-point star and team-eligible shaded band.',flush=True)
