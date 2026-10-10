from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
rec=json.loads((H/'scene_receipt.json').read_text());rows=[]
for p in [Path(rec['source']),R/rec['scene']]:
 bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 rows.append({m.name:{'hash':c.material_hash(m),'users':m.users,'fake':m.use_fake_user} for m in bpy.data.materials})
a,b=rows;delta={'missing':{n:v for n,v in a.items() if n not in b},'different':{n:[v,b[n]] for n,v in a.items() if n in b and v['hash']!=b[n]['hash']},'added':{n:v for n,v in b.items() if n not in a}}
(H/'material_probe.json').write_text(json.dumps(delta,indent=2)+'\n');print('## R81 material delta',delta,flush=True)
