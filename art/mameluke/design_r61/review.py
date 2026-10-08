"""Close under-shield lance carry, lance loadout only; approved motion untouched."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r61');O.mkdir(parents=True,exist_ok=True)
src=H.parent/'design_r60/probe.py';code=src.read_text();marker='# Compare the same full-draw native cameras before/after'
assert code.count(marker)==1;code=code.split(marker)[0]
needle='H=Path(__file__).resolve().parent;O=';assert code.count(needle)==1
code=code.replace(needle,f'H=Path({str(H)!r});O=')
old='D:/CodexArt/shcde-mameluke-design/design_r60';assert code.count(old)==1;code=code.replace(old,str(O).replace('\\','/'))
v={'__file__':str(src),'__name__':'mameluke_r61_base'};exec(compile(code,str(src),'exec'),v)
x=v['x'];g=v['g'];m=v['m'];rig=v['rig'];e=v['e'];env=v['env'];g['OUT']=O
shift=v['shift'];shift(.06)
lance=env['lance'];shield=m['by_name']['Mameluke_Seljuk_Eagle_Shield_R28'];family=env['targets']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
e['pose'](0,54,'stationary');shift(.06)
g['VIEWS']['back']=(Vector((0,0,1.55)),(-.55,-.83,-.2),4.25)
g['VIEWS']['back_close']=(Vector((0,0,2.15)),(-.55,-.83,-.12),2.25)
for view in ('side','back_close'):g['shoot'](O/'before'/f'hidden_{view}.png',view,512)
old_carry=m['carry'];original_enforce=env['original_enforce']
S=rig.matrix_world@rig.pose.bones['spine_03'].matrix
up=S.to_3x3().col[1].normalized();n=Vector((0,1,0));n=(n-up*n.dot(up)).normalized()
# Plane through the actual shield's inward surface, facing the armor. Preserve
# a diagonal carry, but remove its normal component so it cannot tilt outwards.
reference=(S@Matrix(env['fit']['source_rel'])).to_3x3().col[2].normalized()
axis=(reference-n*reference.dot(n)).normalized()
if axis.dot(up)<0:axis=-axis
lat=axis.cross(n).normalized();rot=Matrix((tuple(lat),tuple(n),tuple(axis))).transposed().to_4x4()
q,tr=g['surface'](shield);inner=min((Vector(p)-S.translation).dot(n) for p in q)
center=shield.matrix_world.translation.copy();center+=n*(inner-(center-S.translation).dot(n)-.009)
L=Matrix.Translation(center)@rot@Matrix.Translation((0,0,-1.6));rel=S.inverted()@L
shield_rel=S.inverted()@shield.matrix_world
m['r61_loadout']='lance'
def enforce():
    original_enforce()
    for ob in family:ob.hide_render=m['r61_loadout']!='lance'
def carry():
    old_carry();lance.matrix_world=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@rel
    lance['attachment_role']='R61 lance variant: diagonal under back shield, close to armor'
m['enforce']=enforce;m['carry']=carry
mount=dict(rel_spine=list(map(list,rel)),shield_rel_spine=list(map(list,shield_rel)),shaft_under_shield_inner_m=.009,axis_normal_dot=float(axis.dot(n)),tilt_from_spine_deg=float(axis.angle(up)*180/np.pi),lance_geometry_sha256=hashlib.sha256(np.array([p.co[:] for p in lance.data.vertices]).tobytes()).hexdigest(),previous_floating_carry_superseded=True,minor_contacts_allowed_by_author=True,source_hashes=env['frozen'])
(H/'mount.json').write_text(json.dumps(mount,indent=2))
print('## R61 under-shield mount',mount['tilt_from_spine_deg'],'degrees; 9 mm under inner face',flush=True)
e['pose'](0,54,'stationary');shift(.06)
for view in ('game','side','back','back_close'):g['shoot'](O/'proof'/f'lance_{view}.png',view,640)
m['r61_loadout']='sabre';enforce()
for view in ('side','back_close'):g['shoot'](O/'proof'/f'sabre_{view}.png',view,512)
m['r61_loadout']='lance'
checks=[];frames={}
def check(mode,aim,i):
    e['pose'](aim,i,mode);shift(.06)
    assert not lance.hide_render
    S=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    err=float(np.max(np.abs(np.array(S.inverted()@lance.matrix_world)-np.array(rel))))
    sh=float(np.max(np.abs(np.array(S.inverted()@shield.matrix_world)-np.array(shield_rel))))
    assert max(err,sh)<2e-6,'Carry is drifting'
    matrices={o.name:np.array(o.matrix_world).copy() for o in bpy.context.scene.objects}
    m['r61_loadout']='sabre';enforce();assert all(o.hide_render for o in family)
    assert all(np.array_equal(matrices[o.name],np.array(o.matrix_world)) for o in bpy.context.scene.objects),'Loadout hide changed geometry'
    m['r61_loadout']='lance';enforce();assert not lance.hide_render
    bt=g['mesh_tree'](lance)
    targets=[shield,m['by_name']['Mameluke_Dark_Metal_Lamellar_R8'],m['by_name']['Mameluke_Fitted_Tapered_Sash_R4'],m['by_name']['Mameluke_Lower_Helmet_R14'],m['by_name']['Cataphract_Varangian_Gloved_Hands_R2'],x['s']['flex'].obj,x['s']['flex'].string]
    hits={ob.name:len(bt.overlap(g['mesh_tree'](ob))) for ob in targets}
    return dict(mode=mode,aim=x['bank'].AIMS[aim][0],index=i,lance_visible_for_lance=True,lance_hidden_for_sabre=True,mount_error=err,shield_mount_error=sh,contacts={n:k for n,k in hits.items() if k},minor_clipping_tolerated=True)
for mode in ('stationary','riding'):
    for aim in range(8):
        for i in (0,18,36,54,63,81,99,117):checks.append(check(mode,aim,i))
    print('## R61 all-aim loadout/mount diagnostics',mode,flush=True)
    for i in range(0,120,3):
        checks.append(check(mode,0,i))
        for view in ('side','back'):
            p=O/'motion'/mode/view/f'{i:03d}.png';g['shoot'](p,view,384);frames[str(p)]=sha(p)
    print('## R61 complete close-carry shot rendered',mode,flush=True)
assert all(sha(p)==h for p,h in env['frozen'].items()),'Approved source changed'
assert mount['lance_geometry_sha256']==hashlib.sha256(np.array([p.co[:] for p in lance.data.vertices]).tobytes()).hexdigest(),'Lance geometry altered'
(H/'review_receipt.json').write_text(json.dumps(dict(mount=mount,checks=checks,frames=frames,author_review='pending',installed=False,scope='Only rigid lance mount and shooting loadout visibility; R60 60 mm bow-case placement retained. Actual finite contact counts disclosed, no zero-contact requirement or continuous clearance claim; Border Rider untouched.'),indent=2))
e['pose'](0,0,'riding');shift(.06)
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mameluke_R61_Lance_Under_Shield.blend'))
print('## R61 complete',len(checks),'loadout/mount samples',len(frames),'native frames',flush=True)
