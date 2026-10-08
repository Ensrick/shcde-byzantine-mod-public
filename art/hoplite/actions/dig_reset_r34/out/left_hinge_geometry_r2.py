"""Corrected read-only elbow-plane diagnosis; no guard, fitting or native save."""
import bpy, hashlib, json, math, sys
from pathlib import Path
from mathutils import Vector

H = Path(__file__).resolve().parent.parent
REPO = H.parents[3]
sys.path.insert(0, str(H.parent / 'dig_arm_push_r26'))
from arm_solver import hand_axes, wrist_decomp
SOURCE = H.parent / 'dig_r20/out/key/p14.blend'
V4 = H / 'out/initial_pose_v4.blend'
OUT = H / 'out/left_hinge_geometry_r2.json'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p): return {'path': p.relative_to(REPO).as_posix(), 'sha256': sha(p)}
def vv(v): return [float(x) for x in v]
def ang(a,b,n): return math.degrees(math.atan2(n.dot(a.cross(b)),a.dot(b)))
def twist(q,a): return math.degrees((2*math.atan2(Vector((q.x,q.y,q.z)).dot(a),q.w)+math.pi)%(2*math.pi)-math.pi)
pins = {SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4', V4:'0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e'}
if OUT.exists(): raise ValueError('Fresh evidence only')
for p,d in pins.items():
    if sha(p)!=d: raise ValueError('Protected input changed')

def capture(label):
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; W=rig.matrix_world; pb=rig.pose.bones; db=rig.data.bones
    Rtorso=(W@pb['spine_03'].matrix).to_3x3().normalized()
    data={'label':label,'arms':{}}; private={'torso':Rtorso,'arms':{}}
    for s in 'lr':
        u,l,h=['upperarm_'+s,'lowerarm_'+s,'hand_'+s]
        S,E,P=[(W@pb[n].matrix).translation.copy() for n in (u,l,h)]
        a=(E-S).normalized(); f=(P-E).normalized()
        ur=(W@db[l].head_local-W@db[u].head_local).normalized()
        fr=(W@db[h].head_local-W@db[l].head_local).normalized()
        restH=Vector((0,0,1 if s=='l' else -1)); restH=(restH-ur*restH.dot(ur)).normalized()
        hlocal=(W@db[u].matrix_local).to_3x3().inverted()@restH
        nativeH=((W@pb[u].matrix).to_3x3()@hlocal).normalized()
        n=a.cross(f).normalized(); d=(P-S).length; axis=(P-S).normalized()
        La=(E-S).length; Lb=(P-E).length; ca=(La*La-Lb*Lb+d*d)/(2*d)
        C=S+ca*axis; radial=E-C; r=radial.length; pole=radial.normalized()
        restF=(db[h].head_local-db[l].head_local).normalized()
        ax={b:(db[b].matrix_local.to_3x3().inverted()@restF).normalized() for b in (l,h)}
        tw={b:twist(pb[b].matrix_basis.to_quaternion().normalized(),ax[b]) for b in (l,h)}
        hand=W@pb[h].matrix; axes=hand_axes(rig,s)
        data['arms'][s]={'S_world_m':vv(S),'E_world_m':vv(E),'W_world_m':vv(P),
            'true_geometric_flex_deg':math.degrees(a.angle(f)),
            'signed_geometric_flex_about_native_upper_hinge_deg':ang(a,f,nativeH),
            'rest_geometric_flex_deg':math.degrees(ur.angle(fr)),
            'native_hinge_dot_actual_upper_cross_lower':nativeH.dot(n),
            'native_hinge_world':vv(nativeH),'actual_upper_cross_lower_world':vv(n),
            'circle_center_world_m':vv(C),'circle_radius_m':r,'circle_pole_world':vv(pole),
            'native_projected_axial_basis_deg':tw,
            'physical_wrist':wrist_decomp(s,S,E,P,hand.to_3x3(),axes)}
        private['arms'][s]={'S':S,'E':E,'P':P,'C':C,'pole':pole,'axis':axis,'r':r,'hand':hand,'axes':axes}
    return data,private

bpy.ops.wm.open_mainfile(filepath=str(SOURCE)); bpy.context.view_layer.update(); source,sa=capture('protected_p14')
bpy.ops.wm.open_mainfile(filepath=str(V4)); bpy.context.view_layer.update(); v4,va=capture('rejected_v4')
comparison={}
for s in 'lr':
    a,b=sa['arms'][s],va['arms'][s]
    transported=(va['torso']@sa['torso'].inverted()@a['pole']).normalized()
    transported_axis=(va['torso']@sa['torso'].inverted()@a['axis']).normalized()
    transported=transported_axis.rotation_difference(b['axis'])@transported
    worldpole=a['axis'].rotation_difference(b['axis'])@a['pole']
    variants=[]
    for deg in (-90,90,180):
        p=b['pole']*math.cos(math.radians(deg))+b['axis'].cross(b['pole'])*math.sin(math.radians(deg))
        E=b['C']+b['r']*p
        dc=wrist_decomp(s,b['S'],E,b['P'],b['hand'].to_3x3(),b['axes'])
        variants.append({'circle_rotation_deg':deg,'E_world_m':vv(E),'E_delta_world_m':vv(E-b['E']),
                         'fixed_hand_wrist_geometry':dc,'scope':'Analytic only; not applied or accepted'})
    comparison[s]={'same_native_geometric_flex_sign':source['arms'][s]['signed_geometric_flex_about_native_upper_hinge_deg']*v4['arms'][s]['signed_geometric_flex_about_native_upper_hinge_deg']>0,
        'v4_pole_angle_from_body_carried_source_pole_deg':ang(transported,b['pole'],b['axis']),
        'v4_pole_angle_from_world_minimal_carried_source_pole_deg':ang(worldpole,b['pole'],b['axis']),
        'native_lowerarm_axial_change_deg':v4['arms'][s]['native_projected_axial_basis_deg']['lowerarm_'+s]-source['arms'][s]['native_projected_axial_basis_deg']['lowerarm_'+s],
        'analytic_circle_alternatives':variants}

result={'schema':'hoplite_elbow_geometry_diagnosis/2','scope':'Read-only bone/rest/circle and fixed-hand geometry. No clinical acceptance, fit, native mutation or save.',
        'inputs':[rec(p) for p in pins],'script':rec(Path(__file__)),
        'superseded_r1_formula':{'receipt':rec(H/'out/left_hinge_geometry_r1.json'),'issue':'Its signed native swing uses the already-bent native rest forearm as zero. It is not signed geometric elbow flexion and its hemisphere_changed/recipe fields must not be used as a reversal diagnosis.'},
        'source':source,'v4':v4,'comparison':comparison,
        'conclusion':'Both native upper hinges have the same negative geometric upper-cross-lower sign in source and v4. No hinge-sign reversal is demonstrated. The solver hinge check is constructed from the chosen plane and cannot independently establish correct anatomical skin bend. V4 changes elbow pole and native forearm axial skin turn substantially. Exact opposite pole is a separate fixed-hand wrist problem.',
        'recipe':'Keep source-defined native hinge sign. Author the desired elbow pole on the fixed S-W circle and evaluate full hand orientation separately. Establish dorsal/anterior skin markers in the protected native rest mesh, then carry them through the upperarm and lowerarm skin transforms. Do not simply negate the target hinge; that changes upperarm axial orientation by 180 degrees and is not a demonstrated correction. Preserve hand matrix and finger bases while auditioning any forearm-versus-hand axial turn allocation; that is a separate source-rig skin problem requiring strict wrist/native and mesh checks.'}
for p,d in pins.items():
    if sha(p)!=d: raise ValueError('Protected source changed')
OUT.write_text(json.dumps(result,indent=2)+'\n')
print('HINGE_R2',json.dumps({'report':rec(OUT),'comparison':comparison}),flush=True)
