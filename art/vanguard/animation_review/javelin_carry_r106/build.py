"""Apply approved real-shaft grip translations; preserve source gait and mounts."""
import bpy,json,hashlib,sys,os
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
kind=sys.argv[sys.argv.index('--')+1];assert kind in ('walk','sprint');folder='javelin_walk_r101' if kind=='walk' else 'javelin_sprint_r102';source=json.loads((AR/folder/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==source['sha256']
grip=json.loads((AR/'javelin_palm_r105/manifest.json').read_text());approval=json.loads((AR/'javelin_palm_r105/approval.json').read_text());assert grip['sha256']==approval['sha256'] and approval['state']=='3D-APPROVED'
rig=bpy.data.objects[source['rig']];ac.play(rig,bpy.data.actions[source['action']]);scene=bpy.context.scene;frames=[scene.frame_start,scene.frame_end];mounts={};changes={}
for old in source['mounts'].values():
    n=old['object'];e={'bone':old['bone'],'relative':old['hand_relative']};o=bpy.data.objects[n];relative=Matrix(e['relative'])
    if n in grip['palm_fit']['changes']:
        correction=grip['palm_fit']['changes'][n];delta=Vector(correction['hand_local_translation']);relative.translation+=delta;raise_m=0.
        for i in range((frames[1]-frames[0])*2+1):
            f=frames[0]+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();world=rig.matrix_world@rig.pose.bones[e['bone']].matrix@relative;axis=world.to_3x3().col[2].normalized();assert axis.z>.1;raise_m=max(raise_m,(.065-min((world@v.co).z for v in o.data.vertices))/axis.z)
        raise_m=max(0.,raise_m);relative.translation+=relative.to_3x3().col[2].normalized()*raise_m;o.matrix_basis=Matrix.Translation((0,-rig.pose.bones[e['bone']].length,0))@relative;changes[n]={'hand_local_translation':list(delta),'additional_axial_floor_raise_m':raise_m}
    e['relative']=[list(r) for r in relative];mounts[n]=e
# Shield's exact source forearm mount is protected, not refitted from another pose.
scene.frame_set(frames[0]);bpy.context.view_layer.update();shield=bpy.data.objects['Vanguard_Kite_Shield'];assert shield.parent_bone=='lowerarm_l';relative=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@shield.matrix_world;mounts[shield.name]={'bone':'lowerarm_l','relative':[list(r) for r in relative]}
out=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))/'vanguard-javelin-carry-r106'/kind;out.mkdir(parents=True,exist_ok=True);dest=out/f'vanguard_{kind}_javelin3_r106.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'scene':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'rig':rig.name,'action':source['action'],'kind':kind,'kit':'javelin3','frames':frames,'source_fps':scene.render.fps,'preview_fps':30,'raw_render_root':str(out),'baseline_scene':source['scene'],'baseline_sha256':source['sha256'],'approved_grip_scene':grip['scene'],'approved_grip_sha256':grip['sha256'],'mounts':mounts,'palm_fit':grip['palm_fit'],'changes':changes,'status':'Prepared grip follow-up; complete checks and visual review pending, no export/install.'};(HERE/f'manifest_{kind}.json').write_text(json.dumps(m,indent=2)+'\n');print('## R106 spare-only correction',kind,m['sha256'],changes,flush=True)
