"""Transfer complete Border Rider arm trajectories to standing Sentinel anatomy."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2]
OUT=HERE/'out';OUT.mkdir(exist_ok=True)
sp=importlib.util.spec_from_file_location('sentinel_r20_gear',HERE.parent/'strap_r18/refine.py')
r18=importlib.util.module_from_spec(sp);sp.loader.exec_module(r18)
shot=r18.shot;bs=shot.bs;br=bs.br
DONOR=json.loads((HERE/'donor.json').read_text())
def write(name,data):(HERE/name).write_text(json.dumps(shot.plain(data),indent=2,default=lambda v:sorted(v) if isinstance(v,set) else str(v))+'\n')
def setup():
    r18.r17.HERE=HERE
    sen=r18.setup(True)
    rig=sen.rig;rig.animation_data.action=bpy.data.actions['Sentinel_Source_Idle_R6']
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    sen.standing_basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data.action=None
    return sen
def physical_hand(world,side):
    wrist=world['hand_'+side].translation
    points={n:world[n+'_01_'+side].translation for n in ('index','middle','ring','pinky')}
    y=(sum(points.values(),Vector())/4-wrist).normalized()
    x=points['index']-points['pinky'];x=(x-y*x.dot(y)).normalized()
    return Matrix((x,y,x.cross(y))).transposed()
def solve(sen):
    src_rest={n:Matrix(m) for n,m in DONOR['rest'].items()}
    target=br.Pose(sen.rig).fk(sen.digits)
    target_local={s:target.m['hand_'+s].to_3x3().inverted()@physical_hand(target.m,s) for s in 'lr'}
    src_local={s:src_rest['hand_'+s].to_3x3().inverted()@physical_hand(src_rest,s) for s in 'lr'}
    mapping={s:target_local[s]@src_local[s].inverted() for s in 'lr'}
    # Transfer the donor's measured palm frame through anatomical, rather than
    # shield-baked hand-bone, axes. Both finger-local poses remain unchanged.
    sen.sock_r=mapping['r'].to_4x4()@Matrix(DONOR['socket_r'])
    rows=[];report=[]
    for src in DONOR['frames']:
        w={n:Matrix(m) for n,m in src['world'].items()}
        basis={**sen.standing_basis,**sen.digits}
        p=br.Pose(sen.rig).fk(basis)
        for n in ('spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r'):
            if n.startswith('hand_'):
                side=n[-1];rotation=w[n].to_3x3()@src_local[side]@target_local[side].inverted()
            else:
                rotation=w[n].to_3x3()
            p.set(n,Matrix.Translation(p.head(n))@rotation.to_4x4())
        donor_bow=Matrix(src['bow'])
        socket=w['hand_l'].inverted()@donor_bow
        bow=p.m['hand_l']@mapping['l'].to_4x4()@socket
        phase=src['phase'];mode='string' if 9<=phase<=21 else ('hand' if 5<=phase<=8 else 'hidden')
        spec={'arrow':mode,'right':('string',) if mode=='string' else ('hand',)}
        props=sen.props(p,spec,bow,None,{},0)
        rows.append({'block':'shot','phase':phase,'pose':p,'basis':p.basis(),'spec':spec,'rep':{'source':'Border Rider R36/R38 whole-chain transfer'},**props})
        report.append({'phase':phase,'source_physical_hand_axes_max_error':max(abs((p.m['hand_'+s].to_3x3()@target_local[s])[i][j]-(w['hand_'+s].to_3x3()@src_local[s])[i][j]) for s in 'lr' for i in range(3) for j in range(3)),
          'source_arm_direction_max_error':max((p.axis(n,1)-w[n].to_3x3().col[1]).length for n in ('upperarm_l','lowerarm_l','upperarm_r','lowerarm_r')),
          'connection_max_error_m':max((p.head(n)-p.tail(p.parent[n])).length for n in ('lowerarm_l','hand_l','lowerarm_r','hand_r'))})
    # Place arrows at the actual riser and keep its accepted downloaded geometry.
    sen.arrow_pass,rest_report=sen.arrow_rest(rows[20]['pose'],rows[20]['bow'])
    for f in rows:f.update(sen.props(f['pose'],f['spec'],f['bow'],None,{},0))
    write('retarget.json',{'frames':report,'hand_mappings':mapping,'arrow_rest':rest_report,
        'source_rest_hand_angles':{s:math.degrees(physical_hand(src_rest,s).col[1].angle((src_rest['hand_'+s].translation-src_rest['lowerarm_'+s].translation).normalized())) for s in 'lr'},
        'target_rest_hand_angles':{s:math.degrees(physical_hand(target.m,s).col[1].angle((target.head('hand_'+s)-target.head('lowerarm_'+s)).normalized())) for s in 'lr'},
        'stage':'initial_direct_transfer_control',
        'note':'Initial transfer only: source complete torso/head/arm rotations with target joint lengths and standing base. This is not the final fitted action; use frames.json, audit.json and saved_scene_audit.json for the final candidate.'})
    write('frames.json',{'source':'donor.json','frames':[{k:shot.plain(v) for k,v in f.items() if k!='pose'} for f in rows]})
    print('## Transferred',len(rows),'source phases',flush=True)
    return rows
def frames(sen):
    data=json.loads((HERE/'frames.json').read_text())
    return [{**f,'pose':br.Pose(sen.rig).fk({n:Matrix(m) for n,m in f['basis'].items()}),
        'bow':Matrix(f['bow']),'arrow':Matrix(f['arrow']) if f['arrow'] else None,'nock':Vector(f['nock'])} for f in data['frames']]
def render(sen,f,label,angle,native=False):
    sen.show(f);sen.tt.rotation_euler.z=math.radians(angle)
    if native:
        cfg=json.loads((ART/'hoplite/game_ready_r1/sprite_config.json').read_text());shot.current.h.render.rs.Camera(cfg)
    else:
        scene=bpy.context.scene;scene.render.resolution_x=420;scene.render.resolution_y=480
        cam=bpy.data.objects['Sentinel_Body_Review_Camera'];scene.camera=cam;cam.data.ortho_scale=2.65
        cam.location=(0,-8,3.9);cam.rotation_euler=(Vector((0,-.10,1.05))-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update();bpy.context.scene.render.filepath=str(OUT/f'{label}_{f["block"]}_{f["phase"]:02}.png')
    bpy.ops.render.render(write_still=True)
def probe():
    sen=setup();rows=solve(sen);shot.OUT=OUT
    for phase in (1,6,9,16,21,22,28,32):
        f=rows[phase-1]
        for name,angle in (('close',45),('side',135)):
            shot.render(sen,f,name,angle)
        print('## R20 proof',phase,flush=True)
if __name__=='__main__':probe()
