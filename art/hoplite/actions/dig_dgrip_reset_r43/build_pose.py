"""Fresh native stance and new T-grip tool; no old dig pose/action transfer.

Original p14 supplies immutable character geometry, fingers and anatomical
calibration only. Body is built from the native rest skeleton. All new hand
sockets are fitted to the actual downloaded crossbar/shaft under original caps.
"""
import hashlib,importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];A=H.parent
SOURCE=A/'dig_r20/out/key/p14.blend';KEY=ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json';REF=A/'dig_complete_r36_motion/reference'
sys.dont_write_bytecode=True;sys.path[:0]=[str(REF),str(A/'dig_straight_down_r39')]
from native_both_arm_solver import NativeBothArmSolver as OriginalBothSolver,ArmFitError
class NativeBothArmSolver(OriginalBothSolver):
    def _physical(self,side,S,E,Mh,predicted):
        reasons,metrics=super()._physical(side,S,E,Mh,predicted)
        a=(Mh.translation-E).normalized();f=(Mh.to_3x3()@self.axes[side][0]).normalized()
        dot=f.dot(a);metrics['finger_axis_along_forearm_dot']=dot
        metrics['signed_wrist_swing_deg']=math.degrees(math.acos(max(-1,min(1,dot))))
        if dot<math.cos(math.radians(30)):reasons.append('positive_wrist_direction_cone')
        return reasons,metrics

from static_fine_arm_selection import select_static_fine
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def mat(M):return [list(r) for r in M]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.scene.frame_set(16)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world.copy()
solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()),clearance=lambda side,S,E,Wr:{'elbow_below_shoulder':S.z-E.z-.03,'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+(.17 if side=='l' else .025)})
helpers=module('_r43_geo',A/'dig_natural_arms_r38/inspect_motion_stow_reference.py');c=helpers.c
assets0=c.capture_assets();original_basis={b.name:b.matrix_basis.copy() for b in pb}
old_tool=bpy.data.objects['B3_Shovel'];oldT=old_tool.matrix_world.copy()
shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];mount=(W@pb['spine_02'].matrix).inverted()@shield.matrix_world
shield.animation_data_clear();shield.parent=None
source_skin={s:helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)) for s in 'lr'}
rig.animation_data_clear()
# Remove the obsolete shovel from this new scene, never from protected source.
bpy.data.objects.remove(old_tool,do_unlink=True)
soil=bpy.data.objects['B3_Soil_Lump'];soil.animation_data_clear();soil.hide_render=True;soil.parent=None
def assign(n,M):
    bone=rig.data.bones[n]
    pb[n].matrix_basis=bone.convert_local_to_pose(W.inverted()@M,bone.matrix_local,parent_matrix=pb[bone.parent.name].matrix if bone.parent else Matrix(),parent_matrix_local=bone.parent.matrix_local if bone.parent else Matrix(),invert=True)
    bpy.context.view_layer.update()
rest={b.name:W@b.matrix_local for b in rig.data.bones};heads={n:M.translation.copy() for n,M in rest.items()}
# Restore native neutral body, retaining only original closed fingers and source
# clavicles (the sealed eight-degree task excursion remains unchanged).
for b in pb:
    if b.name.startswith(('thumb','index','middle','ring','pinky','clavicle')):continue
    b.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
vertical=Vector((0,0,1));left=Vector((1,0,0));front=Vector((0,-1,0))
base={b.name:b.matrix_basis.copy() for b in pb}
feet0={s:rest['foot_'+s].copy() for s in 'lr'}
feet={}
for s in 'lr':
    M=feet0[s].copy();M.translation=Vector((.16 if s=='l' else -.16,-.04 if s=='l' else .025,.078));feet[s]=M
lengths={s:((heads['calf_'+s]-heads['thigh_'+s]).length,(heads['foot_'+s]-heads['calf_'+s]).length) for s in 'lr'}
def plant(s):
    S=(W@pb['thigh_'+s].matrix).translation;F=feet[s].translation
    a,b=lengths[s];d=(F-S).length
    if not abs(a-b)+1e-5<d<a+b-1e-5:raise ValueError('Leg reach '+s)
    u=(F-S).normalized();v=(front-u*front.dot(u)).normalized();x=(a*a+d*d-b*b)/(2*d);E=S+u*x+v*math.sqrt(max(0,a*a-x*x))
    Sr,Er,Fr=[heads[n+'_'+s] for n in ('thigh','calf','foot')];ur,ar=(Er-Sr).normalized(),(Fr-Er).normalized();hr=(Sr-Er).cross(Fr-Er).normalized();ug,ag=(E-S).normalized(),(F-E).normalized();hg=(S-E).cross(F-E).normalized()
    D=Matrix((ug,hg,ug.cross(hg))).transposed()@Matrix((ur,hr,ur.cross(hr)))
    bend=math.atan2(hg.dot((D@ar).cross(ag)),(D@ar).dot(ag))
    for n,R,P in [('thigh_'+s,D@rest['thigh_'+s].to_3x3(),S),('calf_'+s,Matrix.Rotation(bend,3,hg)@D@rest['calf_'+s].to_3x3(),E)]:
        M=R.to_4x4();M.translation=P;assign(n,M)
    assign('foot_'+s,feet[s])
    return {'knee_flex_deg':math.degrees(ug.angle(ag)),'S':list(S),'E':list(E),'F':list(F),'forward_bend_dot':(E-S-u*x).dot(front),'length_errors':[abs((E-S).length-a),abs((F-E).length-b)]}
# Import and normalize the NEW model; no mesh redesign or texture substitution.
before=set(bpy.data.objects.keys());bpy.ops.import_scene.fbx(filepath=str(H/'source/model/shovel/Shovel.fbx'));bpy.context.view_layer.update()
new=[o for o in bpy.data.objects if o.name not in before and o.type=='MESH'];assert len(new)==1
tool=new[0];tool.name='B3_Shovel';raw=[tool.matrix_world@v.co for v in tool.data.vertices];xyz=np.array([list(v) for v in raw]);eig,axes=np.linalg.eigh(np.cov(xyz.T))
z=Vector(axes[:,-1]);x=Vector(axes[:,-2]);y=z.cross(x).normalized();B=Matrix((x,y,z)).transposed()
coords=[B.inverted()@v for v in raw];lo=min(v.z for v in coords);hi=max(v.z for v in coords)
# PCA z points from the narrow T crossbar toward the broad blade in this source.
near=[v for v in coords if v.z<lo+.035];far=[v for v in coords if v.z>hi-.15]
if max(v.x for v in near)-min(v.x for v in near)>max(v.x for v in far)-min(v.x for v in far):
    z=-z;y=z.cross(x).normalized();B=Matrix((x,y,z)).transposed();coords=[B.inverted()@v for v in raw];lo=min(v.z for v in coords);hi=max(v.z for v in coords)
scale=1.12/(hi-lo);top=Vector((sum(v.x for v in coords if v.z<lo+.035)/len([v for v in coords if v.z<lo+.035]),sum(v.y for v in coords)/len(coords),lo+.013))
for v,q in zip(tool.data.vertices,coords):v.co=(q-top)*scale
tool.parent=None;tool.matrix_world=Matrix.Identity(4);tool.animation_data_clear()
for m in tool.data.materials:
    if not m or not m.use_nodes:continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            p=H/'source/model/shovel/textures'/Path(n.image.filepath.replace('\\','/')).name
            if p.exists():n.image.filepath=str(p);n.image.reload();n.image.pack()
tool['source_fbx_sha256']=sha(H/'source/model/shovel/Shovel.fbx');tool['new_handle']='transverse T crossbar, not old straight-shaft top'
tip=max(v.co.z for v in tool.data.vertices)

# Reference-led native arm and new contact fitting, R43 AJ.
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update()
P=heads['pelvis'].copy();P.z=.84;P.y=.015
C=Matrix.Translation(P)@Matrix.Rotation(math.radians(35),4,'X')@Matrix.Translation(-heads['pelvis'])
assign('pelvis',C@rest['pelvis']);legs={s:plant(s) for s in 'lr'}
M=W@pb['spine_01'].matrix;B=(Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3()).to_4x4();B.translation=M.translation
assign('spine_01',B);shield.matrix_world=W@pb['spine_02'].matrix@mount;solver.reset_motion()
targets={'l':Vector((.20,-.40,.635)),'r':Vector((-.14,-.32,1.055))}
guides={'l':Vector((.24,-.32,.85)),'r':Vector((-.20,-.10,1.18))}
observations=json.loads((H/'closed_hand_observations.json').read_bytes());local_cavity={}
for s in 'lr':
    obs=observations[s]['finger_joints']
    local_cavity[s]=Vector([sum(obs[f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)])
source_channel=Vector((.22663,.41544,.88094)).normalized()
def fit_tool(hands):
    cavities={s:hands[s]@local_cavity[s] for s in 'lr'}
    cross=(hands['r'].to_3x3()@solver.axes['r'][1]).normalized()
    d=(cavities['l']-cavities['r']).normalized()
    for i in range(8):
        x=(cross-d*cross.dot(d)).normalized();top=cavities['r']+x*.065;d=(cavities['l']-top).normalized()
    y=d.cross(x).normalized();x=y.cross(d).normalized()
    T=Matrix((x,y,d)).transposed().to_4x4();T.translation=cavities['r']+x*.065
    left_channel=(hands['l'].to_3x3()@source_channel).normalized()
    left_angle=math.degrees(math.acos(max(-1,min(1,abs(left_channel.dot(d))))))
    right_angle=math.degrees(math.acos(max(-1,min(1,abs(x.dot(cross))))))
    return T,{'left_tube_angle_deg':left_angle,'right_crossbar_angle_deg':right_angle,
              'left_station':(cavities['l']-T.translation).length}
arms={};fits=[];hands={}
for s in 'rl':
    S=solver._shoulder(s);Wr=targets[s];O,radius,axis=solver._circle(s,S,Wr)
    v=guides[s]-O;v=(v-axis*v.dot(axis)).normalized();w=axis.cross(v).normalized()
    f0,r0,n0=solver.axes[s];axes_inv=Matrix((f0,r0,n0)).transposed().inverted();best=None
    for angle in ((315,320,325,330,335) if s=='l' else (0,5,-5,10,-10,15,-15,20,-20,25,-25,30,-30)):
        E=O+radius*(v*math.cos(math.radians(angle))+w*math.sin(math.radians(angle)))
        if E.z>S.z-.03 or (s=='l' and E.x<S.x-.08) or (s=='r' and E.x>S.x-.035):continue
        a=(Wr-E).normalized();se=S-E;fd=(se-a*se.dot(a)).normalized()
        hinge=(S-E).cross(Wr-E).normalized();neutral=-hinge if s=='l' else hinge
        for sup in ([65,62.5,60,57.5,55] if s=='l' else [-30,-35,-40,-45,-50,-55,-60,-25,-20,-15,-10,-5,0,5,10,15,20,25,30,35,40,45,50,55,60]):
            n=neutral*math.cos(math.radians(sup))+fd*math.sin(math.radians(sup))
            r=n.cross(a) if s=='l' else a.cross(n)
            if (s=='l' and n.z<.08) or (s=='r' and n.z>-.08):continue
            for tilt,deviation in (tuple((ext,dev) for ext in (10,15,20,25) for dev in (-10,-5,0,5,10)) if s=='l' else ((0,0),)):
                Rh=Matrix.Rotation(math.radians(deviation),3,n)@Matrix.Rotation(math.radians(tilt),3,r)@Matrix((a,r,n)).transposed()@axes_inv
                Mh=Rh.to_4x4();Mh.translation=Wr
                palm=(Rh@solver.axes[s][2]).z
                if (s=='l' and palm<.08) or (s=='r' and palm>-.08):continue
                pred=solver._predict(s,S,E,Mh);reasons,metrics=solver._physical(s,S,E,Mh,pred)
                fits.append({'side':s,'guide_orbit':angle,'sup':sup,'wrist_tilt':tilt,'radial_tilt':deviation,'reasons':reasons})
                if reasons:continue
                contact=None
                if s=='l':
                    T,contact=fit_tool({'r':hands['r'],'l':Mh})
                    score=(max(contact['left_tube_angle_deg'],contact['right_crossbar_angle_deg']),(E-guides[s]).length,abs(tilt))
                else:score=(0,0,0)
                if best is None or score<best[0]:best=(score,Mh.copy(),E.copy(),angle,sup,tilt,metrics,contact,palm)
                if s=='r':break
            if s=='r' and best is not None:break
        if s=='r' and best is not None:break
    if best is None:raise ValueError('Reference grasp arm refused '+s)
    score,Mh,E,angle,sup,tilt,metrics,contact,palm=best
    solver.apply(s,Mh,E);hands[s]=Mh
    arms[s]={'S':list(S),'E':list(E),'W':list(Wr),'palm_z':palm,'orbit':angle,'fit':metrics,'sup':sup,'wrist_tilt':tilt,'contact_axis_fit':contact}
audit=solver.guard.audit(rig);assert audit['passed'],audit['failures']
T,contact=fit_tool(hands);tool.matrix_world=T;shield.matrix_world=W@pb['spine_02'].matrix@mount;bpy.context.view_layer.update()
declared={s:T.inverted()@hands[s] for s in 'lr'};geometry=helpers.geometry(rig,source_skin)
assets1=c.capture_assets();assert assets1['rest']==assets0['rest']
assert all(assets1['meshes'][n]==value for n,value in assets0['meshes'].items() if n!='B3_Shovel')
scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1)
scene['hoplite_motion_status']='DIAGNOSTIC_NATIVE_CHECKS_PASS_CONTACTS_OPEN'
scene['hoplite_motion_scope']='R43_REFERENCE_LANDMARK_STATIC_ACTUAL_GRASP_SURFACE_OPEN'
dest=H/'out/fresh_end_grip_aj.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
row={'passed':True,'arms':arms,'native_guard':audit,'legs':legs,'geometry':geometry,
     'tool_matrix':mat(T),'declared_G':{s:mat(declared[s]) for s in 'lr'},'feet':{s:mat(feet[s]) for s in 'lr'},
     'actual_grasp_verified':False,'equipped_contacts_open':True,'contact_axis_fit':contact,
     'blade_bottom_z':min((T@v.co).z for v in tool.data.vertices)}
report={'schema':'hoplite_r43_reference_led_static/1','saved':True,'scene':{'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)},
        'winner':row,'trials':fits,'author_approved':False,'installed':False,
        'scope':'Reference arm landmarks first; fit original closed-finger tube direction with native wrist tilt. Exact surface contact/equipped clearance pending.'}
(H/'out/fresh_end_grip_aj.json').write_text(json.dumps(report,indent=2)+'\n');print('REFERENCE_GRASP_SAVED',json.dumps(contact),json.dumps(arms),row['blade_bottom_z'])
