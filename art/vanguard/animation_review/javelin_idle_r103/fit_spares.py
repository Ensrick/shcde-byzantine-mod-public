"""Fit the rigid spare pair upright about the original palm; body untouched."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
(HERE/'manifest_rejected_fit.json').write_text(json.dumps(m,indent=2)+'\n')
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update();bone=rig.pose.bones['hand_l']
p=[rig.pose.bones[f'{n}_0{i}_l'].head.copy() for n in ('index','middle','ring','pinky') for i in (1,2,3)]+[rig.pose.bones[f'{n}_03_l'].tail.copy() for n in ('index','middle','ring','pinky')]
palm=bone.matrix.inverted()@(sum(p,Vector())/len(p))
baseline={k:Matrix(m['mounts'][k]['hand_relative']) for k in ('spare_b','spare_c')}
current_axis=(baseline['spare_b'].to_3x3().col[2]+baseline['spare_c'].to_3x3().col[2]).normalized()
targets=['Male_Peasant_Legs','Male_Peasant_Feet','Male_Peasant_Arms','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed','Vanguard_Kite_Shield','Vanguard_Javelin_Throw']
frames=[1,13,29,45,61,77,93,109,125,141,157]
def tree(o,exclude_hands=False):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();vv=[ev.matrix_world@v.co for v in mesh.vertices];ids=set()
    if exclude_hands:
        groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
    tt=[list(t.vertices) for t in mesh.loop_triangles if not any(v in ids for v in t.vertices)];ev.to_mesh_clear();assert tt
    return BVHTree.FromPolygons(vv,tt,all_triangles=True)
cached={}
for f in frames:
    scene.frame_set(f);bpy.context.view_layer.update();cached[f]={n:tree(bpy.data.objects[n],n=='Male_Peasant_Arms') for n in targets if not bpy.data.objects[n].hide_render}
trials=[];selected=None
for lean_x,lean_y,roll in [(x,y,r) for x,y in ((0,0),(12,0),(-12,0),(0,12),(0,-12),(20,0),(-20,0)) for r in (0,30,-30,60,-60,90,-90,120,-120,180)]:
    target_world=(Matrix.Rotation(math.radians(lean_x),3,'X')@Matrix.Rotation(math.radians(lean_y),3,'Y'))@Vector((0,0,1))
    target_local=bone.matrix.to_3x3().inverted()@target_world;target_local.normalize()
    rotation=Quaternion(target_local,math.radians(roll))@current_axis.rotation_difference(target_local)
    turn=Matrix.Translation(palm)@rotation.to_matrix().to_4x4()@Matrix.Translation(-palm)
    locals={k:turn@v for k,v in baseline.items()};raises={}
    for k,local in locals.items():
        delta=0.;o=bpy.data.objects[m['mounts'][k]['object']]
        for f in frames:
            scene.frame_set(f);bpy.context.view_layer.update();world=rig.matrix_world@rig.pose.bones['hand_l'].matrix@local;a=world.to_3x3().col[2].normalized();assert a.z>.1
            delta=max(delta,(.065-min((world@v.co).z for v in o.data.vertices))/a.z)
        local.translation+=local.to_3x3().col[2].normalized()*max(delta,0);raises[k]=max(delta,0);o.matrix_basis=Matrix.Translation((0,-rig.pose.bones['hand_l'].length,0))@local
    hits=[]
    for f in frames:
        scene.frame_set(f);bpy.context.view_layer.update();trees={k:tree(bpy.data.objects[m['mounts'][k]['object']]) for k in locals};pairs={}
        for k,t in trees.items():
            for n,bt in cached[f].items():
                overlap=t.overlap(bt)
                if overlap:pairs[k+'/'+n]=len(overlap)
        overlap=trees['spare_b'].overlap(trees['spare_c'])
        if overlap:pairs['spare_b/spare_c']=len(overlap)
        if pairs:hits.append({'frame':f,'hits':pairs})
    trial={'upright_lean_xy_degrees':[lean_x,lean_y],'pair_roll_degrees':roll,'common_rotation_degrees':math.degrees(rotation.angle),'pivot':'Observed unchanged original left fist centre','along_haft_raises_m':raises,'contact_frames':hits};trials.append(trial);print('## R103 upright spare fitting',lean_x,lean_y,roll,'contact frames',len(hits),flush=True)
    if not hits:selected=(trial,locals,raises);break
(HERE/'spare_fit_trials.json').write_text(json.dumps({'input_sha256':m['sha256'],'samples_per_trial':len(frames),'trials':trials,'scope':'Rigid common rotation of the pair into an upright carry about palm, retaining pair spacing. Original body/wrists/fingers untouched. Eleven sampled surface poses for selection only; saved dense independent check still required.'},indent=2)+'\n')
assert selected,'No small spare carry turn cleared the tested geometry; do not relax checks.'
trial,locals,raises=selected
for k,local in locals.items():
    o=bpy.data.objects[m['mounts'][k]['object']];o.matrix_basis=Matrix.Translation((0,-rig.pose.bones['hand_l'].length,0))@local;m['mounts'][k]['hand_relative']=[list(r) for r in local];m['mounts'][k]['upright_carry_fit']={k:v for k,v in trial.items() if k!='contact_frames'};m['mounts'][k]['additional_along_haft_raise_m']=raises[k]
scene.frame_set(1);bpy.context.view_layer.update();out=Path(m['scene']).parent/'carry_fit';out.mkdir(exist_ok=False)
for count in (3,2,1):
    for k in ('spare_b','spare_c'):
        o=bpy.data.objects[m['mounts'][k]['object']];hidden=count<(2 if k=='spare_b' else 3);o.hide_render=hidden;o.hide_set(hidden)
    dest=out/f'vanguard_relaxed_javelin{count}_r103.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    record=dict(m);record.update(scene=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),kit=f'javelin{count}',raw_render_root=str(out/f'javelin{count}'),spare_carry_fit='spare_fit_trials.json',source_unfitted_sha256=m['sha256'])
    (HERE/f'manifest_javelin{count}.json').write_text(json.dumps(record,indent=2)+'\n')
    if count==3:(HERE/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
    print('## R103 fitted scene saved',count,record['sha256'],flush=True)
