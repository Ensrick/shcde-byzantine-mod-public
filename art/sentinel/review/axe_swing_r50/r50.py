"""Complete equipped one-handed axe cut from original UAL2 B + recovery."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
MEDIA=Path('D:/CodexArtReviews/sentinel_axe_swing_r50');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r50_checkpoint',HERE.parent/'walk_free_swing_r48/r48.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
n=r.n;a=r.a;SOURCE=r.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Axe_Swing_R50.blend';DURATION=1.8
assert a.c.shot.sha(SOURCE)=='279b0708601ddc10169d312066ceac857ecc4a3bfa7eaa5f51bb9c12dd06a429'
n.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.DONOR=ROOT/'art/shared_humanoid/assets/UAL2_Standard.glb';a.CLIPS={'swing':'Sword_Regular_B + Sword_Regular_B_Rec'};a.ACTIONS={'swing':'Sentinel_Axe_Swing_R50'};a.DURATIONS={'swing':DURATION}
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8',newline='\r\n')
a.write=write
pose=r.pose
root=a.m.prior.prior.source
oldshow=root.old.show

def frame(sen,p,kind,j):
    f=r.a.frame_original(sen,p,kind,j) if hasattr(r.a,'frame_original') else {'pose':p,'bow':p.m['hand_l']@Matrix(a.MOUNT['bow_mount']),'nock':(p.m['hand_l']@Matrix(a.MOUNT['bow_mount']))@Vector(a.MOUNT['rest_nock']),'arrow':None,'phase':j+1,'block':'swing','time_s':j/64*DURATION}
    return f
a.frame=frame

def show(sen,f):
    oldshow(sen,f)
    for ob in [sen.bow,sen.string,sen.arrow,sen.shield,bpy.data.objects['Sentinel_Shield_Held']]:ob.hide_render=True
    p=f['pose'];sen.axe.matrix_basis=sen.H@p.m['hand_r']@sen.axe_mount;sen.axe.hide_render=False
    sen.shield_mount.matrix_basis=sen.H@p.m['lowerarm_l']@sen.held_mount
    for ob in sen.review_shield:ob.hide_render=False
    bpy.context.view_layer.update()
root.old.show=show

def setup(candidate=False):
    sen=a.setup(candidate);sen.rig.animation_data.action=None
    sen.tt.rotation_euler.z=0
    sen.axe=bpy.data.objects['Sentinel_Hand_Axe'];sen.axe.parent=sen.tt;sen.axe.parent_type='OBJECT';sen.axe.parent_bone='';sen.axe.matrix_parent_inverse=Matrix.Identity(4);sen.axe.constraints.clear();sen.axe.animation_data_clear();sen.axe.hide_render=sen.axe.hide_viewport=False
    sen.axe_mount=sen.sock_r.copy()
    sen.shield_mount=sen.review_shield[0].parent
    assert all(ob.parent==sen.shield_mount for ob in sen.review_shield)
    shield_world=sen.shield_mount.matrix_world.copy();sen.shield_mount.parent=sen.tt;sen.shield_mount.parent_type='OBJECT';sen.shield_mount.parent_bone='';sen.shield_mount.matrix_parent_inverse=Matrix.Identity(4);sen.shield_mount.constraints.clear();sen.shield_mount.animation_data_clear();sen.shield_mount.matrix_world=shield_world
    sen.torso=[ob for ob in sen.torso if ob not in sen.review_shield]
    data=read('fitted.json') if (HERE/'fitted.json').is_file() else None
    if data:
        sen.axe_mount=Matrix(data['axe_mount']);sen.held_mount=Matrix(data['held_mount'])
    return sen
def read(name):return json.loads((HERE/name).read_text())

def contacts(sen,p,j,sel,allowed,boot):
    sen.rig.animation_data.action=None;sen.tt.rotation_euler.z=0;show(sen,frame(sen,p,'swing',j));hits,regions=a.a.totals(sen,sel,allowed)
    q={s:a.a.quiver_contacts(sen,sel,s) for s in 'lr'};grip=sen.H@(p.m['hand_r']@sen.axe_mount).translation
    axe={ob.name:a.c.bs.crossings_away(sen.axe,[ob],[grip],.12) for ob in sen.body+sen.review_shield+[sen.quiver]}
    # Shield is separately checked against body; zero exemption for armor or quiver.
    def tree(ob):
        co,tr=a.c.bs.hc.ac.world_mesh(ob)
        return BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True)
    parts=[tree(part) for part in sen.review_shield]
    shield={ob.name:sum(len(part.overlap(tree(ob))) for part in parts) for ob in sen.body+[sen.quiver]}
    return {'phase':j/64,'body_hits':hits,'body_regions':regions,'quiver':q,'axe':{k:v for k,v in axe.items() if v},'shield':{k:v for k,v in shield.items() if v},'sole':a.sole(sen,boot),'elbow':{s:math.degrees((p.head('lowerarm_'+s)-p.head('upperarm_'+s)).angle(p.head('hand_'+s)-p.head('lowerarm_'+s))) for s in 'lr'},'wrist':{s:a.c.br.wrist_bend(p,s,sen.grip[s]['straight']) for s in 'lr'}}

def prepare():
    sen=setup();rig=sen.rig;boot=a.boots(sen);sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen)
    rig.animation_data.action=bpy.data.actions['Sentinel_Alert_Idle_R39'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update();base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data.action=None
    old=set(bpy.data.objects);acts=set(bpy.data.actions);bpy.context.scene.render.fps=30;bpy.ops.import_scene.gltf(filepath=str(a.DONOR));src=next(o for o in set(bpy.data.objects)-old if o.type=='ARMATURE')
    for ob in set(bpy.data.objects)-old:
        if ob.type=='MESH':ob.hide_render=ob.hide_viewport=True
    actions={ac.name.split('.')[0]:ac for ac in set(bpy.data.actions)-acts};raw=[]
    for clip in ['Sword_Regular_B','Sword_Regular_B_Rec']:
        ac=actions[clip];a.ac.play(src,ac);lo,hi=ac.frame_range
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        tmp=a.ac.retarget_action(src,rig,range(math.floor(lo),math.ceil(hi)+1),'R50_RAW_'+clip);a.ac.play(rig,tmp)
        rows=[]
        for j in range(round(hi-lo)+1):
            bpy.context.scene.frame_set(round(lo+j));bpy.context.view_layer.update();rows.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
        raw.append(rows)
    rig.animation_data.action=None
    def interpolate(rows,t):
        f=max(0,min(1,t))*(len(rows)-1);i=min(len(rows)-2,math.floor(f));w=f-i
        return {name:Matrix.LocRotScale(rows[i][name].translation.lerp(rows[i+1][name].translation,w),rows[i][name].to_quaternion().slerp(rows[i+1][name].to_quaternion(),w),Vector((1,1,1))) for name in rows[i]}
    fitted=[];raw_transfer=[]
    for j in range(65):
        u=j/64;b=interpolate(raw[0],u/.40) if u<=.40 else interpolate(raw[1],(u-.40)/.60)
        raw_transfer.append(b.copy())
        for name in sen.digits:b[name]=base[name].copy()
        # Original fist / neutral wrist controls, compact protected shield arm.
        for name in ['clavicle_l','upperarm_l','lowerarm_l','hand_l','hand_r']:b[name]=base[name].copy()
        p=pose(sen,b)
        # Open the shield elbow and carry in front of the cuirass, away from hips.
        p.rotate('lowerarm_l',Quaternion(p.axis('upperarm_l',0),math.radians(75-a.a.left_signed(p))))
        p.rotate('upperarm_l',Quaternion(sen.chest_front(p),math.radians(12)))
        p.rotate('upperarm_l',Quaternion(sen.chest_rot(p)@Vector((1,0,0)),math.radians(15)))
        # Offset only the rigid body's height to put actual boots on the review floor.
        sen.apply(p);lowest=min(a.sole(sen,boot).values());p.apply('pelvis',Matrix.Translation(Vector((0,0,-lowest+.001))))
        clean={name:Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()};fitted.append(clean)
    # Close the small source recovery endpoint residual over its final quarter.
    for j in range(49,65):
        w=(j-48)/16;w=w*w*(3-2*w)
        for name in fitted[j]:
            m=fitted[j][name];start=fitted[0][name];end=fitted[-1][name]
            q=m.to_quaternion()@(end.to_quaternion().inverted()@start.to_quaternion()).slerp(Quaternion(),1-w)
            fitted[j][name]=Matrix.LocRotScale(m.translation+w*(start.translation-end.translation),q,Vector((1,1,1)))
    first=pose(sen,fitted[0]);p=pose(sen,fitted[11]);pm=p.m['hand_r']@sen.sock_r
    head=Vector((.12,0,.35));v=(pose(sen,fitted[12]).m['hand_r']@sen.sock_r@head)-(pose(sen,fitted[10]).m['hand_r']@sen.sock_r@head)
    local=pm.to_3x3().inverted()@v;roll=math.atan2(local.y,local.x);sen.axe_mount=sen.sock_r@Matrix.Rotation(roll,4,'Z')
    center=(first.head('lowerarm_l')+first.head('hand_l'))/2+Vector((.07,-.12,.03))
    original_center=Vector((0,.223,1.0955));original=sen.H.inverted()@sen.shield_mount.matrix_world
    world=Matrix.Translation(center)@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(-original_center)@original
    sen.held_mount=first.m['lowerarm_l'].inverted()@world
    write('fitted.json',{'basis':{'swing':fitted},'mount':a.MOUNT['bow_mount'],'rest_nock':a.MOUNT['rest_nock'],'axe_mount':sen.axe_mount,'held_mount':sen.held_mount,'source_sha256':a.c.shot.sha(SOURCE),'donor_sha256':a.c.shot.sha(a.DONOR),'reference_clips':['Sword_Regular_B','Sword_Regular_B_Rec'],'duration_s':DURATION,'weapon_edge_roll_deg':math.degrees(roll)})
    write('raw_transfer.json',{'basis':raw_transfer,'reference':'Original UAL2 B+recovery rest-aware transfer; before fitted shield arm/grip/floor/endpoint corrections'})
    rows=[];root.OUT=OUT
    for j in range(0,65,4):
        p=pose(sen,fitted[j]);c=contacts(sen,p,j,sel,allowed,boot);rows.append(c);print('R50 RECIPE',j,c,flush=True)
        if j in (0,12,24,36,48,64):
            f=frame(sen,p,'swing',j)
            for view,angle in [('front',0),('right',90),('quarter',45)]:root.render(sen,f,'recipe_'+view,angle)
    write('recipe_contacts.json',{'rows':rows,'coverage':'17 complete equipped fitted keys. Reopened keys/midpoints and all production pixels separate.'})
def build():
    n.build()
    bpy.data.actions[a.ACTIONS['swing']]['review']='R50 complete one-handed axe swing; current gear rendered by scoped adapter; pending author'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    q=read('preservation.json');q['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',q)
def audit():
    sen=setup(True);boot=a.boots(sen);sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);rows=[]
    for j in range(129):
        f=n.native(sen,'swing',j/128);p=f['pose'];c=contacts(sen,p,j/2,sel,allowed,boot);rows.append(c)
        if j%16==0:print('R50 NATIVE',j,c,flush=True)
    write('audit.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'rows':rows,'coverage':'Selected actual dressed arm/body surfaces and capped containment, both arms/quiver, actual axe/body/shield/quiver outside12cm fist grasp exclusion, shield/body/quiver without exemption, weighted boot soles, wrist/elbow measures. Not continuous dynamics/cloth/all leg-skirt contacts or game acceptance.'})
def clips():
    sen=setup(True);root.OUT=OUT
    for j in range(46):
        f=n.native(sen,'swing',j/45);f['phase']=j+1
        for view,angle in [('front',0),('left',-90),('right',90),('rear',180),('quarter',45)]:root.render(sen,f,'swing_'+view,angle)
        root.render(sen,f,'swing_game',45,True)
        if j%8==0:print('R50 RENDER',j,flush=True)
    write('review_inputs.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'source_sha256':a.c.shot.sha(SOURCE),'donor_sha256':a.c.shot.sha(a.DONOR),'views':['front','left','right','rear','quarter','game'],'samples_per_view':46,'duration_s':DURATION,'author_review':'pending'})
if __name__=='__main__':{'prepare':prepare,'build':build,'fresh':n.fresh,'audit':audit,'clips':clips}[sys.argv[sys.argv.index('--')+1]]()
