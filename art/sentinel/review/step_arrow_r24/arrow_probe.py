import importlib.util,json
from pathlib import Path
p=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r24_probe',p/'motion.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
sen=m.setup()
m.write('arrow_geometry.json',{'vertices':[list(m.c.bs.SOL_ARROW@v.co) for v in sen.arrow.data.vertices],'materials':[x.name for x in sen.arrow.data.materials],'faces':[(list(f.vertices),f.material_index) for f in sen.arrow.data.polygons]})
print('## Arrow probe',len(sen.arrow.data.vertices),flush=True)
