"""Same-camera old preparation versus direct aim, plus unobstructed chain."""
import importlib.util,sys
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('compare',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
name=sys.argv[sys.argv.index('--')+1]
if name=='after':c.a.r18.CANDIDATE=m.CANDIDATE
sen=m.setup();path=m.Path(sen)
if name=='after':
    sen.rig.animation_data.action=bpy.data.actions[m.ACTION];sample=lambda t:pk.native(sen,t)
else:
    oldpk=m.module('old_prepare',HERE.parent/'upward_shot_r28'/'package.py')
    sen.rig.animation_data.action=bpy.data.actions['Sentinel_Recurve_Opening_R29'];sample=lambda t:oldpk.native(sen,t)
for i,t in enumerate([path.anchor,path.aim_end,path.source_times[19]]):
    f=sample(t);f['phase']=i+1;m.render(sen,f,'comparison_'+name,45)
if name=='after':
    for obj in sen.review_shield:obj.hide_render=True
    bpy.context.view_layer.update();bpy.context.scene.render.filepath=str(m.OUT/'diagnostic_no_shield.png');bpy.ops.render.render(write_still=True)
