"""Inspect actual Mameluke equipment before committing to the full bank."""
from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import scene
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
x=scene.build();g=x['g'];m=x['m'];s=x['s'];OUT=scene.OUT
rows=[]
for mode in ('stationary','riding'):
    for aim,(name,deg,edit,root) in enumerate(x['bank'].AIMS):
        for i in (0,25,55,62,70,90,119):
            up,low,f,carry,bow,fitting=x['pose'](aim,i/30,mode)
            # Donor checks report hidden Border Rider outfit separately.
            donor=edit.check(s,up,low,f,carry,bow,fitting)
            actual={}
            targets=[m['by_name']['Mameluke_Seljuk_Eagle_Shield_R28'],m['by_name']['Mameluke_Arabic_Lance_R42']]
            projectiles=[s['flex'].obj,s['flex'].string]
            projectiles += [o for o in bpy.context.scene.objects if o.type=='MESH' and 'arrow' in o.name.lower() and not o.hide_render]
            for ob in targets:
                bt=g['mesh_tree'](ob)
                for obj in projectiles:
                    actual[ob.name+' / '+obj.name]=len(bt.overlap(g['mesh_tree'](obj)))
            rows.append(dict(mode=mode,aim=name,index=i,donor=donor,actual_equipment_contacts=actual))
        x['pose'](aim,55/30,mode)
        for view in ('game','side'):
            g['shoot'](OUT/'probe'/f'{mode}_{name}_{view}.png',view,512)
        (H/'probe_receipt.json').write_text(json.dumps(dict(checks=rows,underlap_live_error_m=x['underlap_errors'],author_review='pending',installed=False),indent=2))
        print('## R57 probed',mode,name,'contacts',max(v for r in rows[-7:] for v in r['actual_equipment_contacts'].values()),'donor failures',[r['donor']['failures'] for r in rows[-7:]],flush=True)
x['pose'](0,0,'riding')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Mameluke_R57_Live_Review_Setup.blend'))
print('## R57 eight-aim probe finished',flush=True)
