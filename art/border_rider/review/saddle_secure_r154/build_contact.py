"""Separate G candidate; F failure retained. Only new native cape can yield."""
import os,sys,types
from pathlib import Path
O=Path(__file__).resolve().parent;sys.path.insert(0,str(O));os.environ['R154_TRIAL']='G';os.environ['R154_PROOF']='0'
source=(O/'build.py').read_text(encoding='utf-8').replace("('E','F')","('E','F','G')")
old="if any(tree.overlap(t) for n,t,l,h in parts if not(np.any(hi<l) or np.any(lo>h))):continue"
new="if any(tree.overlap(t) for n,t,l,h in parts if n!='BR_R89_Loop_Fitted_Cloth' and not(np.any(hi<l) or np.any(lo>h))):continue"
assert source.count(old)==1;source=source.replace(old,new)
needle=" # PROOF snapshots still use original action times, not a new actor clock."
addition=" globals()['visible_for_physics']=visible\n import cape_contact\n cape_new,cape_info=cape_contact.bake(sys.modules[__name__],states)\n"
assert source.count(needle)==1;source=source.replace(needle,addition+needle)
needle="read.frame(691);sc.frame_start=691;"
assert source.count(needle)==1;source=source.replace(needle,"bpy.data.objects['BR_R89_Loop_Fitted_Cloth'].hide_render=True;bpy.data.objects['BR_R89_Loop_Fitted_Cloth'].visible_camera=False;"+needle)
needle=" (O/(IDENT+'_build_'+TRIAL+'.json')).write_text"
assert source.count(needle)==1;source=source.replace(needle," report['cape_contact']=cape_info;report['visibility_replaced']=['BR_R89_Loop_Fitted_Cloth'];report['method']='Guided secured saddle socket and rigid full pole; original cape visibility replaced by native contact rebake on a copy with original topology/UV/materials.'\n"+needle)
exec(compile(source,str(O/'build.py'),'exec'))
