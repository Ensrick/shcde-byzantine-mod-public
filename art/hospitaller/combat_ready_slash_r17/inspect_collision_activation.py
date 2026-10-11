"""Observe actual collision-deflection flags, separately from modifier visibility."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rows=[]
for obj in bpy.context.scene.objects:
    modifiers=[m for m in obj.modifiers if m.type=='COLLISION']
    if modifiers:
        settings=obj.collision
        rows.append(dict(object=obj.name,collision_use=getattr(settings,'use',None),
            settings_properties=[p.identifier for p in settings.bl_rna.properties],
            modifiers=[dict(name=m.name,viewport=m.show_viewport,render=m.show_render) for m in modifiers]))
rigged=[dict(object=o.name,modifier=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render)
    for o in bpy.context.scene.objects for m in o.modifiers if m.type=='ARMATURE' and not o.hide_render]
dump(a.out,dict(source_sha256=sha(a.source),rows=rows,visible_rig_modifiers=rigged))
print('ACTUAL VISIBLE RIG MODIFIERS',json.dumps(rigged),flush=True)
print(json.dumps([r for r in rows if r['object']=='Foot R1 | body' or any(m['viewport'] for m in r['modifiers'])]),flush=True)
