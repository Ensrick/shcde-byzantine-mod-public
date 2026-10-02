import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parent)]
import b1_common as b1
import landing_metrics as lm
KIND=sys.argv[sys.argv.index('--')+1];results={}
for rnd in ['death_physics_r1','death_physics_r2']:
 root=HERE.parent/rnd;rec=json.loads((root/(KIND+'_build.json')).read_text())
 bpy.ops.wm.open_mainfile(filepath=rec['candidate']);ctx=b1.Ctx()
 ctx.detach();ref=lm.ready_world(ctx,b1,root/('death_'+KIND+'.json'))
 b1.ac.play(ctx.rig,next(a for a in bpy.data.actions if a.name=='Hoplite_Bullet_'+KIND+'_Full'))
 bpy.context.scene.frame_set(82)
 results[rnd]=lm.measure(ctx.rig,ref,KIND)
(HERE/(KIND+'_landing.json')).write_text(json.dumps(results,indent=2))
print('LANDED',KIND,json.dumps({k:{n:v for n,v in r.items() if n!='landmarks'} for k,r in results.items()}),flush=True)
