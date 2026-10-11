from pathlib import Path
O=Path(__file__).resolve().parent;code=(O/'measure_soft_contact.py').read_text()
for old,new in {'body_sling_l as sling':'body_sling_shoulder as sling',"for row in bank['sources']:":"for row in bank['sources'][1:]:",'R152L SOFT CONTACT':'R152 SHOULDER SOFT CONTACT',"O/'soft_contact_measurements.json'":"O/'soft_contact_shoulder.json'"}.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(O/'measure_soft_contact.py'),'exec'))
