"""R26 arm-driven dig entry with unchanged contact orientation. Run on approved p14.blend, never the rejected stroke.

blender -b ../dig_r20/out/key/p14.blend -P build_cycle.py -- [--scan | --build]
All generated scenes/reports are in out/. The source file is never saved.
"""
import bpy, bmesh, sys, json, math, hashlib
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
from arm_solver import ArmSolver
from contact_path import contact_matrix,scalar_at
P = json.loads((H/'cycle.json').read_text())
K = json.loads((H/P['baseline_dump']).resolve().read_text())
OUT = H/'out'; OUT.mkdir(exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; pb = rig.pose.bones; W = rig.matrix_world.copy()
shovel = bpy.data.objects['B3_Shovel']; soil = bpy.data.objects['B3_Soil_Lump']
shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']
BASE = {n: Matrix(m) for n,m in K['basis'].items()}
T0 = Matrix(K['shovel']); G = {s: Matrix(K['hand_rel'][s]) for s in 'lr'}
R0 = T0.to_3x3().normalized(); TIP0 = Vector(K['tip'])
pitch0 = math.asin(-R0.col[2].z)
az0 = math.atan2(R0.col[2].x, -R0.col[2].y)
soil_rel = T0.inverted() @ Matrix(K['soil'])
shield_mount = (W @ pb['spine_02'].matrix).inverted() @ shield.matrix_world
shield.parent = None
foot_M = {s:(W @ pb['foot_'+s].matrix).copy() for s in 'lr'}
base_up = {s:(W @ pb['upperarm_'+s].matrix).copy() for s in 'lr'}
base_E = {s:(W @ pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
base_knee = {s:(W @ pb['calf_'+s].matrix).translation.copy() for s in 'lr'}
base_head = (W @ pb['Head'].matrix).copy()
base_eye = base_head @ Vector((0,0.09,0))
gaze_local = base_head.to_3x3().inverted() @ (TIP0-R0.col[2]*.12-base_eye).normalized()
for b in pb: b.rotation_mode='QUATERNION'
solver = ArmSolver(rig, K, minimum_clearance={'torso':.02,'shield':.05})
# Keep native interpolated wrists inside the original limits, never widen them.
solver.selection_interior_margin_deg=P.get('solver_interior_margin_deg',0.0)

def heads(names):
    bpy.context.view_layer.update()
    return {n:(W @ pb[n].matrix).translation.copy() for n in names}

def rotate(name, q):
    M = W @ pb[name].matrix; pivot = M.translation.copy()
    pb[name].matrix = W.inverted() @ (Matrix.Translation(pivot) @ q.to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ M)
    bpy.context.view_layer.update()

def world_rot(name, axis, deg): rotate(name, Quaternion(axis, math.radians(deg)))

def sample(t):
    """Monotone cubic Hermite scalar channels: continuous speed, no artificial holds."""
    ks=P['knots']; i=next((i for i in range(len(ks)-1) if t<=ks[i+1]['t']), len(ks)-2)
    a,b=ks[i:i+2]; dt=b['t']-a['t']; u=max(0,min(1,(t-a['t'])/dt))
    def field(k,name,j=None):
        if name=='lower_socket':
            # The lever keeps its lower support point fixed. Adjacent phases
            # ease into and away from that fulcrum rather than translating both
            # ends of the tool with the torso.
            ref=next(q for q in ks if q['phase']=='shove') if k['phase']=='lever' else k
            return float((tool_from_tip(ref) @ G['l']).translation[j])
        return float(k[name][j] if j is not None else k[name])
    def value(name,j=None):
        vals=[field(k,name,j) for k in ks]
        slopes=[(vals[q+1]-vals[q])/(ks[q+1]['t']-ks[q]['t']) for q in range(len(ks)-1)]
        def tangent(q):
            if q==0 or q==len(ks)-1: return 0.0
            l,r=slopes[q-1:q+1]
            return 0.0 if l*r<=0 else 2*l*r/(l+r)
        m0,m1=tangent(i),tangent(i+1)
        return (2*u**3-3*u*u+1)*vals[i]+(u**3-2*u*u+u)*dt*m0+(-2*u**3+3*u*u)*vals[i+1]+(u**3-u*u)*dt*m1
    row={name:value(name) for name in ('pitch','yaw','roll','lean','drop','forward','shift','turn','shoulder_l','shoulder_r','shoulder_drop_l','shoulder_drop_r')}
    row['slide_l']=scalar_at(ks,t,'slide_l')
    # Delay the left girdle through the source sleeve/armor join, preserving
    # the same tool, underhand axial contact and stationary torso.
    if P.get('left_timing_corrections'):
        timing=P['left_timing_corrections']
        row['shoulder_l']=max(0.0,row['shoulder_l']-scalar_at(timing,t,'protraction'))
        row['shoulder_drop_l']=max(0.0,row['shoulder_drop_l']-scalar_at(timing,t,'depression'))
    if all('arm_thrust' in k for k in ks):
        row['arm_thrust']=value('arm_thrust')
    if all('elbow_guide_r' in k for k in ks):
        row['elbow_guide_r']=Vector([value('elbow_guide_r',j) for j in range(3)])
    row['tip']=Vector([value('tip',j) for j in range(3)]); row['phase']=a['phase']; row['t']=t
    if P.get('tool_control')=='lower_socket':
        row['lower_socket']=Vector([value('lower_socket',j) for j in range(3)])
        row['tip']=tool_transform(row) @ Vector((0,0,1.3))
    if t<1e-8 or t>P['duration']-1e-8: row['tip']=TIP0.copy(); row['pitch']=math.degrees(pitch0)
    return row

def tool_from_tip(p):
    pitch=math.radians(p['pitch']); az=az0+math.radians(p['yaw'])
    z=Vector((math.sin(az)*math.cos(pitch),-math.cos(az)*math.cos(pitch),-math.sin(pitch)))
    x=z.cross(Vector((0,0,1))).normalized(); y=z.cross(x)
    # Rigid shaft roll moves the shovel and both unchanged contact matrices together.
    # It is never a separate hand rotation or a regrip.
    roll=Matrix.Rotation(math.radians(p.get('roll',0.0)),4,'Z')
    M=Matrix((x,y,z)).transposed().to_4x4() @ roll; M.translation=Vector(p['tip'])-z*1.3
    return M

def tool_transform(p):
    M=tool_from_tip(p)
    if P.get('tool_control')=='lower_socket' and 'lower_socket' in p:
        M.translation=p['lower_socket']-M.to_3x3() @ G['l'].translation
    return M

def plant_leg(s):
    up,lo,en=['thigh_'+s,'calf_'+s,'foot_'+s]
    for n in (up,lo,en): pb[n].matrix_basis=Matrix()
    h=heads([up,lo,en]); S,E0,F=h[up],h[lo],h[en]
    a,b=(E0-S).length,(F-E0).length; target=foot_M[s].translation
    d=(target-S).length
    if d>=a+b-1e-5 or d<=abs(a-b)+1e-5: raise ValueError('unreachable planted foot '+s)
    u=(target-S).normalized(); pole=base_knee[s]-S
    v=(pole-u*pole.dot(u)).normalized(); x=(a*a+d*d-b*b)/(2*d)
    E=S+u*x+v*math.sqrt(max(0,a*a-x*x))
    rotate(up,(E0-S).rotation_difference(E-S))
    h=heads([lo,en]); ax=(E-S).normalized()
    c1=h[en]-h[lo]; c2=target-E
    c1-=ax*c1.dot(ax); c2-=ax*c2.dot(ax)
    if c1.length>1e-6 and c2.length>1e-6: rotate(up,c1.normalized().rotation_difference(c2.normalized()))
    h=heads([lo,en]); rotate(lo,(h[en]-h[lo]).rotation_difference(target-h[lo]))
    M=foot_M[s].copy(); M.translation=(W @ pb[en].matrix).translation
    pb[en].matrix=W.inverted() @ M
    bpy.context.view_layer.update()
    bend=math.degrees((E-S).angle(target-E))
    if not 4<bend<135: raise ValueError('knee range '+s+str(bend))
    return bend

def body(p, legs=True):
    for n,M in BASE.items(): pb[n].matrix_basis=M
    bpy.context.view_layer.update()
    turn=-20+p['turn']; side=Vector((math.cos(math.radians(turn)),math.sin(math.radians(turn)),0))
    world_rot('pelvis',Vector((0,0,1)),p['turn'])
    for n,share in [('pelvis',.70),('spine_01',.12),('spine_02',.10),('spine_03',.08)]: world_rot(n,side,p['lean']*share)
    M=W @ pb['pelvis'].matrix; M.translation+=Vector((p['shift'],p['forward'],-p['drop']))
    pb['pelvis'].matrix=W.inverted() @ M; bpy.context.view_layer.update()
    for s in 'lr':
        world_rot('clavicle_'+s,Vector((-math.sin(math.radians(turn)),math.cos(math.radians(turn)),0)),(1 if s=='l' else -1)*p['shoulder_drop_'+s])
        world_rot('clavicle_'+s,Vector((0,0,1)),(-1 if s=='l' else 1)*p['shoulder_'+s])
    if legs: knee={s:plant_leg(s) for s in 'lr'}
    else: knee={}
    shield.matrix_world=W @ pb['spine_02'].matrix @ shield_mount
    bpy.context.view_layer.update()
    return knee

def tree(name):
    o=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get()); me=o.to_mesh()
    tr=BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices],[list(q.vertices) for q in me.polygons])
    o.to_mesh_clear(); return tr

def torso_envelope():
    """Closed conservative hull; clothing's inner/edge face normals are not containment."""
    o=bpy.data.objects['Byzantine_Quilted_Cuirass'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=o.to_mesh(); bm=bmesh.new()
    for v in me.vertices: bm.verts.new(o.matrix_world @ v.co)
    o.to_mesh_clear()
    bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    tr=BVHTree.FromPolygons([v.co.copy() for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces])
    bm.free(); return tr

def clearance_factory():
    torso=torso_envelope(); sh=tree(shield.name)
    def minimum(tr,pts,signed=False):
        values=[]
        for p in pts:
            hit=tr.find_nearest(p)
            if hit:
                co,no,idx,d=hit; values.append(d if not signed or (p-co).dot(no)>=0 else -d)
        return min(values,default=9)
    def check(s,S,E,Wr):
        # Omit shoulder anchor embedded in clothing. Probe elbow and distal arm surfaces.
        pts=[S.lerp(E,t) for t in (.65,.85,1)]+[E.lerp(Wr,t) for t in (.2,.5,.8)]
        return {'torso':minimum(torso,pts,True),'shield':minimum(sh,pts)}
    return check

def look_at(p,T):
    target=p['tip']-T.to_3x3().col[2]*.12
    M=W @ pb['Head'].matrix; eye=M @ Vector((0,.09,0))
    expected=M.to_3x3().normalized() @ gaze_local
    q=expected.rotation_difference((target-eye).normalized())
    total=min(q.angle,math.radians(28))
    rotate('neck_01',Quaternion(q.axis,total*.45))
    rotate('Head',Quaternion(q.axis,total*.55))
    M=W @ pb['Head'].matrix; eye=M @ Vector((0,.09,0))
    return math.degrees((M.to_3x3().normalized() @ gaze_local).angle(target-eye))

def pose(t, previous=None, legs=True):
    p=sample(t)
    if P.get('body_locked_cycle') or (P.get('body_locked_entry') and 0<t<=P['drive_time']):
        if any(abs(p[n])>1e-8 for n in ('lean','drop','forward','shift','turn')):
            raise ValueError('Arm shove cannot use root/spine movement during entry')
    if t<1e-8 or t>P['duration']-1e-8:
        for n,M in BASE.items(): pb[n].matrix_basis=M
        bpy.context.view_layer.update(); shovel.matrix_world=T0; shield.matrix_world=W @ pb['spine_02'].matrix @ shield_mount
        soil.hide_render=True; soil.matrix_world=Matrix(K['soil'])
        return {'t':t,'phase':'primed','tip':list(TIP0),'arms':{},'exact_baseline':True}
    knee=body(p,legs); T=tool_transform(p); shovel.matrix_world=T
    solver.clearance=clearance_factory()
    # Anticipate the sleeve's volume during both the drive and the loaded lift;
    # a late hard collision boundary would force an abrupt elbow swivel.
    insert_weight=math.exp(-((t-P.get('drive_time',.95))/.35)**2)
    lift_weight=math.exp(-((t-P.get('lift_time',1.75))/.45)**2)
    solver.minimum_clearance={'torso':.02,'shield':.05}
    # Ease the elbow guides back to their approved source placement before the
    # exact endpoint restore. This attracts the elbow, never either hand.
    recovery=max(0.0,min(1.0,(t-(P['duration']-.45))/.45))
    solver.guide_weight=1.0+199.0*(recovery*recovery*(3.0-2.0*recovery))
    row={'t':t,'phase':p['phase'],'tip':list(p['tip']),'arms':{},'knees':knee,'pitch':p['pitch'],'left_slide_m':p['slide_l']}
    for s in 'lr':
        Mh=T @ contact_matrix(G[s],s,p['slide_l'])
        # The thick left sleeve needs room beyond a bare-bone centreline during
        # the lift. Source join contacts at the exact endpoints are preserved.
        solver.minimum_clearance['torso']=.02
        solver.preferred_clearance={
            'torso':.035,
            'shield':.075,
        }
        current=W @ pb['upperarm_'+s].matrix
        guide=current @ base_up[s].inverted() @ base_E[s]
        if s=='r' and 'elbow_guide_r' in p:
            guide=current.translation+p['elbow_guide_r']
            solver.guide_weight=max(solver.guide_weight,1.0+79.0*p.get('arm_thrust',0.0))
        elif s=='r' and 'right_elbow_relative_shoulder' in P:
            weight=p.get('arm_thrust',0.0)
            guide=guide.lerp(current.translation+Vector(P['right_elbow_relative_shoulder']),weight)
            # Aim the upper arm down in front of the chest. This changes only
            # elbow swivel selection; the complete hand/tool contacts are fixed.
            solver.guide_weight=max(solver.guide_weight,1.0+19.0*weight)
        elif s=='r':
            # Move forward smoothly before insertion, then carry that clearance
            # into the lift without changing either complete hand contact.
            weight=insert_weight+math.exp(-((t-P.get('lift_time',1.75))/.42)**2)
            guide+=Vector((0,-.075*weight,0))
        else:
            guide+=Vector((0,-.04*lift_weight,0))
            if t>2.10:
                def ease(x):
                    x=max(0.0,min(1.0,x)); return x*x*(3.0-2.0*x)
                forward_return=ease((t-2.10)/.30)*(1.0-ease((t-2.97)/.23))
                guide+=Vector((0,-.08*forward_return,0))
        # Reference elbows follow the shoulder, then reach toward the new fixed hand.
        prev=previous.get('arms',{}).get(s) if previous else None
        try: E,a=solver.solve(s,Mh,guide,previous=prev)
        except Exception:
            print('TARGET_DIAGNOSTIC',json.dumps({'t':t,'side':s,'shoulder':list(current.translation),'wrist':list(Mh.translation),'guide':list(guide)}),flush=True)
            raise
        solver.apply(s,Mh,E)
        actual=W @ pb['hand_'+s].matrix
        a['position_error']=(actual.translation-Mh.translation).length
        a['orientation_error_deg']=math.degrees(actual.to_quaternion().rotation_difference(Mh.to_quaternion()).angle)
        if a['position_error']>2e-5 or a['orientation_error_deg']>.02: raise ValueError('grip transform drift '+s)
        row['arms'][s]=a
    row['gaze_error_deg']=look_at(p,T)
    if not P.get('soil_enabled',True):
        soil.hide_render=True
        soil.matrix_world=Matrix(K['soil'])
        bpy.context.view_layer.update()
        return row
    # The existing dirt prop grows onto the blade as the shovel breaks the soil,
    # rides the loaded lever/lift and releases into an actual outward trajectory.
    load_start=P.get('soil_load_start',.85)
    load_full=P.get('soil_load_full',1.3)
    release=P.get('soil_release_time',2.2)
    soil.hide_render=t<load_start or t>=P['duration']-.10
    if t<=release:
        growth=max(.0001,min(1.0,(t-load_start)/(load_full-load_start)))
        growth=growth*growth*(3.0-2.0*growth)
        soil.matrix_world=T @ soil_rel @ Matrix.Diagonal((growth,growth,growth,1))
    else:
        # Ballistic release continues the blade motion; the load lands rather than vanishing in recovery.
        pr=sample(release); Tr=tool_transform(pr); prevT=tool_transform(sample(release-.02))
        Mr=Tr @ soil_rel; vel=(Mr.translation-(prevT @ soil_rel).translation)/.02
        # Stop the entire dirt trajectory at its first actual ground contact.
        # The source lump stays rigid; its rotated lowest vertex sets the floor.
        floor_z=-min((Mr.to_3x3() @ v.co).z for v in soil.data.vertices)
        height=max(0.0,Mr.translation.z-floor_z)
        impact=(vel.z+math.sqrt(vel.z*vel.z+19.62*height))/9.81
        dt=min(t-release,impact)
        Mr.translation+=vel*dt+Vector((0,0,-4.905*dt*dt))
        shrink=max(.0001,1-max(0,t-(P['duration']-.35))/.35)
        Mr=Mr @ Matrix.Diagonal((shrink,shrink,shrink,1)); soil.matrix_world=Mr
    bpy.context.view_layer.update()
    return row

PREVIOUS_QUAT={}
def save_keys(frame):
    for b in pb:
        q=b.rotation_quaternion.copy()
        if b.name in PREVIOUS_QUAT: q.make_compatible(PREVIOUS_QUAT[b.name])
        b.rotation_quaternion=q; PREVIOUS_QUAT[b.name]=q.copy()
        b.keyframe_insert('location',frame=frame,group=b.name); b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name); b.keyframe_insert('scale',frame=frame,group=b.name)
    for o in (shovel,soil,shield):
        q=o.rotation_quaternion.copy(); q.make_compatible(PREVIOUS_QUAT.get(o.name,q))
        o.rotation_quaternion=q; PREVIOUS_QUAT[o.name]=q.copy()
        o.keyframe_insert('location',frame=frame); o.keyframe_insert('rotation_quaternion',frame=frame); o.keyframe_insert('scale',frame=frame)
    soil.keyframe_insert('hide_render',frame=frame)

def main():
    scan='--scan' in sys.argv
    report=[]; prev=None
    times=([k['t'] for k in P['knots']] if scan else [i/P['fps'] for i in range(round(P['duration']*P['fps'])+1)])
    if not scan:
        for o in (rig,shovel,soil,shield):
            o.animation_data_clear()
            if o!=rig: o.rotation_mode='QUATERNION'
        scene.render.fps=P['fps']; scene.frame_start=1; scene.frame_end=len(times)
    for i,t in enumerate(times):
        if not scan: scene.frame_set(i+1)
        try: row=pose(t,None if scan else prev)
        except Exception as e:
            row={'t':t,'error':str(e)}
            print('POSE_FAIL',json.dumps(row),flush=True)
            if not scan:
                (OUT/'failed_report.json').write_text(json.dumps(report+[row],indent=2)); raise
        report.append(row)
        if 'error' not in row: prev=row
        if not scan and '--diagnose' not in sys.argv: save_keys(i+1)
        print('POSE',json.dumps(row),flush=True)
    (OUT/('scan_report.json' if scan else 'motion_report.json')).write_text(json.dumps(report,indent=2))
    if not scan and '--diagnose' not in sys.argv:
        for o in (rig,shovel,soil,shield):
            if o.animation_data and o.animation_data.action:
                o.animation_data.action.name='Hoplite_R26_Dig' if o==rig else 'R26_'+o.name
                for fc in o.animation_data.action.fcurves:
                    for key in fc.keyframe_points: key.interpolation='LINEAR'
        scene.frame_set(1); bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/P.get('output_scene','hoplite_arm_drive_r26.blend')),compress=True)
    print('R26_SCAN_DONE' if scan else 'R26_BUILD_DONE',flush=True)

if __name__=='__main__': main()
