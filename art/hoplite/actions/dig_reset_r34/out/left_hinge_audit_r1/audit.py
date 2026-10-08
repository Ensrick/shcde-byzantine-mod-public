"""Read-only source/v4 signed native hinge and original skin-landmark audit."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
OUT = Path(__file__).resolve().parent
H = OUT.parent.parent
sys.path.insert(0, str(H/'reference'))
import guard_upper_body as g
from arm_solver import ArmSolver, wrist_decomp
K = json.loads(g.KEY.read_text(encoding='utf-8'))
rig = bpy.data.objects[g.RIG_NAME]
guard = g.NativeGuard(rig, K)
solver = ArmSolver(rig, K, bounds={'l': {'supination': (-65,95)}})
scene = H/'out/initial_pose_v4.blend'
pins = {p:g._sha(p) for p in (g.SOURCE, g.KEY, Path(g.__file__), g.HELPERS/'arm_solver.py', scene)}
if pins[scene] != '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e':
    raise ValueError('Unchanged v4 required')
W = rig.matrix_world.copy()
bl = rig.data.bones
REST = {n: (W@bl[n].matrix_local).copy() for n in ('upperarm_l','lowerarm_l','hand_l','spine_03')}
Sr, Er, Wr = [REST[n].translation for n in ('upperarm_l','lowerarm_l','hand_l')]
ur, ar = (Er-Sr).normalized(), (Wr-Er).normalized()
hr = Vector((0,0,1)); hr -= ur*hr.dot(ur); hr.normalize()
rest_front = -hr.cross(ur).normalized()
rest_Lh = REST['upperarm_l'].to_3x3().inverted() @ hr
rest_Lu = REST['upperarm_l'].to_3x3().inverted() @ ur
rest_La = REST['upperarm_l'].to_3x3().inverted() @ ar
rest_Lfront = REST['upperarm_l'].to_3x3().inverted() @ rest_front
def vv(v): return [float(x) for x in v]
def mm(M): return [vv(r) for r in M]
def ang(a,b): return math.degrees(a.angle(b))
def signed(a,b,h): return math.degrees(math.atan2(h.dot(a.cross(b)), a.dot(b)))
def skin_samples(rig):
    obj = bpy.data.objects['Male_Peasant_Arms']
    if obj.type != 'MESH': raise ValueError('Actual skin missing')
    gi = {x.name:x.index for x in obj.vertex_groups}
    dg = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(dg); me = eo.to_mesh()
    samples=[]
    for vert in obj.data.vertices:
        weights={name:next((x.weight for x in vert.groups if x.group==gi[name]),0.) for name in ('upperarm_l','lowerarm_l','hand_l')}
        rest = obj.matrix_world@vert.co
        # Original rest skin near the elbow, shared upper/lower weights.
        if weights['upperarm_l']+weights['lowerarm_l'] < .8 or abs((rest-Er).dot(ur))>.035: continue
        front=(rest-Er).dot(rest_front)
        if abs(front)<.008: continue
        samples.append({'vertex':vert.index,'side':'crease_front' if front>0 else 'olecranon_back',
            'rest':vv(rest),'evaluated':vv(eo.matrix_world@me.vertices[vert.index].co),'weights':weights})
    eo.to_mesh_clear()
    if not samples: raise ValueError('Empty elbow skin ring refuses audit')
    return samples
def snapshot(label,rig):
    W=rig.matrix_world; pb=rig.pose.bones
    mats={n:W@pb[n].matrix for n in REST}
    S,E,P=[mats[n].translation for n in ('upperarm_l','lowerarm_l','hand_l')]
    u,a=(E-S).normalized(),(P-E).normalized()
    U=mats['upperarm_l'].to_3x3().normalized()
    h=(U@rest_Lh).normalized()
    neutral_a=(U@rest_La).normalized()
    source_crease=(U@rest_Lfront).normalized()
    flex_in=(a-u*a.dot(u)).normalized()
    inner=((S-E).normalized()+(P-E).normalized()).normalized()
    C,radius,axis=solver._circle('l',S,P)
    pole=(E-C).normalized()
    down=Vector((0,0,-1)); down-=axis*down.dot(axis);down.normalize()
    F=Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up'])
    torso_up=F.col[2].normalized(); torso_down=-torso_up;torso_down-=axis*torso_down.dot(axis);torso_down.normalize()
    O=2*C-E
    dc=wrist_decomp('l',S,E,P,mats['hand_l'].to_3x3(),solver.axes['l'])
    opdc=wrist_decomp('l',S,O,P,mats['hand_l'].to_3x3(),solver.axes['l'])
    audit=guard.audit(rig)
    pts=skin_samples(rig)
    centers={}
    for name in ('crease_front','olecranon_back'):
        apts=[Vector(x['evaluated']) for x in pts if x['side']==name]
        if not apts: raise ValueError('Missing elbow ring side')
        centers[name]=sum(apts,Vector())/len(apts)
    front_back=(centers['crease_front']-centers['olecranon_back']).normalized()
    rawq={}
    for n in ('upperarm_l','lowerarm_l','hand_l'):
        q=pb[n].matrix_basis.to_quaternion().normalized()
        qaxis=Vector((q.x,q.y,q.z));qaxis=qaxis.normalized() if qaxis.length>1e-8 else Vector()
        rawq[n]={'axis_local':vv(qaxis),'angle_deg':math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w))), 'basis':mm(pb[n].matrix_basis), 'world':mm(W@pb[n].matrix)}
    return {'label':label,'S':vv(S),'E':vv(E),'W':vv(P),'hinge_world':vv(h),
        'geometric_guard_hinge':vv((S-E).cross(P-E).normalized()),
        'signed_native_elbow_bend_deg':signed(neutral_a,a,h),
        'absolute_flexion_deg':ang(u,a),
        'hinge_error_to_geometric_deg':ang(h,(S-E).cross(P-E).normalized()),
        'native_crease_projection_vs_actual_flexion_direction_deg':ang(source_crease,flex_in),
        'native_upper_crease_world':vv(source_crease),'actual_flexion_direction_world':vv(flex_in),
        'crease_skin_front_minus_back_world':vv(front_back),
        'crease_skin_axis_dot_inner_bisector':front_back.dot(inner),
        'crease_skin_axis_dot_outer_pole':front_back.dot(pole),
        'circle_center':vv(C),'circle_radius':radius,'circle_pole':vv(pole),
        'pole_dot_projected_world_down':pole.dot(down),
        'pole_dot_projected_torso_down':pole.dot(torso_down),
        'elbow_torso_up_from_shoulder_m':(F.inverted()@(E-S)).z,
        'opposite_pole_E':vv(O),'opposite_pole_wrist_same_hand':opdc,
        'wrist':dc,'guard':audit,'native_frames':rawq,
        'skin_ring_count':len(pts),'skin_ring_centers':{n:vv(v) for n,v in centers.items()},
        'skin_ring_samples':pts}
rows=[snapshot('protected_original_p14',rig)]
bpy.ops.wm.open_mainfile(filepath=str(scene));rig=bpy.data.objects[g.RIG_NAME]
rows.append(snapshot('unchanged_rejected_v4',rig))
# Disposable no-proximal-twist anatomy experiment, never a fitted/saved pose.
# Undo ONLY the measured native lowerarm axial component about E->W; then
# restore the full original hand world matrix. Finger local bases stay fixed.
pb=rig.pose.bones;W=rig.matrix_world.copy()
saved={n:p.matrix_basis.copy() for n,p in pb.items()}
Mh=(W@pb['hand_l'].matrix).copy()
E=(W@pb['lowerarm_l'].matrix).translation
fa=(Mh.translation-E).normalized()
half=rows[-1]['guard']['arms']['l']['native_lowerarm_axial_deg']
lo=(W@pb['lowerarm_l'].matrix).copy()
pb['lowerarm_l'].matrix=W.inverted()@(Matrix.Translation(E)@Matrix.Rotation(math.radians(-half),4,fa)@Matrix.Translation(-E)@lo)
bpy.context.view_layer.update()
pb['hand_l'].matrix=W.inverted()@Mh
bpy.context.view_layer.update()
rows.append(snapshot('DISPOSABLE_v4_zero_proximal_lowerarm_axial_NOT_ACCEPTANCE',rig))
rows[-1]['diagnostic_only_total_hand_world_element_error']=max(abs((W@pb['hand_l'].matrix)[i][j]-Mh[i][j]) for i in range(4) for j in range(4))
rows[-1]['undone_native_lowerarm_twist_deg']=half
for n,M in saved.items():pb[n].matrix_basis=M
bpy.context.view_layer.update()
for p,digest in pins.items():
    if g._sha(p)!=digest:raise ValueError('Pinned input changed '+p.name)
out=OUT/'audit.json'
if out.exists():raise ValueError('Fresh forensic report only')
out.write_text(json.dumps({'scope':'READ_ONLY_FORENSIC_NOT_ACCEPTANCE. Unchanged source and v4 only; no fitting, pose changes, scene saves or guard/source edits.',
    'inputs':[g._receipt(p) for p in pins], 'script':g._receipt(Path(__file__)),
    'rest_reference':{'S':vv(Sr),'E':vv(Er),'W':vv(Wr),'upper_axis':vv(ur),'lower_axis':vv(ar),'hinge':vv(hr),
        'left_forward_flexion_sign':'negative about protected +Z hinge, because original rest forward crease is -hinge cross upperaxis',
        'native_upper_hinge_local':vv(rest_Lh),'native_upper_front_crease_local':vv(rest_Lfront)},
    'poses':rows,'scene_saved':False},indent=2)+'\n',encoding='utf-8',newline='\n')
print('LEFT_HINGE_AUDIT',json.dumps({'out':g._receipt(out),'summary':[{k:v for k,v in row.items() if k not in ('guard','native_frames','skin_ring_samples')} for row in rows]}),flush=True)
