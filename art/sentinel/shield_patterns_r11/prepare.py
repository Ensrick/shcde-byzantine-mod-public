"""Round layouts from the actual approved Hoplite vector/recipe sources."""
import ast,json,math,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;ART=HERE.parents[1];HOP=ART/'hoplite/shield_icon_candidate'
N=1024;S=3
def load_functions(path,names):
    source=path.read_text();scope={'math':math}
    for node in ast.parse(source).body:
        if isinstance(node,ast.FunctionDef) and node.name in names:exec(compile(ast.get_source_segment(source,node),str(path),'exec'),scope)
    return scope
def circle(r):return [(r*math.cos(a*2*math.pi/480),r*math.sin(a*2*math.pi/480)) for a in range(480)]
def export(key,layers,outline=False):
    im=Image.new('RGBA',(N*S,N*S));draw=ImageDraw.Draw(im)
    for i,(pts,fill) in enumerate(layers):
        uv=[((x*.5+.5)*N*S,(.5-y*.5)*N*S) for x,y in pts]
        draw.polygon(uv,fill=fill if fill else (0,0,0,0))
        if outline and i>=4:draw.line(uv+[uv[0]],fill='#151a20',width=round(.003/.279*N*S/2),joint='curve')
    im.resize((N,N),Image.Resampling.LANCZOS).save(HERE/'artwork'/f'{key}.png')
    (HERE/'artwork'/f'{key}.json').write_text(json.dumps(layers,separators=(',',':')))
def transform(points,scale,offset=(0,0)):return [(x*scale+offset[0],y*scale+offset[1]) for x,y in points]
(HERE/'artwork').mkdir(exist_ok=True)
recipe=load_functions(HOP/'patterns_round1/prepare.py',['ellipse','petal','artwork'])
flower=[(circle(.978),'#151a20'),(circle(.961),'#e2d18a'),(circle(.867),'#151a20'),(circle(.853),None)]
flower += [(transform(p,1/.279),fill) for p,fill in recipe['artwork']('flower_border')[4:]]
export('flower_border',flower,True)
crescent=[(circle(.971),'#1b2946'),(circle(.891),None)]
crescent += [(transform(p,1/.30),fill) for p,fill in recipe['artwork']('crescent_star')[2:]]
export('crescent_star',crescent)
def cross(w):
    h=w/2
    return [([(-1.01,-h),(1.01,-h),(1.01,h),(-1.01,h)],'#e2b32c'),([(-h,-1.01),(h,-1.01),(h,1.01),(-h,1.01)],'#e2b32c')]
def quadrant(w):
    h=w/2;q=(2*h+math.sqrt(5-h*h))/5
    residual=abs((q-h)-(math.sqrt(1-q*q)-q));assert residual<1e-12
    return q,residual
report={}
w=.041475409836065576/.279;q,res=quadrant(w);layers=cross(w)
root=ET.parse(HOP/'patterns_round3/tetragrammatic_cross.svg').getroot()
groups={(-1,1):[],(1,1):[],(-1,-1):[],(1,-1):[]}
polys=root.findall('{http://www.w3.org/2000/svg}polygon')[2:]
for node in polys:
    pts=[tuple(map(float,p.split(','))) for p in node.attrib['points'].split()]
    pts=[(1.23*x/1024-.3075,.5535-1.107*y/1024) for x,y in pts]
    cx=sum(x for x,y in pts)/len(pts);cy=sum(y for x,y in pts)/len(pts)
    groups[(1 if cx>0 else -1,1 if cy>0 else -1)].append(pts)
glyphs=[]
for (sx,sy),polys in groups.items():
    xs=[x for p in polys for x,y in p];ys=[y for p in polys for x,y in p]
    cx=(min(xs)+max(xs))/2;cy=(min(ys)+max(ys))/2
    converted=[[(sx*q+(x-cx)/.279,sy*q+(y-cy)/.279) for x,y in p] for p in polys]
    assert max(math.hypot(x,y) for p in converted for x,y in p)<.99
    layers += [(p,'#e2b32c') for p in converted]
    glyphs.append({'center':[sx*q,sy*q],'uniform_scale':1/.279,'polygons':len(converted)})
export('tetragrammatic_cross',layers);report['tetragrammatic_cross']={'width_radius_units':w,'quadrant_center_radius_units':q,'axis_boundary_gap_residual':res,'glyphs':glyphs}
w=.084/.279;q,res=quadrant(w);radius=.0588/.279;layers=cross(w)
for sx,sy in [(-1,1),(1,1),(-1,-1),(1,-1)]:layers.append(([(sx*q+radius*math.cos(a*2*math.pi/28),sy*q+radius*math.sin(a*2*math.pi/28)) for a in range(28)],'#e2b32c'))
assert q*math.sqrt(2)+radius<1
export('four_discs_cross',layers);report['four_discs_cross']={'width_radius_units':w,'quadrant_center_radius_units':q,'disc_radius_radius_units':radius,'axis_boundary_gap_residual':res}
star=[]
for i in range(16):
    a=math.pi/2+i*math.pi/8;r=.838 if i%2==0 else .235;star.append((r*math.cos(a),r*math.sin(a)))
scallop=[((.841-.072*math.sin(4*a)**2)*math.cos(a),(.841-.072*math.sin(4*a)**2)*math.sin(a)) for a in [i*2*math.pi/480 for i in range(480)]]
layers=[(circle(.984),'#d9b94b'),(circle(.950),None),(circle(.879),'#d9b94b'),(scallop,None),(star,'#718a97')]
for i in range(8):layers.append(([(0,0),star[2*i],star[(2*i+1)%16]],'#a5b7bd'))
export('scalloped_star',layers)
axis=(np.arange(N)+.5)/N*2-1;rad=np.hypot(axis[None,:],axis[:,None]);tone=np.where((rad>=.875)&(rad<=.957),.47,1)
Image.fromarray(np.rint(tone*255).astype('uint8')).save(HERE/'artwork/scalloped_star_tone.png')
sources=[HOP/'patterns.json',HOP/'patterns_round1/prepare.py',HOP/'patterns_round3/tetragrammatic_cross.svg',HOP/'patterns_round3/prepare.py',HOP/'star_pattern_round2/prepare.py']
report['source_sha256']={str(p.relative_to(ART.parent)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
(HERE/'layout.json').write_text(json.dumps(report,indent=2));print('Prepared five vector-native round layouts; Chi-Rho original packed image is reused separately.')
