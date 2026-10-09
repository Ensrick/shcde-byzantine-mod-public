"""Render the early raw standing snapshot; never present as complete motion."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
base=Path(__file__).with_name('render_action.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='abb634c9175e94ccc1814cf38e631f854047d9318bde9faa7426a581fe027e2a'
folder=Path(sys.argv[-1]).parent;r=json.loads((folder/'preview_120.json').read_text());raw=folder/'preview_120.npz'
assert hashlib.sha256(raw.read_bytes()).hexdigest()==r['raw_sha256']
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['source_sha256']
old=bpy.data.objects['Lord_R11_Continuous_Cloak'];mesh=old.data.copy()
new=bpy.data.objects.new('R14 early native cloth snapshot',mesh);bpy.context.scene.collection.objects.link(new);new.shape_key_clear()
new.data.vertices.foreach_set('co',np.load(raw)['positions'].ravel());new.data.update();shell=new.modifiers.new('Actual2mm review shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
old.hide_render=True;old.hide_set(True)
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
code=base.read_text();assert code.count('for f in range(start,end+1):')==1
code=code.replace('for f in range(start,end+1):','for f in [start]:')
code=code.replace('(240,320)','(480,640)').replace('resolution=[240,320]','resolution=[480,640]')
exec(compile(code,str(base),'exec'),globals())
receipt=json.loads((out/'receipt.json').read_text());receipt.update(rendered_frames=[120],raw_snapshot_sha256=r['raw_sha256'],scope='One early standing raw native snapshot only; incomplete action. No scene save or projection. Not author approval.')
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
