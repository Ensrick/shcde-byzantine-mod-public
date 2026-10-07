"""Native before/after rendering with identical cameras, timing and production light."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
OUT=R/'art/border_rider/review/rear_draw_r124'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    files={'before':R/'art/border_rider/review/bow_case_r122/medium_r120_receipt.json',
           'after':OUT/'rear_draw_r124_receipt.json'}
    report={}
    for label,path in files.items():
        rec=json.loads(path.read_text());scene=R/rec['candidate']
        assert sha(scene)==rec['candidate_sha256']
        assert rec['samples']==60
        bpy.ops.wm.open_mainfile(filepath=str(scene))
        cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
        rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        bpy.context.scene.cycles.device='GPU'
        cam=gk.ensure_camera('R124_Before_After')
        gk.aim_camera(cam,Vector((-.15,-.38,1.69)),Vector((1,0,-.06)),2.8)
        frames={}
        for i in range(60):
            bpy.context.scene.frame_set(rec['start']+i)
            p=OUT/'_work/comparison'/label/f'{i+1:03d}.png';p.parent.mkdir(parents=True,exist_ok=True)
            gk.render_png(cam,p,(640,640));frames[p.relative_to(OUT).as_posix()]=sha(p)
        report[label]=dict(candidate_sha256=rec['candidate_sha256'],frames=frames,source_unchanged=sha(scene)==rec['candidate_sha256'])
        print('## R124 comparison rendered',label,flush=True)
    report.update(camera=dict(direction=[1,0,-.06],target=[-.15,-.38,1.69],ortho_scale=2.8),
        fps=30,samples_per_cycle=60,appearance='Cycles8 OPTIX atlas lights',
        limitation='Close view clips spear tip; separate full-horse three-angle review includes complete spear.',
        recipe_sha256=sha(__file__))
    (OUT/'comparison_frames.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
