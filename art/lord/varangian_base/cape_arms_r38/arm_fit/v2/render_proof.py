"""Saved-source/candidate paired arm proof, original production PBR and lighting."""
import argparse
import bpy
import hashlib
import json
from pathlib import Path
import sys
from mathutils import Vector

OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5]
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/fit_proof_v2')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
BUILD=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/build.json')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--key',choices=('source','candidate'),required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    build=json.loads(BUILD.read_text());path=SOURCE if args.key=='source' else Path(build['candidate'])
    expected=SOURCE_SHA if args.key=='source' else build['candidate_sha256']
    assert Path(bpy.data.filepath).resolve()==path.resolve() and sha(path)==expected
    out=ROOT/args.key;out.mkdir(parents=True,exist_ok=False)
    freeze=json.loads((OWN/'PROOF_FREEZE.json').read_text())
    for p,digest in freeze['repo_dependencies'].items():assert sha(REPO/p)==digest,('Changed proof dependency',p)
    sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites'),str(REPO/'art/lord/varangian_base')]
    import gear_kit as gk,render_sprites as rs,game_team_tint
    scene=bpy.context.scene
    protected=[(o,i,s.link,s.material) for o in bpy.data.objects if o.type=='MESH' for i,s in enumerate(o.material_slots)
               if not s.material or not(s.material.get('team_colour') or s.material.get('lord_team_colour'))]
    cfg=json.loads((REPO/'art/hoplite/sprites/sprite_config.json').read_text())
    rs.setup_render(cfg,8);lights=rs.setup_lights(cfg,cfg['lighting']['preset'])
    pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
    for d in pref.devices:d.use=d.type=='CUDA'
    assert any(d.use and '3080 Ti' in d.name for d in pref.devices)
    scene.cycles.device='GPU';scene.cycles.use_denoising=True;scene.cycles.denoiser='OPTIX';scene.cycles.denoising_use_gpu=True
    scene.cycles.seed=0;scene.cycles.use_animated_seed=False
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.film_transparent=False
    game_team_tint.apply(1)
    for o,i,link,mat in protected:o.material_slots[i].link=link;o.material_slots[i].material=mat
    target=Vector((0,-.08,1.28));files=[]
    for view,direction,frame in [('front',(0,-4,.08),240),('right_side',(-4,0,.08),301)]:
        cam=gk.ensure_camera('R38 paired arm '+view);cam.location=target+Vector(direction)
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.1
        scene.frame_set(frame);bpy.context.view_layer.update();image=out/(view+'_'+str(frame)+'.png')
        gk.render_png(cam,image,(1080,1080))
        for o,i,link,mat in protected:assert o.material_slots[i].link==link and o.material_slots[i].material is mat
        files.append({'path':str(image),'sha256':sha(image),'frame':frame,'view':view,'direction':list(direction),
                      'target':list(target),'ortho_scale':1.1,'size':[1080,1080]})
        print('## R38 paired proof',args.key,view,frame,flush=True)
    assert sha(path)==expected
    record={'status':'SAVED ARMS FIT PROOF ONLY; AUTHOR REVIEW PENDING','key':args.key,'source':str(path),
            'source_sha256':expected,'build_sha256':sha(BUILD),'recipe_sha256':sha(__file__),
            'freeze_sha256':sha(OWN/'PROOF_FREEZE.json'),'images':files,'cycles_samples':8,'lights':lights,
            'native_saves':0,'limits':'Front240/rightside301 diagnostic production-material stills. Original cape stays hidden as in protected R34 fitting authority. This exposes the arm support without changing body/rig/actions/materials or image pixels; no motion clearance/coverage/acceptance claim.'}
    (out/'render.json').write_text(json.dumps(record,indent=2),encoding='utf-8')

if __name__=='__main__':main()
