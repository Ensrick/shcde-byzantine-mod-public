"""Double native bake density; preserve physical caps and seconds-based cadence."""
from pathlib import Path
H=Path(__file__).resolve().parent
changes={
 'build_motion.py': [('FPS=60;','FPS=120;'),('solver,rig,fingers=init()','solver,rig,fingers=init(dt=1/FPS)')],
 'check_saved.py': [('97<=frame<=119','193<=frame<=225'),('>2.05:viol.append', '>1.025:viol.append'),('q%24==0','q%48==0'),('385 full/half','769 full/half')],
 'check_quality.py': [('dt=1/60','dt=1/scene.render.fps'),('(scene.frame_end-1)/60','(scene.frame_end-1)/scene.render.fps'),('[1,33,65,97,129,161,193]','[1,65,129,193,257,321,385]')],
 'assemble_media.py': [('(1,33,65,97,129,161,193)','(1,65,129,193,225,257,289,321,385)')],
 'check_video.py': [('1+(f-1)*4','1+(f-1)*8')],
 'export_body.py': [('(frame-1)/60','(frame-1)/120'),("'fps':60","'fps':120")]
}
for n,rows in changes.items():
 p=H/n;s=p.read_text(encoding='utf-8')
 for old,new in rows:assert old in s,(n,old);s=s.replace(old,new)
 p.write_text(s,encoding='utf-8')
