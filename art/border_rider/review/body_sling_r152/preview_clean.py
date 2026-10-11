from pathlib import Path
O=Path(__file__).resolve().parent;code=(O/'preview_fit.py').read_text()
for old,new in {'body_sling_l as sling':'body_sling_clean as sling',"('l_'+view+'.png')":"('clean_'+view+'.png')"}.items():
 assert old in code,old;code=code.replace(old,new)
exec(compile(code,str(O/'preview_fit.py'),'exec'))
