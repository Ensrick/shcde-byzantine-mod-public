"""Native motif edits; no stretching of screenshot pixels or source artwork."""
import json,math,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'shield_patterns_r11'
N=1024;S=3
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def circle(r):return [(r*math.cos(i*math.tau/480),r*math.sin(i*math.tau/480)) for i in range(480)]
def export(key,layers):
    image=Image.new('RGBA',(N*S,N*S));draw=ImageDraw.Draw(image)
    for points,fill in layers:
        draw.polygon([((.5+x/2)*N*S,(.5-y/2)*N*S) for x,y in points],fill=fill or (0,0,0,0))
    image.resize((N,N),Image.Resampling.LANCZOS).save(HERE/'artwork'/f'{key}.png')
    (HERE/'artwork'/f'{key}.json').write_text(json.dumps(layers,separators=(',',':')))
def smaller(layers,s):return [([(x*s,y*s) for x,y in points],fill) for points,fill in layers]
(HERE/'artwork').mkdir(exist_ok=True)
cross_source=SOURCE/'artwork/four_discs_cross.json'
moon_source=SOURCE/'artwork/crescent_star.json'
def gold_border(layers):return [(circle(.965),'#e2b32c'),(circle(.875),None)]+layers
def quadrant(width,radius=.875):
    h=width/2;q=(2*h+math.sqrt(5*radius*radius-h*h))/5
    assert abs((q-h)-(math.sqrt(radius*radius-q*q)-q))<1e-12
    return q
raw_cross=json.loads(cross_source.read_text());cross=smaller(raw_cross,.75)
# Subsequent ring request: thinner arms must still meet the outer gold ring.
half_width=.084/.279*.75/2
disc_q=quadrant(2*half_width)
for i,(points,fill) in enumerate(raw_cross[2:],2):
    cx=sum(x for x,y in points)/len(points);cy=sum(y for x,y in points)/len(points)
    cross[i]=([(math.copysign(disc_q,cx)+(x-cx)*.75,math.copysign(disc_q,cy)+(y-cy)*.75) for x,y in points],fill)
cross[:2]=[([(-1.01,-half_width),(1.01,-half_width),(1.01,half_width),(-1.01,half_width)],'#e2b32c'),
           ([(-half_width,-1.01),(half_width,-1.01),(half_width,1.01),(-half_width,1.01)],'#e2b32c')]
cross=gold_border(cross)
export('four_discs_cross',cross)
tetragram_source=SOURCE/'artwork/tetragrammatic_cross.json'
raw_tetra=json.loads(tetragram_source.read_text());old_q=json.loads((SOURCE/'layout.json').read_text())['tetragrammatic_cross']['quadrant_center_radius_units']
tetra_q=quadrant(.041475409836065576/.279)
for i,(points,fill) in enumerate(raw_tetra[2:],2):
    sx=1 if sum(x for x,y in points)>0 else -1;sy=1 if sum(y for x,y in points)>0 else -1
    raw_tetra[i]=([(x+sx*(tetra_q-old_q),y+sy*(tetra_q-old_q)) for x,y in points],fill)
export('tetragrammatic_cross',gold_border(raw_tetra))
moon=[(circle(.965),'#ecebdc'),(circle(.905),None)]+smaller(json.loads(moon_source.read_text())[2:],.75)
export('crescent_star',moon)
diamonds=[]
for i in range(24):
    a=math.pi/2+i*math.tau/24;c,s=math.cos(a),math.sin(a)
    points=[((.865+dr)*c-dt*s,(.865+dr)*s+dt*c) for dr,dt in [( .070,0),(0,.046),(-.070,0),(0,-.046)]]
    diamonds.append((points,'#e2cf74'))
export('diamond_ring',diamonds)
reference=Path('C:/Users/danjo/Downloads/Screenshot 2026-10-02 133101.png')
ring_reference=Path('C:/Users/danjo/Downloads/images5.jpg')
layout={'source_sha256':{str(p):sha(p) for p in [cross_source,moon_source,tetragram_source,SOURCE/'layout.json',reference,ring_reference]},
        'cross_rings':{'outer_radius':.965,'inner_radius':.875,'color':'#e2b32c','intersections':'All four arms meet ring, per images5.jpg'},
        'four_discs_cross':{'bar_width_scale':.75,'disc_radius_scale':.75,'quadrant_center':disc_q,'cross_tip_radius':1.01,'subsequent_request':'Arms extended to join new ring; reduced bars/discs retained, centers equidistant from bar edge and ring inner boundary'},
        'tetragrammatic_cross':{'quadrant_center':tetra_q,'glyph_scale':1,'ring_inner_boundary':.875},
        'crescent_star':{'uniform_motif_scale':.75,'white_ring_outer_radius':.965,'white_ring_inner_radius':.905},
        'diamond_ring':{'count':24,'center_radius':.865,'radial_half_length':.070,'tangent_half_width':.046,'color':'#e2cf74','reference':'Partial shield screenshot; even ring reconstruction, count inferred for review'}}
(HERE/'layout.json').write_text(json.dumps(layout,indent=2))
