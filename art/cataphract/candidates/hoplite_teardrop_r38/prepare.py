"""Adapt existing editable Hoplite vectors to the measured teardrop contour."""
import json,math,ast,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/hoplite_teardrop_r38';ART=OUT/'artwork';ART.mkdir(exist_ok=True)
outline=json.loads((OUT/'outline.json').read_text());cx,cz=outline['center_xz'];hull=outline['hull_xz'];low,high=outline['bounds_xz'];W,H=1024,2048;S=3
xlo,xhi=low[0]-.025,high[0]+.025;zlo,zhi=low[1]-.025,high[1]+.025
RX,RZ=.279,.5022
def radial(p):
 r=math.hypot(p[0]/RX,p[1]/RZ)
 if r<1e-9:return (cx,cz)
 d=(p[0]/r,p[1]/r);hits=[]
 for a,b in zip(hull,hull[1:]+hull[:1]):
  e=(b[0]-a[0],b[1]-a[1]);v=(a[0]-cx,a[1]-cz);den=d[0]*e[1]-d[1]*e[0]
  if abs(den)<1e-12:continue
  t=(v[0]*e[1]-v[1]*e[0])/den;u=(v[0]*d[1]-v[1]*d[0])/den
  if t>0 and -1e-8<=u<=1+1e-8:hits.append(t)
 assert hits,p
 t=min(hits);return (cx+r*t*d[0],cz+r*t*d[1])
def uv(p):return ((p[0]-xlo)/(xhi-xlo)*W,(zhi-p[1])/(zhi-zlo)*H)
source1=R/'art/hoplite/shield_icon_candidate/patterns_round1/prepare.py'
tree=ast.parse(source1.read_text());env={'math':math}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['ellipse','petal','artwork']],type_ignores=[]),str(source1),'exec'),env)
patterns={}
for name in ['flower_border','crescent_star']:
 layers=env['artwork'](name);borders=4 if name=='flower_border' else 2
 patterns[name]=[(list(map(radial,pts)) if i<borders else [(cx+.64*x,.205+.64*z) for x,z in pts],fill) for i,(pts,fill) in enumerate(layers)]
source2=R/'art/hoplite/shield_icon_candidate/star_pattern_round2/prepare.py';tree2=ast.parse(source2.read_text());env2={'math':math,'RX':RX,'RZ':RZ}
exec(compile(ast.Module(body=[n for n in tree2.body if isinstance(n,ast.FunctionDef) and n.name in ['ellipse','scallop']],type_ignores=[]),str(source2),'exec'),env2)
star=[(RX*(.838 if i%2==0 else .235)*math.cos(math.pi/2+i*math.pi/8),RZ*(.838 if i%2==0 else .235)*math.sin(math.pi/2+i*math.pi/8)) for i in range(16)]
layers=[(env2['ellipse'](.984),'#d9b94b'),(env2['ellipse'](.950),None),(env2['ellipse'](.879),'#d9b94b'),(env2['scallop'](),None),(star,'#718a97')]
layers.extend(([ (0,0),star[2*i],star[(2*i+1)%16]],'#a5b7bd') for i in range(8))
patterns['scalloped_star']=[(list(map(radial,pts)) if i<4 else [(cx+.64*x,.205+.64*z) for x,z in pts],fill) for i,(pts,fill) in enumerate(layers)]
for name,layers in patterns.items():
 image=Image.new('RGBA',(W*S,H*S));draw=ImageDraw.Draw(image);svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',f'<title>Hoplite {name} adapted to Cataphract teardrop; transparent team field</title>'];contents=[];defs=[]
 for i,(pts,fill) in enumerate(layers):
  pix=[uv(p) for p in pts];draw.polygon([(x*S,y*S) for x,y in pix],fill=fill or (0,0,0,0));coords=' '.join(f'{x:.4f},{y:.4f}' for x,y in pix)
  if fill is None:
   defs.append(f'<mask id="cut{i}" maskUnits="userSpaceOnUse"><rect width="{W}" height="{H}" fill="white"/><polygon points="{coords}" fill="black"/></mask>');contents=[f'<g mask="url(#cut{i})">'+''.join(contents)+'</g>']
  else:
   stroke=''
   if name=='flower_border' and i>=4:
    width=.003*.64/(xhi-xlo)*W;draw.line([(x*S,y*S) for x,y in pix]+[(pix[0][0]*S,pix[0][1]*S)],fill='#151a20',width=max(1,round(width*S)),joint='curve');stroke=f' stroke="#151a20" stroke-width="{width:.4f}" stroke-linejoin="round"'
   contents.append(f'<polygon points="{coords}" fill="{fill}"{stroke}/>')
 (ART/(name+'.svg')).write_text('\n'.join(svg+['<defs>'+''.join(defs)+'</defs>']+contents+['</svg>']))
 image.resize((W,H),Image.Resampling.LANCZOS).save(ART/(name+'.png'))
# Preserve the scalloped source's darker team-color border band.
tone=Image.new('L',(W*S,H*S),255);draw=ImageDraw.Draw(tone)
for ratio,level in [(.957,120),(.875,255)]:draw.polygon([(uv(p)[0]*S,uv(p)[1]*S) for p in map(radial,env2['ellipse'](ratio))],fill=level)
tone.resize((W,H),Image.Resampling.LANCZOS).save(ART/'scalloped_star_tone.png')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec={'outline_source':outline['source'],'outline_source_sha256':outline['source_sha256'],'canvas':[W,H],'physical_bounds':[xlo,xhi,zlo,zhi],'central_symbol_uniform_scale':.64,'central_symbol_center':[cx,.205],'border_mapping':'Original ellipse-relative radial points intersect measured R31 teardrop hull; symbol geometry is uniformly scaled separately.','sources':{str(p.relative_to(R)):sha(p) for p in [source1,source2]},'artwork':{p.name:sha(p) for p in ART.iterdir() if p.suffix in ['.svg','.png']}}
(OUT/'artwork_receipt.json').write_text(json.dumps(rec,indent=2));print('Prepared three code-native vector designs; original Hoplite assets unchanged.')
