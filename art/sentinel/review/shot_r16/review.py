"""Current-look level shot review. Fresh process for every stage; source never saved."""
import hashlib, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
REPO = ART.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ART / 'sentinel/shield_patterns_r15'))
import pattern_common as current
sys.path.insert(0, str(ART / 'sentinel/b3'))
import build_shot as bs

SOURCE = current.candidate('diamond_ring')
OUT = HERE / 'out'
OUT.mkdir(exist_ok=True)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def plain(x):
    if isinstance(x, dict): return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, Matrix, Vector)): return [plain(v) for v in x]
    if hasattr(x, 'item'): return x.item()
    return x

def snapshot():
    h = current.h.render
    return {
        'meshes': {o.name: current.h.render.digest(current.h.render.mesh_state(o))
                   for o in bpy.data.objects if o.type == 'MESH'},
        'actions': current.h.render.action_digest(),
        'rest_bones': {b.name: plain(b.matrix_local) for b in bpy.data.objects['Shared_Humanoid_CC0_Rig'].data.bones},
    }

def setup():
    assert sha(SOURCE) == json.loads((HERE/'contract.json').read_text())['baseline_sha256']
    current.setup_after('diamond_ring')
    current.team((.68, .055, .04))
    bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z = 0
    sen = bs.Sentinel()
    # The old adapter hides every later Sentinel_* attachment. Restore exactly
    # the current round assembly and keep the obsolete procedural shield hidden.
    shield = [bpy.data.objects[n] for n in json.loads((ART/'sentinel/round_shield_r8/objects.json').read_text()) if n in bpy.data.objects]
    for o in shield: o.hide_render = o.hide_viewport = False
    bpy.data.objects['Sentinel_Shield_Back'].hide_render = True
    sen.torso = [o for o in sen.torso if o.name != 'Sentinel_Shield_Back'] + shield
    sen.body = [o for o in bs.hc.humanoid_meshes() if not o.hide_render and o not in shield and o != sen.quiver]
    sen.review_shield = shield
    assert shield and sen.body and all(len(o.data.polygons) > 0 for o in shield + sen.body)
    return sen

def inputs():
    paths = {SOURCE, HERE/'review.py', HERE/'contract.json', ART/'sentinel/b3/data/shot.json',
             ART/'sentinel/source_idle_r6/fit.json', ART/'sentinel/source_idle_r6/bow_fit.json',
             ART/'sentinel/gear/data/draw_anchor.json', ART/'hoplite/game_ready_r1/sprite_config.json'}
    paths.update((ART/'sentinel/gear/data').glob('*.json'))
    paths.update((ART/'sentinel/grip').glob('*.json'))
    paths.update((ART/'border_rider/grip').glob('*.json'))
    paths.update((ART/'sentinel/gear/_source/prepared').glob('*.blend'))
    paths.update((ART/'shared_gear/recurve_bow/_source/prepared').glob('*'))
    paths.add(ART/'sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend')
    for m in list(sys.modules.values()):
        p = getattr(m, '__file__', None)
        if p and Path(p).is_file() and Path(p).is_relative_to(REPO): paths.add(Path(p))
    return {p.relative_to(REPO).as_posix(): sha(p) for p in sorted(paths) if p.is_file()}

def solve():
    # Snapshot the clean baseline independently of borrowed render gear.
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    (HERE/'baseline_state.json').write_text(json.dumps(snapshot(), indent=2))
    sen = setup()
    prm = json.loads((ART/'sentinel/b3/data/shot.json').read_text())['heights']['level']['checks']['grip']
    print('## Current-look level shot, retained B3 grip', prm, flush=True)
    frames, rest = sen.solve('level', prm)
    saved = []
    for f in frames:
        saved.append({**{k: plain(f[k]) for k in ('block','phase','spec','rep','bow','arrow','nock')},
                      'basis': {n: plain(m) for n,m in f['pose'].basis().items()}})
    (HERE/'frames.json').write_text(json.dumps({'grip': prm, 'frames': saved, 'arrow_rest': plain(rest)}, indent=2))
    (HERE/'inputs.json').write_text(json.dumps(inputs(), indent=2))
    print('## Solved and serialized', len(saved), 'unique level phases', flush=True)

def load_frames(sen):
    data = json.loads((HERE/'frames.json').read_text())
    result=[]
    for f in data['frames']:
        result.append({**f, 'pose': bs.br.Pose(sen.rig).fk({n: Matrix(m) for n,m in f['basis'].items()}),
                       'bow': Matrix(f['bow']), 'arrow': Matrix(f['arrow']) if f['arrow'] else None,
                       'nock': Vector(f['nock'])})
    return result

def render(sen, f, label, angle, native=False, diagnostic=False):
    sen.show(f)
    sen.tt.rotation_euler.z = math.radians(angle)
    if native:
        cfg = json.loads((ART/'hoplite/game_ready_r1/sprite_config.json').read_text())
        current.h.render.rs.Camera(cfg)
    else:
        scene=bpy.context.scene
        scene.render.resolution_x=360; scene.render.resolution_y=440
        cam=bpy.data.objects['Sentinel_Body_Review_Camera']
        scene.camera=cam; cam.data.ortho_scale=2.12
        cam.location=(0,-8,3.9)
        cam.rotation_euler=(Vector((0,0,.95))-cam.location).to_track_quat('-Z','Y').to_euler()
    hidden = sen.review_shield + [sen.quiver] if diagnostic else []
    for o in hidden:o.hide_render=True
    bpy.context.view_layer.update()
    bpy.context.scene.render.filepath=str(OUT/f'{label}_{f["block"]}_{f["phase"]:02}.png')
    bpy.ops.render.render(write_still=True)
    for o in hidden:o.hide_render=False

def poses():
    sen=setup(); frames=load_frames(sen)
    for block,p in [('draw',1),('draw',2),('draw',4),('draw',8),('release',6),('release',8)]:
        f=next(f for f in frames if (f['block'],f['phase'])==(block,p))
        render(sen,f,'key_threequarter',45)
    f=next(f for f in frames if (f['block'],f['phase'])==('draw',8))
    render(sen,f,'key_front',0);render(sen,f,'key_side',90)
    render(sen,f,'key_unobstructed',45,diagnostic=True)

def clips():
    sen=setup();frames=load_frames(sen)
    for f in frames:
        render(sen,f,'close',45)
        render(sen,f,'game',45,native=True)
        print('## Rendered',f['block'],f['phase'],flush=True)

def audit():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    assert snapshot()==json.loads((HERE/'baseline_state.json').read_text())
    sen=setup();frames=load_frames(sen)
    report={'source_preservation':True, 'evaluated_meshes':{}, 'phases':[],
            'coverage':'17 unique level phases and 16 intervening half-phase poses. Triangle crossings exclude allowed fist contacts. No continuous-collision or full-anatomy certification.',
            'author_review':'pending', 'other_heights':'not reviewed on current body', 'live_game':'not tested'}
    assert len(frames)==17
    for f in frames:
        sen.show(f); pose=f['pose']
        fist=(sen.H@pose.m['hand_r']@sen.sock_r).translation
        bowgrip=(sen.H@pose.m['hand_l']@sen.sock_l).translation
        qtop=sen.H@sen.quiver_frame(pose)@Vector((0,0,bs.QUIVER_TOP))
        hand_target=sen.right_point(pose,f['spec'],0,f['bow'],json.loads((HERE/'frames.json').read_text())['grip'])[0]
        row={'block':f['block'],'phase':f['phase'],'visible_arrow':not sen.arrow.hide_render,
             'draw_hand_target_error_mm':round((fist-sen.H@hand_target).length*1000,3),
             'quiver_top_distance_mm':round((fist-qtop).length*1000,3),
             'bow_body_triangle_pairs':bs.crossings_away(sen.bow,sen.body+sen.review_shield+[sen.quiver],[bowgrip],.12),
             'string_body_triangle_pairs':bs.crossings_away(sen.string,sen.body+sen.review_shield,[fist,bowgrip],.12),
             'arrow_body_triangle_pairs':bs.crossings_away(sen.arrow,sen.body+sen.review_shield+[sen.quiver],[fist,bowgrip],.12) if f['arrow'] is not None else None,
             'finger_local_max_error':max(max(abs(pose.basis()[n][i][j]-m[i][j]) for i in range(4) for j in range(4)) for n,m in sen.digits.items()),
             'arm_reports':plain(f['rep'])}
        assert row['finger_local_max_error']<1e-5
        assert row['visible_arrow']==(f['arrow'] is not None)
        if f['block']=='release' and f['phase']>=6:assert not row['visible_arrow']
        report['phases'].append(row)
    for o in sen.body+sen.review_shield+[sen.bow,sen.arrow,sen.quiver,sen.string]:
        co,tr=bs.hc.ac.world_mesh(o)
        assert len(co)>0 and len(tr)>0
        report['evaluated_meshes'][o.name]={'vertices':len(co),'triangles':len(tr)}
    # Inspect the actual interpolated arm/body transforms; the preview uses the
    # discrete carrier phases, not this interpolation.
    report['half_phase_bow_crossings']=[]
    for a,b in zip(frames,frames[1:]):
        basis={n:bs.blend(a['pose'].basis()[n],b['pose'].basis()[n],.5) for n in a['pose'].basis()}
        f={**a,'pose':bs.br.Pose(sen.rig).fk(basis),'bow':bs.blend(a['bow'],b['bow'],.5),
           'nock':a['nock'].lerp(b['nock'],.5),'arrow':a['arrow']}
        sen.show(f)
        g=(sen.H@f['pose'].m['hand_l']@sen.sock_l).translation
        report['half_phase_bow_crossings'].append(bs.crossings_away(sen.bow,sen.body+sen.review_shield+[sen.quiver],[g],.12))
    report['inputs_sha256']=inputs()
    report['arm_world_rotation_step_degrees']={}
    for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r'):
        angles=[math.degrees(a['pose'].m[n].to_quaternion().rotation_difference(b['pose'].m[n].to_quaternion()).angle) for a,b in zip(frames,frames[1:])]
        report['arm_world_rotation_step_degrees'][n]=[min(x,360-x) for x in angles]
    report['known_issue']='Bowstring intersects the current left shoulder/chest/sleeve. Cant and chest-turn probes did not establish a consistent correction; original motion retained as a draft. Arm/body clearance and complete anatomical quality are not certified.'
    report['contact_metric_limit']='Triangle-centroid exclusions around grip sockets do not fully isolate intended endpoint contacts on long arrow/string triangles. Raw arrow pairs are diagnostic, not a certified unwanted-penetration count. Full arm/body and anatomical clearance remain untested.'
    (HERE/'audit.json').write_text(json.dumps(report,indent=2))
    print('## Audited',len(report['evaluated_meshes']),'nonempty meshes and',len(frames),'level phases',flush=True)

def contacts():
    sen=setup();frames=load_frames(sen);report={}
    for block,p in [('draw',6),('draw',8),('release',6)]:
        f=next(f for f in frames if (f['block'],f['phase'])==(block,p));sen.show(f)
        fist=(sen.H@f['pose'].m['hand_r']@sen.sock_r).translation
        bowgrip=(sen.H@f['pose'].m['hand_l']@sen.sock_l).translation
        report[f'{block}_{p}']={o.name:bs.crossings_away(sen.string,[o],[fist,bowgrip],.12) for o in sen.body+sen.review_shield}
    (HERE/'string_contacts.json').write_text(json.dumps(report,indent=2))
    print('## String contacts',report,flush=True)

def probe_cant():
    sen=setup();frames=load_frames(sen);data=json.loads((HERE/'frames.json').read_text());rows=[]
    for cant in (-30,-10,0,10,20,30,40):
        prm={**data['grip'],'full_cant':cant}
        for block,p in [('draw',8),('release',6)]:
            old=next(f for f in frames if (f['block'],f['phase'])==(block,p));pose=old['pose'].clone()
            bow=sen.left_frame(pose,old['spec'],0,prm)
            hand=bow@sen.bow_in_hand(prm['roll']).inverted()
            choices=[]
            for swivel in bs.SWIVELS:
                candidate=pose.clone();r=sen.arm(candidate,'l',hand,swivel)
                score=r['wrist_deg']+1000*(r['short_mm']>1)+100*(candidate.head('lowerarm_l')-pose.head('lowerarm_l')).length
                choices.append((score,swivel,r,candidate))
            score,swivel,r,pose=min(choices,key=lambda x:x[0])
            f={**old,'pose':pose,**sen.props(pose,old['spec'],bow,sen.right_point(pose,old['spec'],0,bow,prm)[0],prm,0)}
            sen.show(f)
            fist=(sen.H@pose.m['hand_r']@sen.sock_r).translation
            bowgrip=(sen.H@pose.m['hand_l']@sen.sock_l).translation
            rows.append({'cant':cant,'block':block,'wrist':r['wrist_deg'],'short_mm':r['short_mm'],
                         'string':{o.name:bs.crossings_away(sen.string,[o],[fist,bowgrip],.12) for o in sen.body+sen.review_shield}})
    (HERE/'cant_probe.json').write_text(json.dumps(rows,indent=2));print('## Cant probe complete',flush=True)

def probe_chest():
    sen=setup();data=json.loads((HERE/'frames.json').read_text());rows=[]
    for delta in (0,8,15,25):
        phases=[];poses=[]
        for block,p in [('draw',6),('draw',8),('release',6)]:
            old=next(f for f in data['frames'] if (f['block'],f['phase'])==(block,p))
            spec={**old['spec'],'chest':old['spec']['chest']+delta}
            phases.append((block,p,spec,0));poses.append(sen.body_pose(spec,0)[0])
        bows,points,reps=sen.solve_arms(phases,poses,data['grip'])
        for (block,p,spec,pitch),pose,bow,(point,z),rep in zip(phases,poses,bows,points,reps):
            f={'block':block,'phase':p,'spec':spec,'pose':pose,**sen.props(pose,spec,bow,point,data['grip'],0)}
            sen.show(f)
            fist=(sen.H@pose.m['hand_r']@sen.sock_r).translation
            bowgrip=(sen.H@pose.m['hand_l']@sen.sock_l).translation
            rows.append({'chest_delta':delta,'block':block,'phase':p,'arm_reports':plain(rep),
                         'string':{o.name:bs.crossings_away(sen.string,[o],[fist,bowgrip],.12) for o in sen.body+sen.review_shield}})
        print('## Chest probe',delta,[(r['block'],r['phase'],sum(r['string'].values())) for r in rows if r['chest_delta']==delta],flush=True)
    (HERE/'chest_probe.json').write_text(json.dumps(rows,indent=2))

if __name__=='__main__':
    stage=sys.argv[sys.argv.index('--')+1]
    {'solve':solve,'poses':poses,'clips':clips,'audit':audit,'contacts':contacts,'probe_cant':probe_cant,'probe_chest':probe_chest}[stage]()
