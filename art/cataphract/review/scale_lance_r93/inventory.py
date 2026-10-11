from pathlib import Path
import bpy,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
rec=json.loads((H.parent/'border_lance_r66/author_approval.json').read_text());p=Path(rec['candidate_scene']);assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
rows=[{'name':o.name,'verts':len(o.data.vertices),'visible':not o.hide_render,'keys':len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0,'mods':[m.type for m in o.modifiers]} for o in bpy.context.scene.objects if o.type=='MESH']
(H/'_work/inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
print('## R93 inventory',json.dumps([x for x in rows if any(k in x['name'] for k in ['Cloak','Plume','Lance','Shield','Torso'])]),flush=True)
