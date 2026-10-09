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
solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()),clearance=lambda side,S,E,Wr:{'elbow_below_shoulder':S.z-E.z-.03,'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+(.06 if side=='l' else -.035)})
helpers=module('_r43_geo',A/'dig_natural_arms_r38/inspect_motion_stow_reference.py');c=helpers.c
assets0=c.capture_assets();original_basis={b.name:b.matrix_basis.copy() for b in pb}
old_tool=bpy.data.objects['B3_Shovel'];oldT=old_tool.matrix_world.copy()
sourceG={s:oldT.inverted()@W@pb['hand_'+s].matrix for s in 'lr'}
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
# Closed source fists define their actual grasp cavity, not the old pose. RIGHT
# channel rotates90deg onto crossbar, LEFT onto the new shaft. Axis orbit is
# fitted without modifying fingers or moving the contact inside a hand.
Gbase={s:sourceG[s].copy() for s in 'lr'}
for s in 'lr':Gbase[s].translation.z=0
Gbase['r']=Matrix.Rotation(math.radians(90),4,'Y')@Gbase['r']
report={'schema':'hoplite_r43_fresh_static/1','saved':False,'trials':[],'author_approved':False,'installed':False,'source':{'path':SOURCE.relative_to(ROOT).as_posix(),'sha256':sha(SOURCE)},'scope':'Fresh native body; one static reference stance with new end-grip shovel. No old pose or action transferred.'}
out=H/'out';out.mkdir(exist_ok=True)
for lean in (35,):
    for n,M in base.items():pb[n].matrix_basis=M
    bpy.context.view_layer.update()
    P=heads['pelvis'].copy();P.z=.84;P.y=.015
    C=Matrix.Translation(P)@Matrix.Rotation(math.radians(lean),4,'X')@Matrix.Translation(-heads['pelvis']);assign('pelvis',C@rest['pelvis'])
    legs={s:plant(s) for s in 'lr'}; old_anchor=(W@pb['spine_03'].matrix).translation.copy(); M=W@pb['spine_01'].matrix; R=Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3(); B=R.to_4x4(); B.translation=M.translation; assign('spine_01',B); body_shift=(W@pb['spine_03'].matrix).translation-old_anchor
    shield.matrix_world=W@pb['spine_02'].matrix@mount
    body={b.name:b.matrix_basis.copy() for b in pb}
    for pitch,sidepitch,toolroll in [(70,12,0)]:
        d=Vector((math.sin(math.radians(sidepitch)), -math.cos(math.radians(pitch)), -math.sin(math.radians(pitch)))).normalized()
        tx=(left-d*left.dot(d)).normalized();ty=d.cross(tx).normalized();R=Matrix((tx,ty,d)).transposed()@Matrix.Rotation(math.radians(toolroll),3,'Z')
        for station,tip_y in [(.30,-.70),(.34,-.70)]:
            T=R.to_4x4();T.translation=Vector((.19,tip_y,.01))+body_shift-d*tip
            for n,M in body.items():pb[n].matrix_basis=M
            bpy.context.view_layer.update();solver.reset_motion()
            row={'toolroll':toolroll,'lean':lean,'pitch':pitch,'sidepitch':sidepitch,'station':station,'arms':{},'refusals':[]}
            try:
                declared={}
                for s in 'rl':
                    S=solver._shoulder(s);guide=S+(-left if s=='r' else left)*.09+front*.01-vertical*.23
                    found=False
                    for orbit,channel_sign in [(o,sign) for sign in ((1,-1) if s=='r' else (-1,1)) for o in range(0,360,15)]:
                        # New tool permits a NEW grasp calibration: closed finger anatomy,
                        # not an obsolete shaft socket. Radial hand axis follows
                        # crossbar (RIGHT) or shaft (LEFT); wrist tilt is fitted.
                        f,r,n=solver.axes[s]
                        q=math.radians(orbit)
                        if s=='r':
                            rd=Vector((channel_sign,0,0));fd=Vector((0,math.sin(q),math.cos(q)));nd=rd.cross(fd)
                        else:
                            rd=Vector((0,0,channel_sign));fd=Vector((math.cos(q),math.sin(q),0));nd=fd.cross(rd)
                        channel=Vector((.22663,.41544,.88094)).normalized() if s=='l' else r; cf=(f-channel*f.dot(channel)).normalized(); cn=cf.cross(channel) if s=='l' else channel.cross(cf); Rh=Matrix((fd,rd,nd)).transposed()@Matrix((cf,channel,cn)).transposed().inverted()
                        G=Rh.to_4x4()
                        # Finger-loop center in hand-bone coordinates, derived
                        # from the unchanged source fingers; frozen for the take.
                        inv=(W@pb['hand_'+s].matrix).inverted()
                        observations=json.loads((H/'closed_hand_observations.json').read_bytes())[s]['finger_joints']
                        cavity=Vector([sum(observations[f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)])
                        center=Vector((-.10 if s=='r' else 0,0,0 if s=='r' else station))
                        G.translation=center-Rh@cavity
                        Mh=T@G;palm=(Mh.to_3x3()@solver.axes[s][2]).z
                        if (s=='l' and palm<=.01) or (s=='r' and palm>=-.01):continue
                        try:
                            E,fit=solver.solve(s,Mh,guide,previous=None);solver.apply(s,Mh,E)
                            row['arms'][s]={'fit':fit,'orbit':orbit,'S':list(S),'E':list(E),'W':list(Mh.translation),'palm_z':palm};declared[s]=G;found=True;break
                        except ArmFitError as e:
                            refuse={'side':s,'orbit':orbit,'reason':str(e),'S':list(S),'W':list(Mh.translation)};row['refusals'].append(refuse)
                            if False:
                                try:
                                    E,fit,fine=select_static_fine(solver,s,Mh,guide);refuse['fine']=fine
                                    if E is not None:
                                        solver.apply(s,Mh,E);row['arms'][s]={'fit':fit,'orbit':orbit,'S':list(S),'E':list(E),'W':list(Mh.translation),'palm_z':palm};declared[s]=G;found=True;break
                                except ArmFitError as err:refuse['fine_error']=str(err)
                    if not found:raise ArmFitError('No protected '+s+' grasp')
                tool.matrix_world=T;shield.matrix_world=W@pb['spine_02'].matrix@mount;bpy.context.view_layer.update()
                audit=solver.guard.audit(rig)
                positive={s:(W@pb['hand_'+s].matrix).to_3x3()@solver.axes[s][0] for s in 'lr'}
                if any(positive[s].normalized().dot(((W@pb['hand_'+s].matrix).translation-(W@pb['lowerarm_'+s].matrix).translation).normalized())<math.cos(math.radians(30)) for s in 'lr'):raise ValueError('Saved signed wrist cone refused')
                if not audit['passed']:raise ValueError(audit['failures'])
                row['geometry']=helpers.geometry(rig,source_skin)
                geo=row['geometry']
                if any(geo[s]['new_skin_faces_vs_original'] or any(geo[s][q].values()) for s in 'lr' for q in ('shield','full_arm_shield')):row['equipped_contacts_open']=True
                if any(geo['shield_cuirass']['narrow_phase'].values()):raise ValueError('Shield/coat contact')
                after=c.capture_assets()
                if after['rest']!=assets0['rest'] or any(after['meshes'][n]!=v for n,v in assets0['meshes'].items() if n!='B3_Shovel'):raise ValueError('Protected character assets changed')
                row.update(passed=True,native_guard=audit,legs=legs,tool_matrix=mat(T),declared_G={s:mat(declared[s]) for s in 'lr'},feet={s:mat(feet[s]) for s in 'lr'})
                scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1);scene['hoplite_motion_status']='DIAGNOSTIC_NATIVE_CHECKS_PASS_CONTACTS_OPEN';scene['hoplite_motion_scope']='R43_UNAPPROVED_POSE_DIAGNOSTIC_COSTUME_AND_GRASP_FIT_OPEN'
                dest=out/'fresh_end_grip_ae.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest));report.update(saved=True,winner=row,scene={'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)})
            except Exception as e:row.update(passed=False,error=str(e))
            report['trials'].append(row);print('FRESH_TRIAL',lean,pitch,sidepitch,station,row.get('error'),list(row['arms']),flush=True)
            if report['saved']:break
        if report['saved']:break
    if report['saved']:break
(out/'fresh_end_grip_ae.json').write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf-8')
print('FRESH_RESULT',report['saved'],len(report['trials']),flush=True)
