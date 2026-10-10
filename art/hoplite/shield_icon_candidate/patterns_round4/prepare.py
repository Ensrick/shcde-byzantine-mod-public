"""Requested paint revision; approved R1/R3 sources remain immutable."""
from pathlib import Path
import ast, json, math, hashlib, shutil, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'patterns_round3'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(name, data):
    (HERE/name).write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
def functions(path, names):
    source = path.read_text(encoding='utf-8')
    scope = {'HERE': HERE, 'Image': Image, 'ImageDraw': ImageDraw, 'math': math}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.get_source_segment(source,node),str(path),'exec'),scope)
    return scope

probe = json.loads((OLD/'face_probe.json').read_text(encoding='utf-8'))
outer = {r['vertex']:r['co'] for r in probe['rows'] if r['boundary'] and math.hypot(r['co'][0],r['co'][2])>.1}
boundary = sorted([(v[0],v[2]) for v in outer.values()],key=lambda p:math.atan2(p[1],p[0]))
assert len(boundary)==48
rx = max(x for x,z in boundary); rz=max(z for x,z in boundary)
def extent(value, axis):
    hits=[]
    for a,b in zip(boundary,boundary[1:]+boundary[:1]):
        k=1-axis
        if abs(b[k]-a[k])<1e-12: continue
        t=(value-a[k])/(b[k]-a[k])
        if -1e-9<=t<=1+1e-9: hits.append(a[axis]+t*(b[axis]-a[axis]))
    return max(hits)

width=.065; half=width/2; qx,qz=rx/2,rz/2
for _ in range(100): qx,qz=(half+extent(qz,0))/2,(half+extent(qx,1))/2
residual=max(abs(qx-half-(extent(qz,0)-qx)),abs(qz-half-(extent(qx,1)-qz)))
assert residual<1e-10
gold='#e2b32c'; pad=.003
layers=[([(-rx-pad,-half),(rx+pad,-half),(rx+pad,half),(-rx-pad,half)],gold),
        ([(-half,-rz-pad),(half,-rz-pad),(half,rz+pad),(-half,rz+pad)],gold)]
old=json.loads((OLD/'edit_contract.json').read_text(encoding='utf-8'))
glyphs=old['layout']['tetragrammatic_cross']['glyphs']
groups=[0]*4; enlargement=1.35; embolden=.0015
polys=ET.parse(OLD/'tetragrammatic_cross.svg').getroot().findall('{http://www.w3.org/2000/svg}polygon')
for poly in polys[2:]:
    points=[tuple(map(float,p.split(','))) for p in poly.attrib['points'].split()]
    points=[(x/1024*1.23-.3075,(.5-y/1024)*1.107) for x,y in points]
    mx=sum(x for x,z in points)/len(points); mz=sum(z for x,z in points)/len(points)
    i=(0 if mz>0 else 2)+(0 if mx<0 else 1); groups[i]+=1
    cx,cz=glyphs[i]['center_metres']; tx=(-1 if mx<0 else 1)*qx; tz=(1 if mz>0 else -1)*qz
    pts=[((x-cx)*enlargement+tx,(z-cz)*enlargement+tz) for x,z in points]
    x0=min(x for x,z in pts)-embolden; x1=max(x for x,z in pts)+embolden
    z0=min(z for x,z in pts)-embolden; z1=max(z for x,z in pts)+embolden
    pts=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
    assert all((x/rx)**2+(z/rz)**2<1 and abs(x)>half and abs(z)>half for x,z in pts)
    layers.append((pts,gold))
assert sum(groups)==len(polys)-2 and min(groups)>200
functions(HERE.parent/'patterns_round2/prepare.py',{'export'})['export']('tetragrammatic_cross',layers)
flower=functions(HERE.parent/'patterns_round1/prepare.py',{'ellipse','petal','artwork','export'})
flayers=[(pts,'#ecebdc' if fill in ('#e2d18a','#dbc476') else fill) for pts,fill in flower['artwork']('flower_border')]
flower['export']('flower_border',flayers)

contract={k:old[k] for k in ('base','base_sha256','allowed','target')}
contract.update(request='2026-10-04: thicker cross and larger Bs; white flower on team color; exclude plain shield from spawns.',
    protected='All geometry, UVs, rig, weights, mounts, other materials and animations. Existing approved source scenes unchanged.',
    patterns=['tetragrammatic_cross','flower_border'], status='3D preview candidate; no replacement sprite export or installation.',
    references={'tetragrammatic_cross':old['references']['tetragrammatic_cross'],
        'flower_border':json.loads((HERE.parent/'patterns_round1/edit_contract.json').read_text(encoding='utf-8'))['references']['flower_border']},
    layout={'cross_width_metres':width,'previous_cross_width_metres':old['layout']['tetragrammatic_cross']['cross_width'],
        'B_uniform_scale':enlargement,'B_stroke_expansion_per_edge_metres':embolden,'quarter_center_metres':[qx,qz],
        'quarter_gap_residual_metres':residual,'glyph_polygon_counts':groups,'flower_and_border_white':'#ecebdc'},
    active_spawn_patterns=['chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star'])
write('edit_contract.json',contract)
for name in ('build.py','audit.py','decal.py','render_clip.py','sprite_config.candidate.json'):
    shutil.copyfile(OLD/name,HERE/name)
text=(HERE/'build.py').read_text(encoding='utf-8').replace('Requested R3 cross layout; preview then export authorized; other patterns unchanged.','Requested R4 paint revision; pending author review; other patterns unchanged.')
(HERE/'build.py').write_text(text,encoding='utf-8')
print(json.dumps(contract['layout'],indent=2))
