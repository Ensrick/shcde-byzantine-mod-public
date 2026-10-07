from pathlib import Path
H=Path(__file__).resolve().parent
s=(H.parent/'design_r53/check_clay.py').read_text(encoding='utf-8')
s=s.replace("W.parent/'design_r53'", "W.parent/'design_r54'").replace("D=W.parent/'design_r53'", "D=W.parent/'design_r54'")
s=s.replace("native_physics_loop_r53.npz", "native_physics_loop_r54.npz")
s=s.replace("body=np.load(W/'capture.npz')['collider_Horse']", "body=np.load(D/'horse_weight_probe.npz')['body']")
exec(compile(s,str(H/'check_trial.py'),'exec'),globals())
