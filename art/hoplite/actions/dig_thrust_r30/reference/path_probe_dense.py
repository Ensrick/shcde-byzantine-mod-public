"""Bounded 60fps native approach diagnostic, reusing the frozen sparse probe.

This authors no keys/scenes and never changes the root-owned case or builder.
The exact contact elbow is applied at the last approach sample; the measured
transition and original gates are recorded rather than inferred from proximity.
"""
from pathlib import Path
import argparse,sys
dense_parser=argparse.ArgumentParser()
dense_parser.add_argument('--amplitude',type=float,default=4)
dense_parser.add_argument('--weight-mode',choices=('ramp','constant'),default='ramp')
dense_parser.add_argument('--out',default='out/probe_path_dense_a4_ramp.json')
dense_args=dense_parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
dense_amplitude=dense_args.amplitude;dense_weight_mode=dense_args.weight_mode
source=Path(__file__).with_name('path_probe.py').read_text()
source=source.replace("samples=[('approach',i/16) for i in range(17)]+[('insert',i/4) for i in range(1,5)]","samples=[('approach',i/54) for i in range(55)]+[('insert',i/4) for i in range(1,5)]")
source=source.replace("elif args.variant=='soft_dep':p['shoulder_drop_l']=max(0,C['shoulder_drop_l']*w-2*math.sin(math.pi*w))","elif args.variant=='soft_dep':p['shoulder_drop_l']=max(0,C['shoulder_drop_l']*w-dense_amplitude*math.sin(math.pi*w))")
source=source.replace('solver.guide_weight=100','solver.guide_weight=(1000 if dense_weight_mode==\'constant\' else 100+900*w*w*(3-2*w))')
needle="H=T@G;E,a=solver.solve(s,H,guide[s],previous=prev[s]);solver.apply(s,H,E);prev[s]=a;native="
replacement="""H=T@G;E,a=solver.solve(s,H,guide[s],previous=prev[s])
   if phase=='insert' or u==1:
    E=guide[s].copy();Sa=(W@pb['upperarm_'+s].matrix).translation;aa,mm=angles(s,Sa,E,H,T)
    if mm<0:raise ValueError('Exact contact outside original wrist bounds')
    a={**a,**aa,'shoulder':vec(Sa),'elbow':vec(E),'wrist':vec(H.translation),'exact_contact_elbow':True}
   solver.apply(s,H,E);prev[s]=a;native="""
if needle not in source:raise ValueError('Sparse probe seam changed; do not silently adapt')
source=source.replace(needle,replacement)
source=source.replace("rows.append(row)\n if flags:","""for side in 'lr':
  prior=rows[-1].get('arms',{}).get(side,solver.baseline[side]);now=row['arms'][side]
  wriststep=max(abs((now[n]-prior[n]+180)%360-180) for n in ('supination','extension','deviation_radial'))
  now['wrist_anatomy_step_deg']=wriststep
  rotstep=max(now['world_rotation_step_deg'].values())
  if wriststep>6:flags.append({'gate':'wrist_continuity_review_target','side':side,'step_deg':wriststep})
  if rotstep>8:flags.append({'gate':'rotation_continuity_review_target','side':side,'step_deg':rotstep})
 rows.append(row)
 if flags:""")
source=source.replace("'variant':args.variant,'seconds':","'variant':args.variant,'depression_amplitude_deg':dense_amplitude,'guide_weight_mode':dense_weight_mode,'seconds':")
sys.argv=[sys.argv[0],'--','--variant','soft_dep','--out',dense_args.out]
exec(compile(source,str(Path(__file__).with_name('path_probe.py')),'exec'),globals())
