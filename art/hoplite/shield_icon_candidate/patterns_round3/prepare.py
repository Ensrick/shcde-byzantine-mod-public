"""Shield-wide crosses; translate glyphs/discs without stretching them."""
from pathlib import Path
import json, hashlib, math, importlib.util
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent; HOPLITE=HERE.parents[1]
spec=importlib.util.spec_from_file_location('r2',HERE.parent/'patterns_round2/prepare.py')
# Reuse only the export function, without executing the previous preparation.
import ast
source=(HERE.parent/'patterns_round2/prepare.py').read_text(encoding='utf-8')
node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='export')
from PIL import ImageDraw
scope={'HERE':HERE,'Image':Image,'ImageDraw':ImageDraw}
exec(compile(ast.get_source_segment(source,node),'<r2 export>','exec'),scope)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
probe=json.loads((HERE/'face_probe.json').read_text(encoding='utf-8'))
outer={r['vertex']:r['co'] for r in probe['rows'] if r['boundary'] and math.hypot(r['co'][0],r['co'][2])>.1}
boundary=sorted([(v[0],v[2]) for v in outer.values()],key=lambda v:math.atan2(v[1],v[0]))
assert len(boundary)==48
rx=max(x for x,z in boundary); rz=max(z for x,z in boundary)
def extent(value,axis):
    intersections=[]
    for a,b in zip(boundary,boundary[1:]+boundary[:1]):
        k=1-axis
        if abs(b[k]-a[k])<1e-12:continue
        t=(value-a[k])/(b[k]-a[k])
        if -1e-9<=t<=1+1e-9:intersections.append(a[axis]+t*(b[axis]-a[axis]))
    return max(intersections)
def quadrant(half):
    x,z=rx/2,rz/2
    for _ in range(100):x,z=(half+extent(z,0))/2,(half+extent(x,1))/2
    residual=max(abs((x-half)-(extent(z,0)-x)),abs((z-half)-(extent(x,1)-z)))
    assert residual<1e-10
    return x,z,residual
gold='#e2b32c'; reports={}
def cross(width):
    h=width/2; pad=.003
    return [([(-rx-pad,-h),(rx+pad,-h),(rx+pad,h),(-rx-pad,h)],gold),
            ([(-h,-rz-pad),(h,-rz-pad),(h,rz+pad),(-h,rz+pad)],gold)]
old=json.loads((HERE.parent/'patterns_round2/edit_contract.json').read_text(encoding='utf-8'))
ref=Path(old['references']['tetragrammatic_cross']['path'])
assert sha(ref)==old['references']['tetragrammatic_cross']['sha256']
px=np.asarray(Image.open(ref).convert('RGB'))/255
mask=(px[:,:,0]>.5)&(px[:,:,1]>.30)&(px[:,:,2]<.30)
scale=.46/244; width=22*scale; qx,qz,res=quadrant(width/2)
layers=cross(width); glyphs=[]
for left,top,box in [(True,True,(125,115,190,198)),(False,True,(258,115,322,198)),(True,False,(125,249,190,330)),(False,False,(258,249,322,330))]:
    x0,y0,x1,y1=box; yy,xx=np.where(mask[y0:y1,x0:x1]); xx=xx+x0;yy=yy+y0
    assert len(xx)>500
    cx=(xx.min()+xx.max()+1)/2;cy=(yy.min()+yy.max()+1)/2
    targetx=(-1 if left else 1)*qx; targetz=(1 if top else -1)*qz
    dx=targetx-(cx-223)*scale;dz=targetz-(223-cy)*scale
    for y in range(y0,y1):
        x=x0
        while x<x1:
            if not mask[y,x]:x+=1;continue
            start=x
            while x<x1 and mask[y,x] and x-start<8:x+=1
            points=[((a-223)*scale+dx,(223-b)*scale+dz) for a,b in [(start,y),(x,y),(x,y+1),(start,y+1)]]
            assert all((a/rx)**2+(b/rz)**2<1 for a,b in points)
            layers.append((points,gold))
    glyphs.append({'source_bbox_pixels':[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],'translation_metres':[dx,dz],'center_metres':[targetx,targetz],'uniform_scale_metres_per_pixel':scale})
scope['export']('tetragrammatic_cross',layers)
reports['tetragrammatic_cross']={'cross_width':width,'glyphs':glyphs,'axis_gap_residual':res,'polygons':len(layers)}
width=.084;qx,qz,res=quadrant(width/2);radius=.0588;layers=cross(width)
for sx,sz in [(-1,1),(1,1),(-1,-1),(1,-1)]:
    points=[(sx*qx+radius*math.cos(i*2*math.pi/28),sz*qz+radius*math.sin(i*2*math.pi/28)) for i in range(28)]
    assert all((x/rx)**2+(z/rz)**2<1 and abs(x)>width/2 and abs(z)>width/2 for x,z in points)
    layers.append((points,gold))
scope['export']('four_discs_cross',layers)
reports['four_discs_cross']={'cross_width':width,'quarter_center_metres':[qx,qz],'disc_radius_metres':radius,'disc_vertices':28,'axis_gap_residual':res,'polygons':len(layers)}
for pattern,report in reports.items():
    old['references'][pattern]['previous_usage']=old['references'][pattern]['usage']
    old['references'][pattern]['gold_polygons']=report['polygons']
old['references']['tetragrammatic_cross']['usage']='Original JPEG gold B glyphs traced at the R2 uniform physical scale, translated only; source cross replaced with shield-wide bars at the original width.'
old['references']['four_discs_cross']['usage']='R2 Icon Bearer emblem proportions: unchanged 28-sided discs and 58.8 mm radius; quarter centers relocated to the shield boundary, bars extended end-to-end at the original 84 mm width.'
old.update(request='Author requests cross arms end-to-end on the shield; move disks and Bs to fit, show preview, then resume game-ready sprites.',status='Requested R3 layout; preview then export authorized',layout=reports,face_probe_sha256=sha(HERE/'face_probe.json'),boundary={'outer_vertices':48,'half_width_metres':rx,'half_height_metres':rz},protected=old['protected']+' B glyphs are translated only; disk radius/polygon recipe unchanged.')
write(HERE/'edit_contract.json',old)
write(HERE/'layout_checks.json',reports)
(HERE/'sprite_config.candidate.json').write_bytes((HERE.parent/'patterns_round2/sprite_config.candidate.json').read_bytes())
print(json.dumps(reports,indent=2))
