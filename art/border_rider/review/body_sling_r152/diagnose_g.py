from pathlib import Path
O=Path(__file__).resolve().parent;code=(O/'diagnose_c.py').read_text()
changes={'body_sling_c as sling':'body_sling_g as sling','read.frame(691)':'read.frame(721)','R152C':'R152G',"O/'_work/strap_c_static.npz'":"O/'_work/strap_g_static.npz'","O/'diagnosis_c.json'":"O/'diagnosis_g.json'","indices[:40]":"indices[:400]"}
for old,new in changes.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(O/'diagnose_c.py'),'exec'))
