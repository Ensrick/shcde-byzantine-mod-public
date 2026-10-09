"""Reference-led natural arm chains first; actual new tool fitted second.

Original anatomy policy, limb lengths and closed fingers remain unchanged.
Tool/finger surface fit is separately open; static diagnostic only.
"""
from pathlib import Path
H=Path(__file__).resolve().parent
setup=(H/'build_static_u_native.py').read_text().split('report={')[0]
exec(compile(setup,str(H/'build_static_u_native.py'),'exec'),globals())
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update()
P=heads['pelvis'].copy();P.z=.84;P.y=.015
C=Matrix.Translation(P)@Matrix.Rotation(math.radians(35),4,'X')@Matrix.Translation(-heads['pelvis'])
assign('pelvis',C@rest['pelvis'])
legs={s:plant(s) for s in 'lr'}
M=W@pb['spine_01'].matrix; B=(Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3()).to_4x4();B.translation=M.translation
assign('spine_01',B)
shield.matrix_world=W@pb['spine_02'].matrix@mount
solver.reset_motion()
# The author marks LH upper arm nearly down, RH upper arm outward/back;
# both elbows below their shoulders. Hand locations use native limb reach.
targets={'l':Vector((.13,-.43,.755)),'r':Vector((-.14,-.32,1.055))}
guides={'l':Vector((.27,-.32,.85)),'r':Vector((-.20,-.10,1.18))}
body={b.name:b.matrix_basis.copy() for b in pb}
arms={};fits=[]
for s in 'rl':
    S=solver._shoulder(s); Wr=targets[s]; O,radius,axis=solver._circle(s,S,Wr)
    v=guides[s]-O;v=(v-axis*v.dot(axis)).normalized(); w=axis.cross(v).normalized()
    f0,r0,n0=solver.axes[s]; axes_inv=Matrix((f0,r0,n0)).transposed().inverted()
    selected=None
    for angle in (0,5,-5,10,-10,15,-15,20,-20,25,-25,30,-30):
        E=O+radius*(v*math.cos(math.radians(angle))+w*math.sin(math.radians(angle)))
        if E.z>S.z-.03:continue
        if s=='l' and E.x<S.x-.08:continue
        if s=='r' and E.x>S.x-.035:continue
        a=(Wr-E).normalized();se=S-E;fd=(se-a*se.dot(a)).normalized()
        hinge=(S-E).cross(Wr-E).normalized();neutral=-hinge if s=='l' else hinge
        for sup in ([45,50,55,60,40,35,30,25,20,15,10,5,0,-5,-10,-15,-20,-25,-30,-35,-40,-45,-50,-55,-60] if s=='l' else [-30,-35,-40,-45,-50,-55,-60,-25,-20,-15,-10,-5,0,5,10,15,20,25,30,35,40,45,50,55,60]):
            n=neutral*math.cos(math.radians(sup))+fd*math.sin(math.radians(sup))
            r=n.cross(a) if s=='l' else a.cross(n)
            if (s=='l' and n.z<.08) or (s=='r' and n.z>-.08):continue
            Rh=Matrix((a,r,n)).transposed()@axes_inv
            Mh=Rh.to_4x4();Mh.translation=Wr
            pred=solver._predict(s,S,E,Mh);reasons,metrics=solver._physical(s,S,E,Mh,pred)
            fits.append({'side':s,'guide_orbit':angle,'sup':sup,'reasons':reasons,'metrics':metrics,'E':list(E)})
            if reasons:continue
            solver.apply(s,Mh,E)
            arms[s]={'S':list(S),'E':list(E),'W':list(Wr),'palm_z':n.z,'orbit':angle,'fit':metrics}
            selected=Mh;break
        if selected is not None:break
    if selected is None:
        (H/'out/reference_landmarks_af_refused.json').write_text(json.dumps({'side':s,'fits':fits},indent=2)+'\n')
        raise ValueError('Reference arm refused '+s)
audit=solver.guard.audit(rig)
assert audit['passed'],audit['failures']
observations=json.loads((H/'closed_hand_observations.json').read_bytes())
cavities={}
hands={s:W@pb['hand_'+s].matrix for s in 'lr'}
for s in 'lr':
    obs=observations[s]['finger_joints']
    cavity=Vector([sum(obs[f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)])
    cavities[s]=hands[s]@cavity
cross=(hands['r'].to_3x3()@solver.axes['r'][1]).normalized()
d=(cavities['l']-cavities['r']).normalized();x=cross.copy()
for i in range(8):
    x=(cross-d*cross.dot(d)).normalized()
    top=cavities['r']+x*.065
    d=(cavities['l']-top).normalized()
y=d.cross(x).normalized();x=y.cross(d).normalized()
T=Matrix((x,y,d)).transposed().to_4x4();T.translation=cavities['r']+x*.065
tool.matrix_world=T;shield.matrix_world=W@pb['spine_02'].matrix@mount
bpy.context.view_layer.update()
declared={s:T.inverted()@hands[s] for s in 'lr'}
geometry=helpers.geometry(rig,source_skin)
assets1=c.capture_assets()
assert assets1['rest']==assets0['rest']
assert all(assets1['meshes'][n]==value for n,value in assets0['meshes'].items() if n!='B3_Shovel')
scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1)
scene['hoplite_motion_status']='DIAGNOSTIC_NATIVE_CHECKS_PASS_CONTACTS_OPEN'
scene['hoplite_motion_scope']='R43_REFERENCE_LANDMARK_STATIC_FINGER_TOOL_CONTACT_OPEN'
dest=H/'out/fresh_end_grip_af.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
row={'passed':True,'arms':arms,'native_guard':audit,'legs':legs,'geometry':geometry,
     'tool_matrix':mat(T),'declared_G':{s:mat(declared[s]) for s in 'lr'},'feet':{s:mat(feet[s]) for s in 'lr'},
     'actual_grasp_verified':False,'equipped_contacts_open':True,'station':(cavities['l']-T.translation).length,
     'right_crossbar_alignment_dot':abs(x.dot(cross)),'blade_bottom_z':min((T@v.co).z for v in tool.data.vertices),
     'tool_channel_in_hand':{s:list(hands[s].to_3x3().inverted()@(d if s=='l' else x)) for s in 'lr'}}
report={'schema':'hoplite_r43_reference_led_static/1','saved':True,'scene':{'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)},
        'winner':row,'trials':fits,'author_approved':False,'installed':False,
        'scope':'Natural arms matched to reference first; tool fitted through closed-finger cavity centers. Actual contact fit not certified.'}
(H/'out/fresh_end_grip_af.json').write_text(json.dumps(report,indent=2)+'\n')
print('REFERENCE_STATIC_SAVED',str(dest),json.dumps({s:{k:v for k,v in arms[s].items() if k!='fit'} for s in 'lr'}),row['blade_bottom_z'])
