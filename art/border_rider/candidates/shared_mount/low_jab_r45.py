"""Low second-attack candidate on the R44 native rig; never use the old arm solve."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Euler,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_arm_controls_r44 as build
import arm_controls_r44 as controls
base=build.old.base;OUT=base.ART/'border_rider/review/low_jab_r45'
GLB=base.ART/'shared_humanoid/assets/UAL1_Standard.glb'

class Arm:
    def __init__(self,rig,setup,socket):
        self.rig,self.setup,self.socket=rig,setup,socket
        self.chain=[setup['controls']['Shoulder'],'upperarm_r',setup['controls']['Elbow_Hinge'],
                    'lowerarm_r',setup['controls']['Forearm_Twist'],setup['controls']['Wrist'],'hand_r']
        self.parent=rig.data.bones[self.chain[0]].parent.name
        self.rel={n:rig.data.bones[n].parent.matrix_local.inverted()@rig.data.bones[n].matrix_local for n in self.chain}
        hand=rig.data.bones['hand_r'].matrix_local.inverted()
        kn=hand@rig.data.bones['middle_01_r'].head_local
        bend=hand@rig.data.bones['middle_03_r'].head_local-kn
        self.palm=(bend-kn.normalized()*bend.dot(kn.normalized())).normalized()
        self.lo=np.array([-55,-35,-40,12,-68,-25,-12.],float)
        self.hi=np.array([70,35,40,118,30,25,12.],float)
    def fk(self,x,parent):
        values={'Shoulder':x[:3], 'Elbow_Hinge':(x[3]-self.setup['source_flex_deg'],0,0),
                'Forearm_Twist':(0,x[4],0),'Wrist':(x[5],0,x[6])}
        byname={self.setup['controls'][k]:Euler(tuple(math.radians(float(v)) for v in a),'XYZ').to_matrix().to_4x4()
                for k,a in values.items()}
        result={};p=parent
        for n in self.chain:p=p@self.rel[n]@byname.get(n,Matrix.Identity(4));result[n]=p
        return result
    def features(self,x,parent):
        m=self.fk(x,parent);hand=m['hand_r'];sock=hand@self.socket
        return m,sock.translation,sock.to_3x3().col[2].normalized(),(hand.to_3x3()@self.palm).normalized()
    def solve(self,target,parent,seed,flex_target):
        direction=Vector((-.13,-1,.025)).normalized();target=Vector(target)
        rest=np.array(seed,float);x=np.clip(rest,self.lo,self.hi)
        def error(v):
            m,p,d,palm=self.features(v,parent)
            elbow=m['lowerarm_r'].translation;shoulder=m['upperarm_r'].translation
            # Targets describe the whole connected arm; calibrated native hinge stays fixed.
            return np.r_[np.array(p-target)*35,np.array(d-direction)*12,np.array(palm-Vector((0,0,-1)))*2,
                         max(0,.015-(shoulder.x-elbow.x))*40,(v[3]-flex_target)*.013,
                         (v-rest)*np.array([.004,.012,.009,.002,.004,.018,.018])]
        best=(float('inf'),x.copy())
        for i in range(180):
            r=error(x);score=float(r@r)
            if score<best[0]:best=(score,x.copy())
            j=np.column_stack([(error(np.clip(x+np.eye(7)[k]*.15,self.lo,self.hi))-r)/.15 for k in range(7)])
            step=np.linalg.solve(j.T@j+np.eye(7)*.0005,-j.T@r)
            step=np.clip(step,-5,5);candidate=np.clip(x+step,self.lo,self.hi)
            if np.linalg.norm(candidate-x)<.0001:break
            if float(error(candidate)@error(candidate))>score:
                candidate=np.clip(x+step*.25,self.lo,self.hi)
            x=candidate
        x=best[1];m,p,d,palm=self.features(x,parent)
        return x,{'score':best[0],'target_error_m':(p-target).length,'palm_down_dot':-palm.z,
                  'shaft_forward_dot':d.dot(direction),'grip':list(p),'shaft':list(d),'palm':list(palm),
                  'elbow_outward_m':m['upperarm_r'].translation.x-m['lowerarm_r'].translation.x,
                  'shaft_wrist_gap_m':(m['hand_r'].translation-p).cross(d).length}
    def apply(self,x):
        controls.set_pose(self.rig,self.setup,shoulder=x[:3],elbow_flex=x[3],forearm_roll=x[4],wrist=x[5:])

def bone_mount(obj,rig,bone,local):
    if obj.animation_data:obj.animation_data.action=None
    obj.parent=rig;obj.parent_type='BONE';obj.parent_bone=bone;obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.matrix_basis=Matrix.Translation((0,-rig.data.bones[bone].length,0))@local
    bpy.context.view_layer.update()

def donor_samples():
    before=set(bpy.data.objects);prior=set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    objects=[o for o in bpy.data.objects if o not in before];donor=next(o for o in objects if o.type=='ARMATURE')
    for o in objects:o.hide_render=True
    action=next(a for a in bpy.data.actions if a not in prior and a.name.startswith('Punch_Cross'))
    base.hc.ac.play(donor,action);rows=[]
    for frame in range(11):
        bpy.context.scene.frame_set(frame);m=build.matrices(donor,['pelvis','spine_03','upperarm_r','lowerarm_r','hand_r'])
        u=m['lowerarm_r'].translation-m['upperarm_r'].translation;f=m['hand_r'].translation-m['lowerarm_r'].translation
        rows.append({'frame':frame,'elbow':math.degrees(u.angle(f)),
                     'hand':donor.matrix_world.to_3x3()@(m['hand_r'].translation-m['pelvis'].translation),
                     'chest':donor.matrix_world.to_3x3()@m['spine_03'].to_3x3()})
    for o in objects:bpy.data.objects.remove(o,do_unlink=True)
    return rows,{'author':'Quaternius','license':'CC0','clip':'UAL1 Punch_Cross','frames':[0,10],
                 'file':str(GLB),'sha256':base.sha(GLB),'url':'https://quaternius.com/packs/universalanimationlibrary.html',
                 'adaptation':'Whole-body punch source supplies coordinated upper-body reach, elbow extension and recovery; mounted seat/legs stay anchored. Low spear targets and bounded native arm replace the high unarmed guard. Not cavalry mocap.'}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=json.loads((build.OUT/'rig_checks.json').read_text(encoding='utf-8'))
    assert base.sha(Path(bpy.data.filepath))==source['candidate_sha256']
    rig=bpy.data.objects[base.br.RIG];rig.animation_data.action=None;setup=source['setup']
    controls.validate_structure(rig,setup)
    torso=rig.pose.bones['spine_02'];torso_base=torso.matrix.copy();torso_channel=torso.matrix_basis.copy()
    shield=bpy.data.objects['BR_Chi_Rho_Shield_Arm']
    held=build.matrices(rig,['lowerarm_l'])['lowerarm_l']
    shield_local=(rig.matrix_world@held).inverted()@shield.matrix_world
    bone_mount(shield,rig,'lowerarm_l',shield_local)
    spear=bpy.data.objects['BR_Spear'];spear.hide_render=False
    # Palm center retained. Tilt the rigid shaft inside the unchanged cupped hand.
    socket=base.br.load_grip()['r']['socket'].copy()
    angle=next((float(x.split('=')[1]) for x in sys.argv if x.startswith('--socket=')),-35)
    r=Matrix.Rotation(math.radians(angle),4,'X')@socket;r.translation=socket.translation;socket=r
    bone_mount(spear,rig,'hand_r',socket@Matrix.Translation((0,0,-build.old.ba.SPEAR_GRIP)))
    bpy.data.objects['BR_Spear_Strap'].hide_render=True
    actor=Arm(rig,setup,socket);donor,provenance=donor_samples()
    rows=[];seed=np.array([-15,15,-5,82,-58,0,0.])
    # First inspect drawn-back and extension keys before rendering a complete action.
    for label,frame,target,flex in [('ready',0,(-.35,-.40,1.65),80),
                                   ('drawn_back',0,(-.35,-.32,1.65),100),
                                   ('extended',4,(-.36,-.70,1.69),28)]:
        delta=(donor[frame]['chest']@donor[0]['chest'].inverted()).to_quaternion()
        q=Quaternion().slerp(delta,.25)
        torso.matrix=Matrix.Translation(torso_base.translation)@q.to_matrix().to_4x4()@torso_base.to_3x3().to_4x4()
        bpy.context.view_layer.update();parent=build.matrices(rig,[actor.parent])[actor.parent]
        x,rep=actor.solve(target,parent,seed,flex);actor.apply(x)
        row={'pose':label,'controls':x.tolist(),'metrics':rep};rows.append(row)
        print('## low jab key',row,flush=True)
        if '--solve-only' in sys.argv:continue
        base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
        bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R45_LowJab_Probe')
        for view,d in [('side',(1,0,-.06)),('front',(0,1,-.08)),('threequarter',(1,1,-.12))]:
            base.hc.gk.aim_camera(cam,Vector((-.22,-.38,1.8)),Vector(d),1.85)
            dest=OUT/'probe'/view/(label+'.png');dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
    (OUT/('key_probe_'+str(int(angle))+'.json')).write_text(json.dumps({'keys':rows,'socket':list(map(list,socket)),
        'socket_x_tilt_deg':angle,'reference':provenance,'source_scene_sha256':source['candidate_sha256']},indent=2),encoding='utf-8')
    torso.matrix_basis=torso_channel
if __name__=='__main__':main()
