"""Create the narrowly scoped cloth helper from the recorded original recipe."""
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
p=R/'art/border_rider/candidates/shared_mount/refit_saved_mantle_r89.py'
s=p.read_text()
old='HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))'
assert s.count(old)==1
s=s.replace(old,"HERE=Path(__file__).resolve().parents[4]/'art/border_rider/candidates/shared_mount';sys.path.insert(0,str(HERE))")
old='input_pattern=np.array([tuple(delta@Vector(v)) for v in cut.reshape(-1,3)],dtype=np.float32)'
assert s.count(old)==1
s=s.replace(old,"input_pattern=np.load(OUT/'_work/cape_input_r133.npz')['pattern']\n    assert input_pattern.shape==(735,3),'R133 approved cape input must match native cut topology'")
(O/'refit_r133.py').write_text('"""R133 scoped copy: settled lance cape input, same solver and fit guard."""\n'+s,encoding='utf-8')
