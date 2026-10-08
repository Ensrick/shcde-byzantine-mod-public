"""Bounded torso-yaw accommodation for the corrected left bend, no limit edits."""
import itertools, json, math, sys, time
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
R34 = H.parent / 'dig_reset_r34'
sys.path[:0] = [str(R34 / 'reference'), str(H.parent / 'dig_arm_push_r26')]
import guard_upper_body as g
from arm_solver import ArmSolver, wrist_decomp
import validate_cycle as c
import inspect_initial as inspection

K=json.loads(g.KEY.read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
rig=bpy.data.objects[g.RIG_NAME]
guard=g.NativeGuard(rig,K)
bounds={s:{'supination':(-65,65),'extension':(-25,25),'deviation_radial':(-12,12)} for s in 'lr'}
solver=ArmSolver(rig,K,bounds=bounds)
oldcase=json.loads((R34/'case.json').read_bytes())
source_contain=inspection.source_forearm_clearance(oldcase)

def crossed(a,b):
    return {tuple(a['faces'][i]) for i,j in a['tree'].overlap(b['tree'])
            if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],
                                    [b['verts'][k] for k in b['faces'][j]])=='crossing'}

source_skin={s:crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True),
                      c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)) for s in 'lr'}
seed=R34/'out/initial_pose_v4.blend'
bpy.ops.wm.open_mainfile(filepath=str(seed))
rig=bpy.data.objects[g.RIG_NAME]; pb=rig.pose.bones; W=rig.matrix_world.copy()
solver.rig,solver.pb,solver.W=rig,pb,W
base={n:b.matrix_basis.copy() for n,b in pb.items()}
world={n:W@b.matrix for n,b in pb.items()}
tool=bpy.data.objects['B3_Shovel'].matrix_world.copy()
left_contact=tool.inverted()@world['hand_l']
right_contact=Matrix(K['hand_rel']['r'])
pivot=world['spine_03'].translation.copy()
start=time.monotonic(); rows=[]; winners=[]; counts={}

def count(name): counts[name]=counts.get(name,0)+1
def physical(side,S,E,M):
    row=wrist_decomp(side,S,E,M.translation,M.to_3x3(),solver.axes[side])
    return abs(row['supination'])<=65 and (row['extension']/25)**2+(row['deviation_radial']/12)**2<=1
def basis(): return {n:[list(r) for r in b.matrix_basis] for n,b in pb.items()}

for delta_roll,yaw in itertools.product([-32.5,-17.5,-47.5],[0,10,-10,20,-20,30,-30]):
    if time.monotonic()-start>40: break
    for n,M in base.items(): pb[n].matrix_basis=M
    trial_tool=tool@Matrix.Rotation(math.radians(delta_roll),4,'Z')
    bpy.data.objects['B3_Shovel'].matrix_world=trial_tool
    hands={'r':trial_tool@right_contact,'l':trial_tool@left_contact}
    palms={s:(hands[s].to_3x3()@solver.axes[s][2]).normalized().z for s in 'lr'}
    if palms['l']<=0 or palms['r']>=0: count('grasp_roles'); continue
    bpy.context.view_layer.update()
    R=Matrix.Rotation(math.radians(yaw),4,'Z')
    rotation=Matrix.Translation(pivot)@R@Matrix.Translation(-pivot)
    pb['spine_03'].matrix=W.inverted()@rotation@world['spine_03']
    bpy.context.view_layer.update()
    shoulders={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
    chest_base={n:pb[n].matrix_basis.copy() for n in pb.keys()}
    right_valid=[]
    try: C,r,u=solver._circle('r',shoulders['r'],hands['r'].translation)
    except ValueError: count('RH_reach'); continue
    guide=hands['r'].translation-(hands['r'].to_3x3()@solver.axes['r'][0]).normalized()*solver.lengths['r'][1]-C
    v=(guide-u*guide.dot(u)).normalized(); w=u.cross(v).normalized()
    for phi in [0,-5,5,-10,10,-15,15,-20,20]:
        for n in ('upperarm_r','lowerarm_r','hand_r'): pb[n].matrix_basis=chest_base[n]
        bpy.context.view_layer.update(); solver.previous_applied_twist.clear()
        E=C+r*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        if not physical('r',shoulders['r'],E,hands['r']): count('RH_wrist'); continue
        try: solver.apply('r',hands['r'],E)
        except ValueError: count('RH_apply'); continue
        audit=guard.audit(rig)
        if any(f.get('side')=='r' for f in audit['failures']): count('RH_guard'); continue
        right_valid.append({n:pb[n].matrix_basis.copy() for n in ('upperarm_r','lowerarm_r','hand_r')})
    if not right_valid: continue
    for n,M in right_valid[0].items(): pb[n].matrix_basis=M
    try: C,r,u=solver._circle('l',shoulders['l'],hands['l'].translation)
    except ValueError: count('LH_reach'); continue
    neutral=hands['l'].translation-(hands['l'].to_3x3()@solver.axes['l'][0]).normalized()*solver.lengths['l'][1]
    guide=neutral-C; v=(guide-u*guide.dot(u)).normalized(); w=u.cross(v).normalized()
    for phi in [0,-5,5,-10,10,-15,15,-20,20]:
        if time.monotonic()-start>40: break
        for n in ('upperarm_l','lowerarm_l','hand_l'): pb[n].matrix_basis=chest_base[n]
        bpy.context.view_layer.update(); solver.previous_applied_twist.clear()
        E=C+r*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        if E.z>world['lowerarm_l'].translation.z-.05 or E.x<world['lowerarm_l'].translation.x+.05:
            count('complaint_direction'); continue
        if not physical('l',shoulders['l'],E,hands['l']): count('LH_wrist'); continue
        try: solver.apply('l',hands['l'],E)
        except ValueError: count('LH_apply'); continue
        audit=guard.audit(rig)
        if not audit['passed']: count('full_guard'); continue
        coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
        contain=inspection.candidate_forearm_clearance(oldcase,source_contain)
        geometry={}
        for side in 'lr':
            skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,side,distal=True)
            arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()],rig,side,distal=True)
            geometry[side]={'new_skin':len(crossed(skin,coat)-source_skin[side]),
                            'coat':c.overlap_report(arm,coat)['narrow_phase'],
                            'shield':c.overlap_report(arm,c.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig))['narrow_phase']}
        row={'chest_yaw_deg':yaw,'tool_roll_delta_deg':delta_roll,'palms':palms,'left_neutral_pole_offset_deg':phi,'elbow_world':list(E),
             'guard':audit,'containment':contain,'geometry':geometry,
             'head_neck_local_error':max(c.matrix_error(pb[n].matrix_basis,base[n])[2] for n in ('head','neck_01') if n in pb)}
        clean=contain['passed'] and all(not part['new_skin'] and not part['shield']['crossing'] for part in geometry.values())
        row['geometry_passed']=clean
        rows.append(row)
        if clean:
            row['basis']=basis(); row['tool_world']=[list(r) for r in trial_tool]; winners.append(row)
            break
    if winners: break
out=H/'out/chest_tool_roll_neutral_workspace_probe.json'
assert not out.exists()
out.write_text(json.dumps({'elapsed_s':time.monotonic()-start,'counts':counts,'rows':rows,'winners':winners,
                          'physical_guard_unchanged':True,'scene_saved':False},indent=2)+'\n',encoding='utf-8')
print('CHEST_WORKSPACE',json.dumps({'elapsed_s':time.monotonic()-start,'counts':counts,'winners':len(winners),
      'geometry_rows':len(rows),'winner_summary':[{k:r[k] for k in ['chest_yaw_deg','tool_roll_delta_deg','left_neutral_pole_offset_deg','elbow_world','geometry','geometry_passed']} for r in winners]}),flush=True)
