"""Replay the sealed complete Cataphract medium lance thrust, without solving.

The recipient has identical rest/body/native-control matrices. Preserve its
original fists and left shield controls, stowed saber, materials and gear.
"""
from pathlib import Path
import sys,json,hashlib,math
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('D:/CodexArt/shcde-mameluke-design/design_r66');O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
INV=json.loads((H/'inventory.json').read_text(encoding='utf-8'))
for row in INV['scenes'].values():assert sha(row['path'])==row['sha256']
# Load only the already audited R63 assembly prefix. Its old posing, checks,
# drawing operation and render/export tail are not executed.
src=H.parent/'design_r63/melee.py';code=src.read_text(encoding='utf-8')
marker="cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())"
assert code.count(marker)==1;code=code.split(marker)[0]
a=code.index('# Restore original drawn sabre');b=code.index('def surface(ob):')
code=code[:a]+"sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']\nlance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];lance.hide_render=False\n\n"+code[b:]
ns={'__file__':str(src),'__name__':'mameluke_r66_assembly'}
exec(compile(code,str(src),'exec'),ns)
rig=ns['rig'];horse=ns['horse'];scene=ns['scene'];base=ns['base'];lance=ns['lance'];sabre=ns['sabre'];patch=ns['patch']
samples=np.load(H/'donor_samples.npz')
bone_names=INV['scenes']['donor']['sample_bones'];horse_names=INV['scenes']['donor']['horse_bones']
assert np.max(np.abs(np.array(ns['rig0'])-np.array(INV['scenes']['donor']['rig_world'])))<1e-6
old=json.loads((H.parent/'design_r63/source_inventory.json').read_text(encoding='utf-8'))
for n in bone_names:
    assert np.max(np.abs(np.array(old['donor']['bones'][n]['basis'])-np.array(base[n])))<1e-6,n
original_hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
mount=Matrix(INV['scenes']['recipient']['lance_hand_relative'])
grip=Vector(INV['scenes']['recipient']['palm_local'])
# Match the approved donor's proportional station, with the original hand
# socket/shaft orientation fixed. This changes attachment, never hand geometry.
STATION=3.2*(1.375/3.3)
mount.translation=grip-mount.to_3x3()@Vector((0,0,STATION))
lance.parent=None;lance.matrix_world=original_hand@mount
horse.animation_data_clear()
protected=ns['protected'];materials={m.name:ns['c'].material_hash(m) for m in bpy.data.materials}
rest_bones={n:[list(r) for r in b.matrix_local] for n,b in rig.data.bones.items()}
original_modes={n:b.rotation_mode for n,b in rig.pose.bones.items()}
finger_names=ns['finger_names'];left_names=[n for n in base if n.startswith('MAM_R19_')]
assert finger_names and left_names
FRAMES=100;FPS=40

def pose(f):
    f=f%FRAMES;t=f*2;i=int(t);j=min(i+1,200);a=t-i
    def interp(mats):
        la,qa,sa=Matrix(mats[i]).decompose();lb,qb,sb=Matrix(mats[j]).decompose()
        return Matrix.LocRotScale(la.lerp(lb,a),qa.slerp(qb,a),sa.lerp(sb,a))
    for n,m in base.items():rig.pose.bones[n].matrix_basis=m
    for k,n in enumerate(bone_names):rig.pose.bones[n].matrix_basis=interp(samples['basis'][:,k])
    for k,n in enumerate(horse_names):horse.pose.bones[n].matrix_basis=interp(samples['horse_basis'][:,k])
    rig.matrix_world=interp(samples['rig_world'])
    bpy.context.view_layer.update()
    lance.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount
    # Blender object TRS decomposition discards inherited matrix shear. At
    # source phase28.5 this displaced the station by11.15 micrometres. Re-seat
    # the intact prop at the fixed palm after decomposition; no hand changes.
    bpy.context.view_layer.update()
    hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
    # No second matrix assignment: that would decompose orientation again.
    assert lance.parent is None
    lance.location+=(hand@grip)-(lance.matrix_world@Vector((0,0,STATION)))
    ns['update_patch']();bpy.context.view_layer.update()

def surface(ob):return ns['surface'](ob)

# Every visible selected part is included; intentional shaft/hand contact is
# checked against its calibrated fixed grip, not rejected as an intersection.
targets=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=lance and
    (o==ns['body'] or o==patch or o.name=='Mameluke_Dark_Metal_Lamellar_R8' or
     o.name=='Mameluke_Seljuk_Eagle_Shield_R28' or 'Quarter_Armor' in o.name or
     'Helmet_R14' in o.name or 'Saddle' in o.name or o.name=='Male_Peasant_Arms' or
     'Boot' in o.name or 'Pants' in o.name)]
assert len(targets)>=8

def checks(f):
    report=ns['guard'].inspect(rig)
    failures=[v for v in report['failures'] if v!='rest elbow too high']
    q,t=surface(lance);tree=BVHTree.FromPolygons([Vector(v) for v in q],t,all_triangles=True)
    hits={}
    for ob in targets:
        oq,ot=surface(ob);pairs=tree.overlap(BVHTree.FromPolygons([Vector(v) for v in oq],ot,all_triangles=True))
        if pairs:hits[ob.name]=len(pairs)
    actual=lance.matrix_world@Vector((0,0,STATION));expected=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@grip
    finger_err=max(float(np.max(np.abs(np.array(base[n])-np.array(rig.pose.bones[n].matrix_basis)))) for n in finger_names)
    left_err=max(float(np.max(np.abs(np.array(base[n])-np.array(rig.pose.bones[n].matrix_basis)))) for n in left_names)
    # Donor equality makes accidental wrist/shoulder remapping observable.
    index=int(round((f%FRAMES)*2))
    donor_error=max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-samples['basis'][index,k]))) for k,n in enumerate(bone_names))
    native={}
    for label,name in ns['ctl'].items():
        con=rig.pose.bones[name].constraints.get('Cataphract anatomical bounds')
        if con:
            vals=rig.pose.bones[name].rotation_euler
            if any(v<getattr(con,'min_'+axis)-1e-5 or v>getattr(con,'max_'+axis)+1e-5 for axis,v in zip('xyz',vals)):native[label]='control outside original constraints'
    row=dict(frame=f,native_arm_guard_failures=failures,control_failures=native,lance_surface_intersections=hits,
        grip_drift_mm=(actual-expected).length*1000,finger_basis_error=finger_err,left_control_basis_error=left_err,
        donor_basis_error=donor_error,shaft_station_fraction=STATION/3.2,finite=bool(np.isfinite(q).all()),
        hand=list(actual),tip=list(lance.matrix_world@Vector((0,0,3.2))))
    if not (row['finite'] and row['grip_drift_mm']<.01 and finger_err<1e-6 and left_err<1e-6 and donor_error<2e-5 and not native):
        (H/'failed_preservation_row.json').write_text(json.dumps(row,indent=2),encoding='utf-8')
        raise AssertionError(row)
    return row

def check_all():
    rows=[]
    for f in np.arange(0,100.5,.5):
        pose(float(f));rows.append(checks(float(f)))
        if f%20==0:print('## R66 checked',f,flush=True)
    fail=[r for r in rows if r['native_arm_guard_failures'] or r['control_failures'] or r['lance_surface_intersections']]
    result=dict(action='medium_lance_thrust',period_frames=FRAMES,fps=FPS,checks=rows,failed_samples=fail,
        recipe_sha256=sha(Path(__file__)),donor_samples_sha256=sha(H/'donor_samples.npz'),
        source_approval=INV['approval'],protected_meshes=protected,protected_materials=materials,rest_bones=rest_bones,
        original_finger_bones=finger_names,original_left_controls=left_names,selected_surfaces=[o.name for o in targets],
        author_review='pending',installed=False,
        limitations='Discrete source-relative native controls, torso enclosure and selected triangle crossings; not continuous clearance or universal anatomical certification. Plain lance only; pennon/tassel variants not validated.')
    (H/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R66 full check',len(rows),'failed',len(fail),flush=True)
    assert not fail,[(r['frame'],r['native_arm_guard_failures'],r['lance_surface_intersections']) for r in fail]
    verify_preservation()
    return result

def verify_preservation():
    for n,digest in protected.items():assert ns['c'].mesh_hash(bpy.data.objects[n])==digest,n
    for n,digest in materials.items():assert ns['c'].material_hash(bpy.data.materials[n])==digest,n
    assert all(np.max(np.abs(np.array(rig.data.bones[n].matrix_local)-np.array(m)))<1e-7 for n,m in rest_bones.items())
    for row in INV['scenes'].values():assert sha(row['path'])==row['sha256']

VIEWS={'right':((-.20,-.18,1.4),(1,0,-.16),5.0),
       'front_right':((-.20,-.18,1.4),(.72,.7,-.24),5.0),
       'front':((-.20,-.18,1.4),(0,1,-.16),5.0),
       'arm':((-.28,-.18,1.86),(1,.15,-.14),1.65)}

def render(mode='probe',frames=None):
    cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
    ns['rs'].setup_render(cfg,8);ns['rs'].setup_lights(cfg,'hoplite-b')
    scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
    cam=ns['gk'].ensure_camera('Mameluke_R66_Lance_Thrust')
    if frames is None:frames=[0,10,24,32,40,50,70,98] if mode=='probe' else list(range(0,FRAMES,2))
    views=ns['OPT'].get('views','right+front_right+arm').split('+')
    bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];saved=bow.data
    pre={k:set(b.name for b in getattr(bpy.data,k)) for k in ('meshes','materials','images')}
    ns['rb'].use_model(bow,'bow','cavalry')
    for f in frames:
        pose(f)
        for v in views:
            target,d,ortho=VIEWS[v];ns['gk'].aim_camera(cam,Vector(target),d,ortho)
            folder=O/mode/v;folder.mkdir(parents=True,exist_ok=True)
            ns['gk'].render_png(cam,folder/f'p{f:03d}.png',(540,540))
        print('## R66 render',mode,f,flush=True)
    bow.data=saved
    for kind in pre:
        blocks=getattr(bpy.data,kind)
        for b in [b for b in blocks if b.name not in pre[kind] and 'gear_model' in b]:blocks.remove(b)
    verify_preservation()

if __name__=='__main__':
    mode=ns['MODE'];check_all()
    if mode!='check':render(mode)
