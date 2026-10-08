"""Replay the approved Varangian R7 cut on the Icon Bearer's native rig.

Full body and right arm come from the donor, not a new hand-authored swing.
The left arm uses the original equipped standard carry on the donor phase map.
Geometry, original finger poses and both rigid palm attachments are protected.
"""
import argparse, bpy, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Matrix
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/tools'))
import anim_cookbook as ac
SOURCE = Path('D:/CodexArtReviews/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend')
DONOR = ROOT / 'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7_body.blend'
ap=argparse.ArgumentParser();ap.add_argument('--revision',choices=('1','2','3','4'),default='4')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT = Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r'+args.revision)
HERE = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE) == '8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
assert sha(DONOR) == '7bf91516c9bc5af71e849107341d95d682ecf7658faa89a45d592b632495ddb9'
OUT.mkdir(parents=True, exist_ok=True)
BODY = OUT / (OUT.name + '_INPUT.blend')
assert not BODY.exists(), 'Preserve each candidate; use a new revision.'
def frame(f):
    bpy.context.scene.frame_set(math.floor(f), subframe=f % 1)
    bpy.context.view_layer.update()
def snap(r): return {n: p.matrix_basis.copy() for n, p in r.pose.bones.items()}
bpy.ops.wm.open_mainfile(filepath=str(DONOR), load_ui=False)
r = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ac.play(r, bpy.data.actions['Varangian_Horizontal_Body_Drive_R7'])
rest = {b.name: (b.parent.name if b.parent else None, b.matrix_local.copy()) for b in r.data.bones}
donor = {}
for i in range(361):
    f = 25 + i / 8
    frame(f); donor[f] = snap(r)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert len(rest) == len(rig.data.bones) == 65
assert all(rest[b.name][0] == (b.parent.name if b.parent else None) and
           np.max(np.abs(np.array(rest[b.name][1]) - np.array(b.matrix_local))) < 1e-7 for b in rig.data.bones), 'Native rest rig mismatch'
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = m.show_render = False
source_action = bpy.data.actions['IB_R82_Restrained_Forearm_Roll']
ac.play(rig, source_action); frame(1); basis = snap(rig)
chest0 = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix).copy()
fast_names = ['IB_Mantle_Clasp', 'IB_Mantle_Fastening_-1', 'IB_Mantle_Fastening_1']
fast0 = {n: bpy.data.objects[n].matrix_world.copy() for n in fast_names}
props = {n: np.array(bpy.data.objects[n].matrix_basis).tolist() for n in ('IB_Spathion', 'IB_R64_Standard_Palm_Socket')}
def sha_geom(o): return hashlib.sha256(np.array([v.co[:] for v in o.data.vertices], dtype='<f4').tobytes()).hexdigest()
geometry = {o.name: sha_geom(o) for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render}
protected_rest = {b.name: np.array(b.matrix_local).tolist() for b in rig.data.bones}
fingers = [n for n in basis if n.startswith(('thumb', 'index', 'middle', 'ring', 'pinky'))]
left = ['clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l']
CHEST_REST_INVERSE=rig.data.bones['spine_03'].matrix_local.inverted()
# Named corresponding phases, not a guessed uniform clock on the old clip.
map_knots = [(25,61), (41.47424265979264,117), (45.74708892950251,124),
             (47.112803871180276,136), (61.666666666666664,205), (70,205)]
def source_time(t):
    a,b = next(((a,b) for a,b in zip(map_knots,map_knots[1:]) if t <= b[0]), (map_knots[-2],map_knots[-1]))
    return a[1] + (b[1]-a[1]) * (t-a[0])/(b[0]-a[0])
carry = {}; carry_world = {}; source_chest = {}
for t in donor:
    frame(source_time(t)); carry[t] = {n: rig.pose.bones[n].matrix_basis.copy() for n in left}
    carry_world[t] = rig.pose.bones['upperarm_l'].matrix.copy()
    source_chest[t] = rig.pose.bones['spine_03'].matrix.copy()
def adapted(t):
    p = {n: m.copy() for n,m in donor[t].items()}
    p.update(carry[t]); p.update({n: basis[n] for n in fingers})
    if args.revision!='1':
        # Donor's evaluated keys contain up to .0253% numerical scale drift
        # (length_diagnosis.json). Keep native fixed segment lengths; no rig
        # rescaling or finger edit. Rotation/location remain the donor pose.
        for n,m in list(p.items()):
            if n not in fingers:p[n]=Matrix.LocRotScale(m.translation,m.to_quaternion().normalized(),Vector((1,1,1)))
    return p
def fit_carry(t,p):
    # Transport the entire original occupied arm at the new shoulder, following
    # chest YAW. Donor trunk tilt must not tip the long pole through the floor.
    # Native forearm/wrist/finger bases remain untouched, no hand-only shortcut.
    if args.revision=='1':return p
    for n,pb in rig.pose.bones.items():pb.matrix_basis=p[n]
    bpy.context.view_layer.update()
    if args.revision=='4':
        # Spine bone Y runs up the spine, NOT anatomical forward. Projecting
        # that nearly vertical axis made the R2/R3 arm yaw flip near recovery.
        # Use the posed/rest-relative delta on semantic anatomical forward.
        old=(source_chest[t] @ CHEST_REST_INVERSE).to_quaternion() @ Vector((0,-1,0))
        new=(rig.pose.bones['spine_03'].matrix @ CHEST_REST_INVERSE).to_quaternion() @ Vector((0,-1,0))
        assert Vector((old.x,old.y,0)).length>.8 and Vector((new.x,new.y,0)).length>.8,('Ambiguous semantic forward',t)
    else:
        old=source_chest[t].to_quaternion() @ Vector((0,-1,0))
        new=rig.pose.bones['spine_03'].matrix.to_quaternion() @ Vector((0,-1,0))
    yaw=math.atan2(new.y,new.x)-math.atan2(old.y,old.x)
    upper=rig.pose.bones['upperarm_l'];desired=Matrix.Rotation(yaw,4,'Z') @ carry_world[t]
    upper.matrix=Matrix.LocRotScale(upper.head.copy(),desired.to_quaternion(),upper.matrix.to_scale())
    bpy.context.view_layer.update()
    if args.revision in ('3','4'):
        # The shorter, loaded donor stance lowers the occupied shoulder as well
        # as tilting it. Raise the actual wrist 20cm with a coupled two-link arm
        # solve; keep its whole original grasp orientation and original fingers.
        # A constant lift avoids a hard-clamped per-frame floor correction.
        u,l,h=(rig.pose.bones[n] for n in ('upperarm_l','lowerarm_l','hand_l'))
        s,e,w=u.head.copy(),l.head.copy(),h.head.copy()
        H=h.matrix.copy();target=w+rig.matrix_world.inverted().to_3x3() @ Vector((0,0,.20))
        a,b=(e-s).length,(w-e).length;v=target-s;d=v.length
        assert abs(a-b)+.001<d<a+b-.001,('Unreachable occupied hand',t,d,a,b)
        axis=v.normalized();plane=e-s-axis*(e-s).dot(axis)
        assert plane.length>.005,('Degenerate native elbow plane',t)
        plane.normalize();x=(a*a-b*b+d*d)/(2*d)
        elbow=s+axis*x+plane*math.sqrt(max(0,a*a-x*x))
        for n,goal in (('upperarm_l',elbow),('lowerarm_l',target)):
            pb=rig.pose.bones[n];head=pb.head.copy()
            q=(pb.tail-head).rotation_difference(goal-head)
            pb.matrix=Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
            bpy.context.view_layer.update()
        H.translation=h.head.copy();h.matrix=H
        bpy.context.view_layer.update()
    return snap(rig)
from mathutils import Vector
entry = fit_carry(25,adapted(25))
rig.animation_data.action = None
for n in fast_names:
    bpy.data.objects[n].animation_data_clear(); bpy.data.objects[n].rotation_mode = 'QUATERNION'
PFX = 'IB_Varangian_Cut_R'+args.revision+'_'
A0,A1,END = 85,130,190
keys = {}; fk = {n: {} for n in fast_names}; last = {}; rows=[]
smooth = lambda u: (lambda x:x*x*x*(10-15*x+6*x*x))(min(1,max(0,u)))
def blend(a,b,w):
    p={}
    for n in a:
        la,qa,sa = a[n].decompose(); lb,qb,sb = b[n].decompose()
        qb.make_compatible(qa); p[n]=Matrix.LocRotScale(la.lerp(lb,w),qa.slerp(qb,w),sa.lerp(sb,w))
    return p
times=([1+i/8 for i in range((END-1)*8+1)] if args.revision!='4' else
       sorted(set([1+i/2 for i in range(97)]+[84.0]+[A0+i/8 for i in range((A1-A0)*8+1)]+[float(END)])))
for i,f in enumerate(times):
    if f < A0: p=blend(basis,entry,smooth((f-25)/24))
    elif f <= A1: p=fit_carry(25+f-A0,adapted(25+f-A0))
    else: p=entry
    for n,pb in rig.pose.bones.items(): pb.matrix_basis = p[n]
    bpy.context.view_layer.update()
    for n,pb in rig.pose.bones.items():
        pb.rotation_mode='QUATERNION'; q=pb.rotation_quaternion.copy().normalized()
        if n in last:q.make_compatible(last[n])
        last[n]=q.copy()
        for field,vv in (('rotation_quaternion',q),('location',pb.location),('scale',pb.scale)):
            for j,v in enumerate(vv):keys.setdefault((f'pose.bones["{n}"].{field}',j),[]).extend((f,float(v)))
    D=(rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted()
    for n in fast_names:
        o=bpy.data.objects[n];o.matrix_world=D @ fast0[n]
        for field in ('location','rotation_quaternion','scale'):
            for j,v in enumerate(getattr(o,field)):fk[n].setdefault((field,j),[]).extend((f,float(v)))
    if A0 <= f <= A1 and (f*2)%1 == 0:
        std=bpy.data.objects['IB_Icon_Standard'];rows.append({'frame':f,'donor_frame':25+f-A0,
            'standard_min_z_m':min((std.matrix_world @ v.co).z for v in std.data.vertices),
            'right_hand_world':list((rig.matrix_world @ rig.pose.bones['hand_r'].matrix).translation)})
new=ac.write_keys(PFX+'Horizontal_Drive',rig,keys);new.use_fake_user=True
for n in fast_names:ac.write_keys(PFX+n,bpy.data.objects[n],fk[n]).use_fake_user=True
assert all(sha_geom(bpy.data.objects[n]) == h for n,h in geometry.items())
assert props == {n:np.array(bpy.data.objects[n].matrix_basis).tolist() for n in props}
sc.frame_start,sc.frame_end,sc.render.fps=A0,A1,30;frame(A0)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(BODY),compress=True)
(OUT/'executed_body_recipe.py').write_text(Path(__file__).read_text(encoding='utf-8'),encoding='utf-8')
rep={'stage':'body','prefix':PFX,'source_scene':SOURCE.name,'source_sha256':sha(SOURCE),
     'donor_scene':DONOR.relative_to(ROOT).as_posix(),'donor_sha256':sha(DONOR),
     'approved_donor_complete_sha256':'f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520',
     'donor_action':'Varangian_Horizontal_Body_Drive_R7','donor_author_words':'Excellent! Next?',
     'body_file':BODY.name,'body_sha256':sha(BODY),'action':new.name,'oneshot':True,
     'protected_geometry':geometry,'protected_rest':protected_rest,'protected_fingers':{n:np.array(basis[n]).tolist() for n in fingers},'protected_props':props,
     'frames':{'walk':[A0,END],'review':[A0,A1],'action':[A0,A1],'cycle_frames':0,'fps':30,
         'phase_frames':[A0+(45)*j/23 for j in range(24)]},
     'native_rest_match_bones':65,'left_carry_phase_map':map_knots,'sample_rows':rows,
     'revision':args.revision,'left_carry_fit':'raw native bases (rejected floor intrusion)' if args.revision=='1' else 'Original occupied whole arm at new shoulder, chest yaw only; restore constant native segment scale after measured donor numerical drift. R3 lifts actual wrist20cm with fixed-length two-link arm solve and preserved whole original grasp orientation, native elbow plane/fingers.',
     'human_provenance':'Quaternius CC0 UAL2 Sword_Regular_A and recovery via approved Icon R82, then approved Varangian R7 body drive. This adaptation preserves donor body/right-arm local motion and uses original Icon occupied left-arm carry.',
     'state':'PROPOSED_BODY','author_review':'pending','installed':False}
(OUT/'body_receipt.json').write_text(json.dumps(rep,indent=1),encoding='utf-8')
(HERE/'body_receipt.json').write_text(json.dumps(rep,indent=1),encoding='utf-8')
assert sha(SOURCE)==rep['source_sha256'] and sha(DONOR)==rep['donor_sha256']
print('## Icon Varangian cut body saved',sha(BODY), 'pole range',min(r['standard_min_z_m'] for r in rows),flush=True)
