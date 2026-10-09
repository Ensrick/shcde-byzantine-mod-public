"""Reference-led body/arms, then native wrist tilt fitted to real tube channel.

Static only. This narrows geometric grasp error without changing joint limits,
source bone geometry, closed fingers or the author's underside hold.
"""
from pathlib import Path
H=Path(__file__).resolve().parent
setup=(H/'build_static_u_native.py').read_text().split('report={')[0]
exec(compile(setup,str(H/'build_static_u_native.py'),'exec'),globals())
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update()
P=heads['pelvis'].copy();P.z=.84;P.y=.015
C=Matrix.Translation(P)@Matrix.Rotation(math.radians(35),4,'X')@Matrix.Translation(-heads['pelvis'])
assign('pelvis',C@rest['pelvis']);legs={s:plant(s) for s in 'lr'}
M=W@pb['spine_01'].matrix;B=(Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3()).to_4x4();B.translation=M.translation
assign('spine_01',B);shield.matrix_world=W@pb['spine_02'].matrix@mount;solver.reset_motion()
targets={'l':Vector((.20,-.53,.70)),'r':Vector((-.14,-.32,1.055))}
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
    for angle in (tuple(range(0,360,10)) if s=='l' else (0,5,-5,10,-10,15,-15,20,-20,25,-25,30,-30)):
        E=O+radius*(v*math.cos(math.radians(angle))+w*math.sin(math.radians(angle)))
        if E.z>S.z-.03 or (s=='l' and E.x<S.x-.08) or (s=='r' and E.x>S.x-.035):continue
        a=(Wr-E).normalized();se=S-E;fd=(se-a*se.dot(a)).normalized()
        hinge=(S-E).cross(Wr-E).normalized();neutral=-hinge if s=='l' else hinge
        for sup in ([60,50,40,30,20,10,0,-10,-20,-30,-40,-50,-60] if s=='l' else [-30,-35,-40,-45,-50,-55,-60,-25,-20,-15,-10,-5,0,5,10,15,20,25,30,35,40,45,50,55,60]):
            n=neutral*math.cos(math.radians(sup))+fd*math.sin(math.radians(sup))
            r=n.cross(a) if s=='l' else a.cross(n)
            if (s=='l' and n.z<.08) or (s=='r' and n.z>-.08):continue
            for tilt,deviation in (tuple((ext,dev) for ext in (-20,-10,0,10,20) for dev in (-10,0,10)) if s=='l' else ((0,0),)):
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
dest=H/'out/fresh_end_grip_ak.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
row={'passed':True,'arms':arms,'native_guard':audit,'legs':legs,'geometry':geometry,
     'tool_matrix':mat(T),'declared_G':{s:mat(declared[s]) for s in 'lr'},'feet':{s:mat(feet[s]) for s in 'lr'},
     'actual_grasp_verified':False,'equipped_contacts_open':True,'contact_axis_fit':contact,
     'blade_bottom_z':min((T@v.co).z for v in tool.data.vertices)}
report={'schema':'hoplite_r43_reference_led_static/1','saved':True,'scene':{'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)},
        'winner':row,'trials':fits,'author_approved':False,'installed':False,
        'scope':'Reference arm landmarks first; fit original closed-finger tube direction with native wrist tilt. Exact surface contact/equipped clearance pending.'}
(H/'out/fresh_end_grip_ak.json').write_text(json.dumps(report,indent=2)+'\n');print('REFERENCE_GRASP_SAVED',json.dumps(contact),json.dumps(arms),row['blade_bottom_z'])
