"""Native bounded bow-case flank fitting; approved shot/body/horse preserved."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r60');O.mkdir(parents=True,exist_ok=True)
source=H.parent/'design_r59/review.py';code=source.read_text()
marker='checks=[];frames={};indices='
assert code.count(marker)==1
code=code.split(marker)[0]
needle='H=Path(__file__).resolve().parent';assert code.count(needle)==1
code=code.replace(needle,f'H=Path({str(H)!r})')
old="D:/CodexArt/shcde-mameluke-design/design_r59";assert code.count(old)==1
code=code.replace(old,str(O).replace('\\','/'))
env={'__file__':str(source),'__name__':'mameluke_r60_shooting_base'};exec(compile(code,str(source),'exec'),env)
x=env['x'];g=env['g'];m=env['m'];rig=env['rig'];e=env['e'];g['OUT']=O
case=m['by_name']['Mameluke_R38_Curved_Leather_Bow_Case'];lip=m['by_name']['Mameluke_R38_Bow_Case_Rolled_Lip']
straps=[m['by_name']['Mameluke_R38_Kit_Suspension_'+str(i)] for i in (2,3)]
e['pose'](0,0,'stationary')
parts=(case,lip);basis={ob:ob.matrix_basis.copy() for ob in parts}
parent_frames={ob:ob.matrix_world@ob.matrix_basis.inverted() for ob in parts}
surface=g['surface'](case)[0]
axis=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_3x3().col[0].normalized()
center=Vector(surface.mean(0));horsecenter=Vector(g['surface'](g['horse_mesh'])[0].mean(0))
if (center-horsecenter).dot(axis)>0:axis=-axis
steps={ob:parent_frames[ob].inverted().to_3x3()@axis for ob in parts}
curve_points={ob:[p.co.copy() for p in ob.data.splines[0].points] for ob in straps}
curve_steps={ob:ob.matrix_world.inverted().to_3x3()@axis for ob in straps}
def shift(distance):
    for ob in parts:ob.matrix_basis=Matrix.Translation(steps[ob]*distance)@basis[ob]
    for ob in straps:
        points=ob.data.splines[0].points
        for j,(point,oldp) in enumerate(zip(points,curve_points[ob])):
            v=Vector(oldp[:3])+curve_steps[ob]*(distance*j/(len(points)-1));point.co=(*v,oldp.w)
    bpy.context.view_layer.update()

def targets():
    armor=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and ('Quarter_Armor' in o.name or o==x['patch'])]
    fixed=[g['horse_mesh']]+[m['by_name'][n] for n in ('Mameluke_Dark_Metal_Lamellar_R8','Byzantine_Mail_Front_Slit_Liner','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Mameluke_R38_Matching_Sabre_Scabbard')]
    return list(dict.fromkeys(armor+fixed))
def measure(trees=None):
    obs=targets();trees=trees or {o:g['mesh_tree'](o) for o in obs}
    ctree=g['mesh_tree'](case);ltree=g['mesh_tree'](lip)
    pairs={o.name:len(ctree.overlap(trees[o]))+len(ltree.overlap(trees[o])) for o in obs}
    q,tr=g['surface'](case);ht=trees[g['horse_mesh']]
    distances=[ht.find_nearest(Vector(v))[3] for v in q]
    return dict(contacts={n:v for n,v in pairs.items() if v},horse_distance_min_m=float(min(distances)),horse_distance_median_m=float(np.median(distances)))

# Compare the same full-draw native cameras before/after; no post-pixel fixes.
e['pose'](0,54,'stationary');shift(0)
for view in ('game','side'):g['shoot'](O/'before'/f'stationary_{view}.png',view,640)
native=g['surface'](case)[0];trees={ob:g['mesh_tree'](ob) for ob in targets()}
trials=[]
for mm in range(0,141,10):
    shift(mm/1000);row=dict(shift_mm=mm,**measure(trees));trials.append(row)
    print('## R60 inward trial',mm,row,flush=True)
(H/'fit_probe.json').write_text(json.dumps(dict(trials=trials,inward_axis_reference=list(axis),source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),scope='Rigid bow case/lip, suspension 2/3 endpoints only; native fixed full-draw fit probe'),indent=2))
shift(0)
clear=[r for r in trials if r['shift_mm']>0 and not r['contacts']]
assert clear,'No closer rigid case placement clears current equipped pose'
# Try 60 mm closer if available, otherwise the largest clear move <=60 mm.
eligible=[r for r in clear if r['shift_mm']<=60]
assert eligible,'No bounded modest inward move clears current outfit'
selected=max(eligible,key=lambda r:r['shift_mm']);d=selected['shift_mm']/1000
checks=[]
for mode in ('stationary','riding'):
    for aim,(name,*_) in enumerate(x['bank'].AIMS):
        for i in (0,18,36,54,63,81,99,117):
            shift(0);e['pose'](aim,i,mode);baseline=measure()
            shift(d);after=measure()
            row=dict(mode=mode,aim=name,index=i,before=baseline,after=after);checks.append(row)
            # Preserve inherited contacts explicitly; never add a new crossing.
            introduced={n:v for n,v in after['contacts'].items() if v>baseline['contacts'].get(n,0)}
            assert not introduced,('Introduced bow-case crossing',row,introduced)
            assert env['lance'].hide_render
    print('## R60 all aim probes clear',mode,flush=True)
for mode in ('stationary','riding'):
    e['pose'](0,54,mode);shift(d)
    for view in ('game','side'):g['shoot'](O/'after'/f'{mode}_{view}.png',view,640)
(H/'candidate_receipt.json').write_text(json.dumps(dict(shift_mm=d*1000,checks=checks,parts=[o.name for o in parts],straps=[o.name for o in straps],lance_hidden=True,author_review='pending',installed=False),indent=2))
e['pose'](0,0,'riding');shift(d)
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mameluke_R60_Bow_Case_Flank.blend'))
print('## R60 fitting candidate',d*1000,'mm closer;',len(checks),'equipped aim/phase probes',flush=True)
