"""One unobstructed shoulder-to-hand view; hide back gear only for this render."""
import importlib.util,json,math
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r33_arm_diagnostic',HERE/'r39.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sen=a.setup(True);sen.rig.animation_data.action=bpy.data.actions[a.ACTION]
f=a.native(sen,0);front=sen.H.to_3x3()@sen.chest_front(f['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x));root=a.m.prior.prior.source;root.OUT=a.OUT
root.render(sen,f,'diagnostic_equipped',zero+90);root.render(sen,f,'diagnostic_equipped_left',zero-90)
for o in sen.review_shield+[sen.quiver]:o.hide_render=True
root.render(sen,f,'diagnostic_arms',zero+90);root.render(sen,f,'diagnostic_arms_left',zero-90)
a.write('diagnostic_receipt.json',{'candidate_sha256':a.c.shot.sha(a.CANDIDATE),'script_sha256':a.c.shot.sha(HERE/'diagnostic.py'),'time_s':0,'camera':['right','left'],'hidden_for_unobstructed_render_only':[o.name for o in sen.review_shield+[sen.quiver]],'saved':False})
