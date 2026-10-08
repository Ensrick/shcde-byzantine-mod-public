"""Uniformly retime complete R128 native action without changing any poses/guards."""
import sys,json
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import height_draw_r128 as a

def main():
    name=sys.argv[sys.argv.index('--')+1];p=a.OUT/f'{name}_build_receipt.json';rec=json.loads(p.read_text())
    source=a.base.REPO/rec['candidate'];assert a.base.sha(source)==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
    assert scene.render.fps==24 and scene.frame_end==61
    before=a.inventory.inventory();rig=bpy.data.objects[a.base.br.RIG]
    keys=[(fc.data_path,fc.array_index,[(tuple(k.co),k.interpolation) for k in fc.keyframe_points])
        for l in rig.animation_data.action.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
    scene.render.fps=20
    candidate=a.OUT/f'_work/Border_Rider_{name.title()}_Draw_R128_20FPS.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(candidate));rig=bpy.data.objects[a.base.br.RIG]
    assert a.inventory.inventory()==before
    actual=[(fc.data_path,fc.array_index,[(tuple(k.co),k.interpolation) for k in fc.keyframe_points])
        for l in rig.animation_data.action.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
    assert actual==keys,'Uniform timing edit changed native poses/curves'
    rec.update(pre_retime_candidate=rec['candidate'],pre_retime_sha256=rec['candidate_sha256'],
        candidate=candidate.relative_to(a.base.REPO).as_posix(),candidate_sha256=a.base.sha(candidate),fps=20,
        loop_seconds=3.,timing_method='Same61 native pose keys and every interpolation unchanged; full action20fps rather than24fps',
        timing_recipe_sha256=a.base.sha(Path(__file__)))
    (a.OUT/f'{name}_timing_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',newline='\n')
    print('## R128 complete action uniformly retimed',name,'3 seconds; pose curves exact',flush=True)

if __name__=='__main__':main()
