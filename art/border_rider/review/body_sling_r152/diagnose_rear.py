from pathlib import Path
O=Path(__file__).resolve().parent;code=(O/'diagnose_c.py').read_text()
for old,new in {'body_sling_c as sling':'body_sling_l as sling','R152C':'R152L REAR',"['sources'][0]":"['sources'][1]",'read.frame(691)':'read.frame(751)',"O/'_work/strap_c_static.npz'":"O/'_work/strap_l_rear.npz'","O/'diagnosis_c.json'":"O/'diagnosis_l_rear.json'",'indices[:40]':'indices[:400]','//4':'//6'}.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(O/'diagnose_c.py'),'exec'))
