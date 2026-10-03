"""Supported full-body coordination and feasible nocking trajectory for R21."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r21_common',HERE/'common.py');c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
sp=importlib.util.spec_from_file_location('r21_bow',HERE/'bow.py');bm=importlib.util.module_from_spec(sp);sp.loader.exec_module(bm)
sp=importlib.util.spec_from_file_location('r21_geometry_build',HERE.parent/'border_shot_r20/geometry.py');geom=importlib.util.module_from_spec(sp);sp.loader.exec_module(geom)
sp=importlib.util.spec_from_file_location('r21_arm',HERE.parent/'border_shot_r20/fit.py');fit=importlib.util.module_from_spec(sp);sp.loader.exec_module(fit)
def flex_setup(sen):
    source=c.source_frames(sen)[20]
    sen.arrow_pass,_=sen.arrow_rest(source['pose'],source['bow'])
    sen.bow_mesh_frame=c.bs.SOL_BOW;sen.bow_reference=c.bs.sg.model_data()['variants']['foot'];sen.r21_api=c
    sen.flex=bm.Bow(sen);return sen.flex
def envelope(phase):
    keys=[(1,0.),(4,.20),(6,.12),(9,.38),(15,.86),(20,1.),(22,1.),(24,.96),(28,.42),(32,0.)]
    for (x,a),(y,b) in zip(keys,keys[1:]):
        if x<=phase<=y:return a+(b-a)*c.bs.smooth((phase-x)/(y-x))
    return 0.
def build():
    sen=c.setup();fit.calibrate(sen);fs=c.source_frames(sen);flex=flex_setup(sen)
    selection=geom.v.c.regions(sen);permissions=geom.v.seam_permissions(sen)
    base=fs[0]['pose'];feet={s:base.m['foot_'+s].copy() for s in 'lr'}
    knees={s:base.head('calf_'+s)-base.head('thigh_'+s) for s in 'lr'}
    signs=c.br.hinge_signs(base);rows=[];report=[];previous=None
    for f in fs:
        phase=f['phase'];p=f['pose'].clone();e=envelope(phase)
        shift=Vector((-.038*e,-.010*e,-.004-.035*e));original=p.m['spine_01'].copy()
        old_pelvis=p.m['pelvis'].copy();turn=Quaternion(Vector((0,0,1)),math.radians(-30*e))
        p.set('pelvis',Matrix.Translation(old_pelvis.translation+shift)@turn.to_matrix().to_4x4()@old_pelvis.to_3x3().to_4x4())
        # Keep the source chest/head/arm coordination while sharing its global
        # turn with the moving hips instead of accumulating more waist twist.
        p.set('spine_01',Matrix.Translation(shift)@original)
        leg={}
        for side in 'lr':
            foot=feet[side];pole=knees[side].copy();pole.z=0
            if pole.length<.01:pole=Vector((0,-1,0))
            short,bend=c.br.hinge_limb(p,'thigh_'+side,'calf_'+side,foot.translation,pole,signs['thigh_'+side])
            p.set('foot_'+side,Matrix.Translation(p.head('foot_'+side))@foot.to_3x3().to_4x4())
            assert short<1e-5,short
            leg[side]={'knee_flexion_deg':bend,'ankle_error_m':(p.head('foot_'+side)-foot.translation).length}
        prepare=0. if phase<7 or phase>14 else c.bs.smooth((phase-6)/3) if phase<=9 else 1-c.bs.smooth((phase-9)/5)
        if 25<=phase<=29:prepare=.6*math.sin(math.pi*(phase-25)/4)
        f['bow'].translation+=shift+Vector((0,-.10*prepare,-.12*prepare))
        if f['arrow'] is not None:f['arrow'].translation+=shift
        f['nock']+=shift
        bow=f['bow'];nock=bow.inverted()@f['nock'];roll=0.
        grip=Matrix(json.loads((HERE.parent/'border_shot_r20/fitting.json').read_text())['grip'])
        if 7<=phase<=29:

            source=p.clone();guide=previous if previous else source;choices=[]
            for sw in range(-180,180,5):
                for left_roll in range(-90,91,10):
                    test,r=fit.c.natural_arm(sen,source,'l',bow.translation,sw,left_roll)
                    if r['short_mm']>.1 or r['elbow_deg']<12 or r['elbow_deg']>145:continue
                    b=test.m['hand_l']@grip
                    raw=b.inverted()@(p.m['hand_r']@sen.sock_r).translation
                    rot=math.atan2(raw.x,-raw.y) if 9<=phase<=21 else 0.
                    b=b@Matrix.Rotation(rot,4,'Z')
                    continuity=sum(fit.angle(test.m[n].to_quaternion(),guide.m[n].to_quaternion())**2 for n in ('upperarm_l','lowerarm_l','hand_l'))
                    source_cost=sum(fit.angle(test.m[n].to_quaternion(),source.m[n].to_quaternion())**2 for n in ('upperarm_l','lowerarm_l','hand_l'))
                    pose_weight=0. if phase<9 else 1. if phase<=21 else 1-c.bs.smooth((phase-21)/7)
                    up=b.to_3x3().col[2].dot(Vector((0,0,1)))
                    cost=.25*continuity+.08*source_cost+pose_weight*(150*(raw.z-float(flex.rest_nock[2]))**2+2*(1-up)**2)
                    choices.append((cost,test,b,r,rot))
            if not choices:raise RuntimeError('No natural bow arm '+str(phase))
            best=None
            for item in sorted(choices,key=lambda x:x[0]):
                sen.apply(item[1]);check=geom.v.check(sen,selection,permissions)[0]['l']
                if sum(check['surface_pairs'].values())+sum(check['contained_points'].values())==0:best=item;break
            if best is None:raise RuntimeError('No clear bow arm '+str(phase))
            p=best[1];bow=best[2];roll=best[4]
        if 9<=phase<=21:
            raw=bow.inverted()@(p.m['hand_r']@sen.sock_r).translation
            radial=math.hypot(raw.x,raw.y);draw=max(sen.brace,radial)
            rest_z=float(flex.rest_nock[2])
            goal=bow@Vector((0.,-draw,rest_z))
            source=p.clone();best=None;right_candidates=[]
            for sw in range(-180,180,5):
                for roll_r in range(-60,61,15):
                    test,r=fit.c.natural_arm(sen,source,'r',goal,sw,roll_r)
                    if r['short_mm']>.1 or r['elbow_deg']<12 or r['elbow_deg']>145:continue
                    guide=previous if previous else source
                    cost=sum(fit.angle(test.m[n].to_quaternion(),guide.m[n].to_quaternion())**2 for n in ('upperarm_r','lowerarm_r','hand_r'))
                    cost+=.4*sum(fit.angle(test.m[n].to_quaternion(),source.m[n].to_quaternion())**2 for n in ('upperarm_r','lowerarm_r'))
                    right_candidates.append((cost,test,r,sw,roll_r))
            for item in sorted(right_candidates,key=lambda x:x[0]):
                sen.apply(item[1]);check=geom.v.check(sen,selection,permissions)[0]['r']
                hits=sum(check['surface_pairs'].values())+sum(check['contained_points'].values())
                if hits==0:best=item;break
            if best is None:raise RuntimeError('No supported draw arm '+str(phase))
            p=best[1];f['nock']=(p.m['hand_r']@sen.sock_r).translation
            f['arrow']=c.bs.frame_z(f['nock'],(bow@sen.arrow_pass-f['nock']).normalized(),c.bs.ARROW_ROLL,c.bs.UP)
        else:
            # Clear the braced string from the forearm and head by turning only
            # the bow around its round handle; grip centre/long axis stay fixed.
            best_carry=None
            for degrees in (0,15,-15,30,-30,45,-45,60,-60,90,-90,120,-120,180):
                carry=bow@Matrix.Rotation(math.radians(degrees),4,'Z');trial={**f,'pose':p,'bow':carry,'nock':carry@Vector(flex.rest_nock)}
                sen.show(trial);flex.apply(trial)
                grip_world=sen.H@carry.translation;right_world=sen.H@(p.m['hand_r']@sen.sock_r).translation
                hits=sum(c.bs.crossings_away(obj,sen.body+sen.review_shield+[sen.quiver],[grip_world,right_world],.12) for obj in (sen.bow,sen.string))
                if hits==0:best_carry=(carry,degrees);break
            if best_carry is None:raise RuntimeError('No clear braced bow '+str(phase))
            bow=best_carry[0];roll+=math.radians(best_carry[1]);f['nock']=bow@Vector(flex.rest_nock)
        f.update({'pose':p,'bow':bow,'basis':p.basis()})
        # Verify mechanical feasibility before any expensive render.
        print('## R21 solve',phase,list(bow.inverted()@f['nock']),flush=True)
        b,pts,k,brpt=flex.solve(bow.inverted()@f['nock'])
        f['r21_body']={'hip_turn_deg':-30*e,'pelvis_shift_m':list(shift),'legs':leg,'bow_grip_axial_roll_deg':math.degrees(roll)}
        report.append({'phase':phase,**f['r21_body'],'bow':brpt,'nock_bow_local':list(bow.inverted()@f['nock'])})
        previous=p;rows.append(f)
    # Exact return, preserving source R20 rest stance.
    rows[-1]={**rows[0],'phase':32,'pose':rows[0]['pose'].clone()}
    c.write('frames.json',{'source':'../border_shot_r20/frames.json','frames':[{k:c.shot.plain(v) for k,v in f.items() if k!='pose'} for f in rows]})
    c.write('mechanics.json',{'selection':flex.selection,'frames':report,'model':'Inextensible centreline segments, fixed string portions, smooth distributed limb curvature; geometric approximation, no measured laminate/stiffness/draw-weight certification.'})
    print('## R21 coordinated body and fixed string feasibility',len(rows),flush=True)
def frames(sen):return c.a.frames(sen)
def show(sen,f):
    sen.show(f);return sen.flex.apply(f)
def render(sen,f,label,angle,native=False):
    show(sen,f);sen.tt.rotation_euler.z=math.radians(angle)
    if native:
        cfg=json.loads((c.ART/'hoplite/game_ready_r1/sprite_config.json').read_text());c.shot.current.h.render.rs.Camera(cfg)
    else:
        scene=bpy.context.scene;scene.render.resolution_x=420;scene.render.resolution_y=480
        cam=bpy.data.objects['Sentinel_Body_Review_Camera'];scene.camera=cam;cam.data.ortho_scale=2.65
        cam.location=(0,-8,3.9);cam.rotation_euler=(Vector((0,-.10,1.05))-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update();bpy.context.scene.render.filepath=str(c.OUT/f'{label}_shot_{f["phase"]:02}.png');bpy.ops.render.render(write_still=True)
def proof():
    sen=c.setup();flex_setup(sen);fs=frames(sen)
    front=sen.H.to_3x3()@sen.chest_front(fs[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for phase in (1,9,16,21):
        for name,angle in [('close',45),('front',zero),('side',zero+90)]:render(sen,fs[phase-1],name,angle)
        print('## R21 proof',phase,flush=True)
if __name__=='__main__':{'build':build,'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
