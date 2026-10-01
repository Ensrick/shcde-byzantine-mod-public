"""Editable vector reconstructions; photos are references and remain untouched."""
from pathlib import Path
import math, json, hashlib
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent; HOPLITE=HERE.parents[1]
SOURCE=HOPLITE/'buckle_metal_candidate/hoplite_buckle_metal.blend'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save_json(p,d): p.write_bytes((json.dumps(d,indent=2)+'\n').encode('utf-8'))
refs={'flower_border':Path('C:/Users/danjo/Downloads/10th-century-byzantine-galovo-spathion-and-shield-v0-9x3d98qfdohc1.webp'), 'crescent_star':Path('C:/Users/danjo/Downloads/5za306a5cri61.jpg')}

# Coordinates are physical metres in the original shield's X/Z plane. No image
# deformation: convert to the inherited full UV canvas only when writing vectors.
def ellipse(rx,rz,n=360):
    return [(rx*math.cos(i*2*math.pi/n),rz*math.sin(i*2*math.pi/n)) for i in range(n)]
def petal(length,width,angle):
    # Two cubic Bezier sides from center/root to a pointed tip.
    def curve(a,b,c,d):
        return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in (0,1)) for t in [i/40 for i in range(41)]]
    p=curve((.018,0),(length*.28,width),(length*.70,width),(length,0))
    p+=curve((length,0),(length*.70,-width),(length*.28,-width),(.018,0))
    return [(x*math.cos(angle)-z*math.sin(angle),x*math.sin(angle)+z*math.cos(angle)) for x,z in p]

def artwork(kind):
    layers=[]
    # Border follows the current shield's oval paint edge, not the photographed
    # kite silhouette; no change to approved board geometry.
    if kind=='flower_border':
        layers += [(ellipse(.273,.494),'#151a20'),(ellipse(.268,.489),'#e2d18a'),(ellipse(.242,.463),'#151a20'),(ellipse(.238,.459),None)]
        for i in range(8):
            major=i%2==0
            layers.append((petal(.225 if major else .157,.076 if major else .046,i*math.pi/4),'#dbc476'))
    else:
        layers += [(ellipse(.271,.492),'#1b2946'),(ellipse(.247,.468),None)]
        # Exact circle intersections close the upward-opening crescent, allowing
        # a clean reconstruction of its sword-obscured left part.
        ro,ri,zo,zi=.230,.180,.040,.115
        ztip=(ro*ro-ri*ri+zi*zi-zo*zo)/(2*(zi-zo)); xtip=math.sqrt(ro*ro-(ztip-zo)**2)
        ao=math.atan2(ztip-zo,xtip); ai=math.atan2(ztip-zi,xtip)
        outer=[(ro*math.cos(t),zo+ro*math.sin(t)) for t in [math.pi-ao+i*(math.pi+2*ao)/200 for i in range(201)]]
        inner=[(ri*math.cos(t),zi+ri*math.sin(t)) for t in [ai-i*(math.pi+2*ai)/200 for i in range(201)]]
        layers.append((outer+inner,'#ecebdc'))
        star=[]
        for i in range(16):
            a=math.pi/2+i*math.pi/8
            r=(.170 if i%4==0 else .125) if i%2==0 else .036
            star.append((r*math.cos(a),.110+r*math.sin(a)))
        layers.append((star,'#ecebdc'))
    return layers

def export(kind,layers):
    scale=4; n=1024; im=Image.new('RGBA',(n*scale,n*scale)); draw=ImageDraw.Draw(im)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">',f'<title>Hoplite {kind}: reconstructed vector pattern, transparent team field</title>']
    for index,(points,fill) in enumerate(layers):
        uv=[((x+.3075)/1.23*n,(.5-z/1.107)*n) for x,z in points]
        draw.polygon([(x*scale,y*scale) for x,y in uv],fill=fill if fill else (0,0,0,0))
        # SVG uses a mask for transparent cut-outs; exactly the same polygons
        # generate the PNG. Flower petals receive the reference's dark outlines.
        coords=' '.join(f'{x:.4f},{y:.4f}' for x,y in uv)
        if fill is None:
            svg.append(f'<mask id="hole{index}" maskUnits="userSpaceOnUse"><rect width="1024" height="1024" fill="white"/><polygon points="{coords}" fill="black"/></mask>')
            # Enclose prior painted border layers in the cut-out mask.
            prior=''.join(svg[2:-1]); svg=[*svg[:2],svg[-1],f'<g mask="url(#hole{index})">{prior}</g>']
        else:
            outlined=kind=='flower_border' and index>=4
            if outlined:
                draw.line([(x*scale,y*scale) for x,y in uv]+[(uv[0][0]*scale,uv[0][1]*scale)],fill='#151a20',width=round(.003/1.23*n*scale),joint='curve')
            svg.append(f'<polygon points="{coords}" fill="{fill}"'+(' stroke="#151a20" stroke-width="2.4976" stroke-linejoin="round"' if outlined else '')+'/>')
    svg.append('</svg>'); (HERE/f'{kind}.svg').write_bytes(('\n'.join(svg)+'\n').encode('utf-8'))
    im.resize((n,n),Image.Resampling.LANCZOS).save(HERE/f'{kind}.png')

contract={'request':'Additional flower/border and crescent/eight-point-star shield patterns from user references, sword removed from reconstructed designs; Chi-Rho approved.', 'base':str(SOURCE),'base_sha256':sha(SOURCE),'allowed':'Shield paint material slot 0 only; new vector art, shader and local render mask hook.', 'protected':'All geometry, UVs, rigs/fingers, weights, transforms/mounts, other materials and all animations. Approved Chi-Rho scene frozen.', 'target':{'object':'Byzantine_Left_Forearm_Shield','slot':0,'paint_faces':384,'paint_vertices':432,'uv_layer':'UVMap'},'references':{},'patterns':list(refs),'status':'new patterns pending appearance review'}
for kind,ref in refs.items():
    export(kind,artwork(kind)); contract['references'][kind]={'path':str(ref),'sha256':sha(ref),'usage':'Visual reference only; source photo unchanged and not packed into scene. Sword/straps omitted; obscured motif inferred from symmetry. Publisher/license not established; vectors are local reconstructions.'}
save_json(HERE/'edit_contract.json',contract)
cfg=json.loads((HOPLITE/'shield_icon_candidate/round2/sprite_config.candidate.json').read_text(encoding='utf-8'))
def replace(value):
    if isinstance(value,dict): return {('Hoplite_Shield_Reference_Pattern' if k=='Hoplite_Shield_Downloaded_Gold_Chi_Rho' else k):replace(v) for k,v in value.items()}
    if isinstance(value,list): return [replace(v) for v in value]
    return 'Hoplite_Shield_Reference_Pattern' if value=='Hoplite_Shield_Downloaded_Gold_Chi_Rho' else value
save_json(HERE/'sprite_config.candidate.json',replace(cfg))
print('Prepared two editable vector patterns; reference photographs unchanged.',flush=True)
