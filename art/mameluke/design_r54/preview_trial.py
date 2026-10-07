"""Fast actual topology and weight-fit preview, not a final material review."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'inspect_body.py').read_text(encoding='utf-8')
s=s.replace("body=np.load(W/'capture.npz')['collider_Horse']", "original_body=np.load(W/'capture.npz')['collider_Horse'];body=np.load(D/'horse_weight_probe.npz')['body']")
s=s.replace("bad=np.load(W.parent/'design_r53/native_physics_loop_r53.npz')", "bad=np.load(D/'native_physics_loop_r54_trial.npz')")
s=s.replace("('bare',None),('r51j',old),('r53',bad)","('horse_fit',None),('armor_fit',bad)")
s=s.replace("D/'body_diagnostic'", "D/'fit_diagnostic'")
exec(compile(s,str(H/'inspect_body.py'),'exec'),globals())
