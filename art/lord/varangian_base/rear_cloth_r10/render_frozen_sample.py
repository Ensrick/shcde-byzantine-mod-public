"""Read-only exact native sample render, not a completed-motion review."""
import bpy,sys,json,numpy as np,hashlib
from pathlib import Path
sample=Path(sys.argv[-2]);out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
data=np.load(sample);positions=data['positions'];frame=int(data['frame']);assert positions.shape==(1241,3)
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];next(m for m in cape.modifiers if m.type=='CLOTH').show_viewport=False
cape.hide_render=True;cape.hide_set(True)
display=bpy.data.objects.new('R10 exact frozen diagnostic cloth',cape.data.copy());bpy.context.scene.collection.objects.link(display)
display.shape_key_clear();display.data.vertices.foreach_set('co',positions.ravel());display.data.update()
solid=display.modifiers.new('2mm display thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
sc=bpy.context.scene;sc.frame_start=sc.frame_end=frame
base=Path(__file__).parent.parent/'render_motion_checkpoint_r19.py'
render=out/'views';sys.argv=[sys.argv[0],'--all5',str(render)]
exec(compile(base.read_text(),str(base),'exec'),{'__file__':str(base),'__name__':'__main__'})
(out/'receipt.json').write_text(json.dumps(dict(native_frame=frame,sample=str(sample),sample_sha256=hashlib.sha256(sample.read_bytes()).hexdigest(),scope='Exact captured single native sample in five views; no full motion approval'),indent=2))
