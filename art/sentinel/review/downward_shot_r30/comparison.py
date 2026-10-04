"""Same-camera saved level/downward aim and unobstructed arm proof."""
import importlib.util,math,sys
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r30_comparison',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
name=sys.argv[sys.argv.index('--')+1]
if name=='after':c.a.r18.CANDIDATE=m.CANDIDATE
sen=m.setup();path=m.Path(sen)
if name=='after':
    sen.rig.animation_data.action=bpy.data.actions[m.ACTION]
    f=pk.native(sen,path.anchor+m.AIM_SECONDS)
else:f=path.source_sample(path.anchor)
f['phase']=1;m.render(sen,f,'comparison_'+name,45)
if name=='after':
    for obj in sen.review_shield:obj.hide_render=True
    # The dressing adapter restores torso visibility on every show(), so hide
    # only after the equipped pose/camera are already applied.
    bpy.context.view_layer.update()
    bpy.context.scene.render.filepath=str(m.OUT/'diagnostic_no_shield_0001.png')
    bpy.ops.render.render(write_still=True)
print('## R30 comparison and unobstructed proof rendered',flush=True)
