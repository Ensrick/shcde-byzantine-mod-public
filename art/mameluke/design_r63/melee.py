"""Mameluke sabre: replay approved Cataphract R55b/R56e native motion.

No solving or new joint keys. The original functions are parsed from their
actual source, and original key receipts are replayed on the identical native
right-arm chain. The Mameluke's R19 left arm and all original fingers remain.
"""
from pathlib import Path
import ast, sys, json, hashlib, math
sys.dont_write_bytecode = True
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
R = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O = Path('D:/CodexArt/shcde-mameluke-design/design_r63'); O.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R/'art/tools'), str(R/'art/hoplite/sprites'), str(R/'art/border_rider'),
               str(R/'art/cataphract/candidates/rear_trim_r7'),
               str(R/'art/cataphract/candidates/right_arm_guard_r1'),
               str(R/'art/shared_gear/recurve_bow')]
import common as c, gear_kit as gk, render_sprites as rs, br_common as br, guard, recurve_bow as rb
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OPT = dict(a.split('=',1) for a in args if '=' in a)
ACTION = OPT.get('action','overhand'); MODE = OPT.get('mode','probe')
assert ACTION in ('overhand','uppercut')
donor_dir = R/'art/cataphract/review'/('mace_swing_r55' if ACTION=='overhand' else 'mace_uppercut_r56')
source = O.parent/'design_r42/Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend'
inventory = json.loads((H/'source_inventory.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source) == inventory['native_mameluke']['sha256']
assert inventory['donor']['guard_properties']['cataphract_arm_guard_setup'] == inventory['native_mameluke']['guard_properties']['cataphract_arm_guard_setup']
for n, row in inventory['donor']['bones'].items():
    assert n in inventory['native_mameluke']['bones'], n
    err = np.max(np.abs(np.array(row['rest'])-np.array(inventory['native_mameluke']['bones'][n]['rest'])))
    assert err < 1e-6, (n,err)

# Source functions only: do not import/execute the donor's top-level solver or
# write its keys/receipts. AST selection preserves the original function text.
text = (donor_dir/'melee.py').read_text()
names = ('horse_frame','apply_body','set_arm','clamp','catmull')
nodes = {n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
native_code = '\n\n'.join(ast.get_source_segment(text,nodes[n]) for n in names)
key_receipt = json.loads((donor_dir/'keys.json').read_text())
keys = key_receipt['keys']
CTRL = [(k['frame'],k['controls']) for k in keys]
TORSO = [(k['frame'],list(k['torso'])+([0]*(5-len(k['torso'])) if ACTION=='uppercut' else [])) for k in keys]
HEAD = [(k['frame'],k['head']) for k in keys]
FRAMES=72; FPS=40

bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene; scene.frame_set(0); bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse=bpy.data.objects['AnimalArmature']
idle=horse.animation_data.action; assert idle.name=='Idle'
setup=json.loads(rig['cataphract_arm_guard_setup']); ctl=setup['controls']
if ACTION=='uppercut':
    # Exactly the author-approved R56e profile, including its native constraints.
    limits={'Twist':([0,-80,0],[0,80,0]),'End':([-70,0,-20],[70,0,30])}
    for key,(lo,hi) in limits.items():
        setup['limits_deg'][key]=[lo,hi]
        con=rig.pose.bones[ctl[key]].constraints['Cataphract anatomical bounds']
        for axis,a,b in zip('xyz',lo,hi):
            setattr(con,'min_'+axis,math.radians(a));setattr(con,'max_'+axis,math.radians(b))
    rig['cataphract_arm_guard_setup']=json.dumps(setup)
base={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
horse0=horse.matrix_world@horse.pose.bones['Torso2'].matrix
rig0=rig.matrix_world.copy()
world0={n:rig.matrix_world@rig.pose.bones[n].matrix for n in ('spine_03','Head','lowerarm_l','upperarm_r')}
finger_names=[b.name for b in rig.pose.bones if any(s in b.name.lower() for s in ('finger','thumb','index','middle','ring','pinky'))]
assert finger_names, 'An empty hand preservation selection is not a pass'
protected={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
bone_lengths={b.name:b.length for b in rig.data.bones}
env=dict(globals());exec(compile(native_code,str(donor_dir/'melee.py'),'exec'),env)

# Restore original drawn sabre from its actual approved hand fitting, not from
# the lance socket or a newly positioned fist. Remove stowed-only blade mask.
sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
old_world=Matrix(json.loads((H.parent/'design_r42/manifest.json').read_text())['variants'][0]['old_sword_world'])
hand0=rig.matrix_world@rig.pose.bones['hand_r'].matrix
sabre_rel=hand0.inverted()@old_world
for mod in sabre.modifiers:
    if mod.type=='NODES': mod.show_viewport=mod.show_render=False
sabre.parent=None;sabre.matrix_world=old_world;sabre.hide_render=False
grip=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])
grip_rel=sabre_rel@grip
lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];lance.hide_render=True

def surface(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    q=np.array([list(ev.matrix_world@v.co) for v in me.vertices]);tri=[tuple(p.vertices) for p in me.loop_triangles]
    ev.to_mesh_clear();return q,tri

# Accepted R60 closer case fitting. Its stowed bow travels with the case here.
case=bpy.data.objects['Mameluke_R38_Curved_Leather_Bow_Case']
body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
axis=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_3x3().col[0].normalized()
if (Vector(surface(case)[0].mean(0))-Vector(surface(body)[0].mean(0))).dot(axis)>0:axis=-axis
for name in ('Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_Bow_Case_Rolled_Lip',
             'Mameluke_R38_BR_Cavalry_Bow','Mameluke_R38_BR_Braced_Bowstring'):
    ob=bpy.data.objects[name];mw=ob.matrix_world.copy();mw.translation+=axis*.060;ob.matrix_world=mw
for i in (2,3):
    ob=bpy.data.objects['Mameluke_R38_Kit_Suspension_'+str(i)]
    step=ob.matrix_world.inverted().to_3x3()@axis*.060;points=ob.data.splines[0].points
    for j,p in enumerate(points):p.co=(*(Vector(p.co[:3])+step*j/(len(points)-1)),p.co.w)
bpy.context.view_layer.update()

# The author-approved saddle underlap remains a live actual-horse ray fit.
patch_source=O.parent/'design_r56/Saddle_Coverage_Underlap_R56.blend'
with bpy.data.libraries.load(str(patch_source),link=False) as (a,b):
    b.objects=['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
patch=b.objects[0];scene.collection.objects.link(patch);patch.parent=None;patch.matrix_world=Matrix.Identity(4)
torso_ref=np.load(O.parent/'design_r51/investigate/mameluke_gallop.npz')['torso2'][0]
angles=np.linspace(-.86,.86,49);ys=np.linspace(-.155,.34,41)
def update_patch():
    q,t=surface(body);tree=BVHTree.FromPolygons([Vector(v) for v in q],t,all_triangles=True)
    tr=np.array(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@np.linalg.inv(torso_ref)
    positions=[]
    for y in ys:
        center=(tr@np.array((.015,y,1.02,1)))[:3]
        for a in angles:
            d=tr[:3,:3]@np.array((np.sin(a),0,np.cos(a)));d/=np.linalg.norm(d)
            hit=tree.ray_cast(Vector(center+d*2),Vector(-d));assert hit[0] is not None
            positions.append(np.array(hit[0])+d*.032)
    patch.data.vertices.foreach_set('co',np.asarray(positions).ravel());patch.data.update()

def pose(f):
    seat=env['apply_body'](f,env['catmull'](TORSO,f),env['catmull'](HEAD,f))
    env['set_arm'](env['clamp'](env['catmull'](CTRL,f)))
    sabre.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@sabre_rel
    update_patch();bpy.context.view_layer.update();return seat

targets=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and
         (o==body or o==patch or o.name=='Mameluke_Dark_Metal_Lamellar_R8' or
          o.name=='Mameluke_Seljuk_Eagle_Shield_R28' or 'Quarter_Armor' in o.name or 'Helmet_R14' in o.name)]
def checks(f):
    rep=guard.inspect(rig);fail=[x for x in rep['failures'] if x!='rest elbow too high']
    q,t=surface(sabre);tree=BVHTree.FromPolygons([Vector(v) for v in q],t,all_triangles=True)
    hits={}
    for ob in targets:
        oq,ot=surface(ob);pairs=tree.overlap(BVHTree.FromPolygons([Vector(v) for v in oq],ot,all_triangles=True))
        if pairs:hits[ob.name]=len(pairs)
    actual=sabre.matrix_world@grip;expected=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@grip_rel
    drift=(actual-expected).length
    finger_err=max(max(abs(base[n][i][j]-rig.pose.bones[n].matrix_basis[i][j]) for i in range(4) for j in range(4)) for n in finger_names)
    left_err=max(max(abs(base[n][i][j]-rig.pose.bones[n].matrix_basis[i][j]) for i in range(4) for j in range(4)) for n in base if n.startswith('MAM_R19_'))
    finite=bool(np.isfinite(q).all())
    assert finite and drift<1e-5 and finger_err<1e-6 and left_err<1e-6
    assert all(abs(rig.data.bones[n].length-v)<1e-7 for n,v in bone_lengths.items())
    assert lance.hide_render and not sabre.hide_render
    return dict(frame=f,native_arm_guard_failures=fail,sabre_surface_intersections=hits,
                grip_drift_mm=drift*1000,finger_basis_error=finger_err,left_control_basis_error=left_err,finite=finite)

cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b')
scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
cam=gk.ensure_camera('Mameluke_R63_Sabre_'+ACTION)
VIEWS={'right':((0,-.02,1.35),(1,0,-.16),3.9),
       'front_right':((0,-.02,1.35),(.72,.7,-.24),3.9),
       'front':((-.2,-.25,1.35),(0,1,-.3),3.9),
       'rear_right':((-.2,-.1,1.35),(.6,-.75,-.3),3.9)}
frames=[int(s) for s in OPT.get('frames','0+10+24+28+36+46+60+64').split('+')] if MODE=='probe' else list(range(0,FRAMES,2))
views=OPT.get('views','right+front_right').split('+')
bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];saved_bow=bow.data
pre_bow_blocks={k:set(b.name for b in getattr(bpy.data,k)) for k in ('meshes','materials','images')}
rb.use_model(bow,'bow','cavalry')
rows=[]
for f in (frames if MODE=='probe' else range(FRAMES)):
    pose(f);row=checks(f);rows.append(row)
    if f in frames:
        for v in views:
            target,d,ortho=VIEWS[v];gk.aim_camera(cam,Vector(target),d,ortho)
            folder=O/ACTION/MODE/v;folder.mkdir(parents=True,exist_ok=True)
            gk.render_png(cam,folder/f'p{f:03d}.png',(640,640))
        print('## R63',ACTION,'frame',f,json.dumps(row),flush=True)
# The actual R38 source scopes cleanup to the bow: inherited unrelated helmet
# models also carry the generic gear_model property and must not be removed.
bow.data=saved_bow
removed_bow={}
for kind in ('meshes','materials','images'):
    blocks=getattr(bpy.data,kind)
    imported=[b for b in blocks if b.name not in pre_bow_blocks[kind] and 'gear_model' in b]
    removed_bow[kind]=[b.name for b in imported]
    for b in imported:blocks.remove(b)
assert bow.data==saved_bow and 'gear_model' not in bow.data
assert not any(b.name not in pre_bow_blocks[k] and 'gear_model' in b for k in pre_bow_blocks for b in getattr(bpy.data,k))
result=dict(action=ACTION,mode=MODE,checks=rows,source_scene=str(source),source_sha256=sha(source),
    donor_script=str(donor_dir/'melee.py'),donor_script_sha256=sha(donor_dir/'melee.py'),
    donor_keys_sha256=sha(donor_dir/'keys.json'),extracted_functions=list(names),
    extracted_functions_sha256=hashlib.sha256(native_code.encode()).hexdigest(),
    source_kind='Locally AI-authored, author-approved complete mounted action, explicitly requested for reuse',
    appearance='Native Mameluke R42 with original R19 shield arm; R60 closer bow case and R56 live saddle coverage',
    finger_bones_preserved=finger_names,removed_private_bow_blocks=removed_bow,author_review='pending',installed=False,
    limitations='Triangle surface overlaps report crossings, not volume containment; native guarded joint ranges are local constraints, not a universal anatomy certification.')
(H/f'{ACTION}_{MODE}_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
assert sha(source)==inventory['native_mameluke']['sha256']
for name,digest in protected.items():
    # Original case suspension endpoints only are curves; all original meshes stay intact.
    assert c.mesh_hash(bpy.data.objects[name])==digest,('Source mesh changed',name)
pose(0)
bpy.ops.wm.save_as_mainfile(filepath=str(O/f'Mameluke_R63_Sabre_{ACTION}_Native.blend'))
print('## R63 finished',ACTION,MODE,len(rows),'native frame checks',flush=True)
