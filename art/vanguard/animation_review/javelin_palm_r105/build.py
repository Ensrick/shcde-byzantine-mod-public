"""Translate actual spare centre lines into unchanged original fist."""
import bpy,json,hashlib,os,sys
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
source=json.loads((HERE.parent/'javelin_grip_r104/manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==source['sha256']
rig=bpy.data.objects[source['rig']];ac.play(rig,bpy.data.actions[source['action']]);scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
audit=json.loads((HERE/'audit.json').read_text())['rows']['r104'];assert audit['sha256']==source['sha256']
names=('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C');records=audit['shafts'];palm=Vector(audit['palm_proxy_hand_local'])
axes=[Vector(records[n]['axis_in_hand']).normalized() for n in names]
# Perpendicular to both shaft axes: fixed positive separation along their length.
# This avoids forcing the retained splay to cross the rods below the fist.
across=axes[0].cross(axes[1]).normalized()
if across.y<0:across.negate()
half_gap=.017;mounts=json.loads(json.dumps(source['mounts']));changes={}
for sign,n,axis in zip((1,-1),names,axes):
    o=bpy.data.objects[n];old=Matrix(mounts[n]['relative']);axispoint=Vector(records[n]['mesh_axis_point']);target=palm+across*(sign*half_gap);point=old@axispoint
    delta=target-(point+axis*(target-point).dot(axis));relative=old.copy();relative.translation+=delta
    # Preserve pose and orientations; any floor raise is along the true axis only.
    raise_m=0.
    for i in range(313):
        f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();world=rig.matrix_world@rig.pose.bones['hand_l'].matrix@relative;worldaxis=world.to_3x3().col[2].normalized()
        raise_m=max(raise_m,(.065-min((world@v.co).z for v in o.data.vertices))/worldaxis.z)
    raise_m=max(0.,raise_m);relative.translation+=axis*raise_m
    o.matrix_basis=Matrix.Translation((0,-rig.pose.bones['hand_l'].length,0))@relative
    mounts[n]['relative']=[list(r) for r in relative];mounts[n]['r105_hand_local_translation']=list(delta);mounts[n]['r105_additional_axial_floor_raise_m']=raise_m
    changes[n]={'mesh_axis_point':list(axispoint),'target_in_original_hand':list(target),'hand_local_translation':list(delta),'additional_axial_floor_raise_m':raise_m}
scene.frame_set(1);bpy.context.view_layer.update();out=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))/'vanguard-javelin-palm-r105';out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_relaxed_javelin3_r105.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m=dict(source);m.update(scene=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),baseline_scene=source['scene'],baseline_sha256=source['sha256'],mounts=mounts,raw_render_root=str(out),palm_fit={'diagnostic_palm_proxy':list(palm),'separation_direction_in_hand':list(across),'minimum_axis_separation_m':2*half_gap,'changes':changes},status='PROPOSED rigid shaft translations; saved checks and visual review pending, no export/install.')
for key in ('saved_checks','media_review','preview_gifs','grip_proof'):m.pop(key,None)
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R105 only spare mounts translated',m['sha256'],changes,flush=True)
