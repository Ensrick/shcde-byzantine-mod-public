"""Bounded body-only R21 drive probes; never save or modify the source scene."""
import bpy, sys, json, math, copy, argparse
from pathlib import Path
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import build_cycle as b

args=argparse.ArgumentParser()
args.add_argument('--name',default='A')
args.add_argument('--end',type=float,default=1.5)
args.add_argument('--recipe')
opt=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
original=copy.deepcopy(b.P)
b.P=copy.deepcopy(original)
changes={
 'A': {'contact':{'t':.86},'insert':{'t':1.16,'forward':-.05,'lean':28},'pry':{'t':1.4,'forward':-.04,'lean':22}},
 'B': {'contact':{'t':.86},'insert':{'t':1.16,'forward':-.04,'lean':30},'pry':{'t':1.4,'forward':-.04,'lean':24}},
 'C': {'contact':{'t':.86},'insert':{'t':1.16,'forward':-.045,'lean':26,'shoulder_drop_l':20},'pry':{'t':1.4,'forward':-.04,'lean':22,'shoulder_drop_l':20}},
 'D': {'contact':{'t':.86},'insert':{'t':1.16},'pry':{'t':1.4}},
 'baseline': {},
}
if opt.recipe:
    b.P=json.loads(Path(opt.recipe).read_text())
else:
    for k in b.P['knots']: k.update(changes[opt.name].get(k['phase'],{}))
for o in (b.rig,b.shovel,b.soil,b.shield): o.animation_data_clear()
b.scene.render.fps=b.P['fps']
rows=[]; previous=None; previous_q={}; maxima={s:{'step_deg':0,'t':None} for s in 'lr'}
failure=None
for i in range(round(opt.end*b.P['fps'])+1):
    t=i/b.P['fps']; b.scene.frame_set(i+1)
    try: row=b.pose(t,previous)
    except Exception as e:
        failure={'t':t,'error':str(e)}
        print('DRIVE_FAIL',json.dumps(failure),flush=True); break
    compact={'t':t,'sample':{k:(list(v) if k=='tip' else v) for k,v in b.sample(t).items()},'arms':row['arms'],'knees':row.get('knees',{})}
    for s in 'lr':
        q=(b.W @ b.pb['upperarm_'+s].matrix).to_quaternion().normalized()
        if s in previous_q:
            dq=q.rotation_difference(previous_q[s]).normalized()
            step=math.degrees(2*math.atan2(Vector((dq.x,dq.y,dq.z)).length,abs(dq.w)))
            compact.setdefault('native_upper_step_deg',{})[s]=step
            if step>maxima[s]['step_deg']: maxima[s]={'step_deg':step,'t':t}
        previous_q[s]=q
    rows.append(compact); previous=row
    if i%15==0: print('DRIVE_PROGRESS',opt.name,t,flush=True)
receipt={'name':opt.name,'builder':'current exact pose gates; preceding native sample from source endpoint','failure':failure,'maxima':maxima,'recipe':b.P,'rows':rows}
out=b.OUT/('drive_'+opt.name+'.json'); out.write_text(json.dumps(receipt,indent=2))
print('DRIVE_RESULT',json.dumps({'name':opt.name,'samples':len(rows),'failure':failure,'maxima':maxima,'receipt':str(out)}),flush=True)
