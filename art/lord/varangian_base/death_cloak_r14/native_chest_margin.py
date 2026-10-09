"""Return to chest-bound cape;15mm additional rear allowance within original cap."""
import hashlib
from pathlib import Path
base=Path(__file__).with_name('native_death.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='527a09cf10bf99250bcf729162a727e4b378d58cbe05a7c5a62c0ecda1268f68'
code=base.read_text();old='CLOTH_CLOCK_SCALE=2'
insertion='''
code=code.replace("collider_names=[", "collider_names=['Lord_Mace',",1)
marker=";colliders.append(ob)"
assert code.count(marker)==1
code=code.replace(marker,marker+"\\n if n=='Lord_Mace':ob.collision.thickness_outer=.01")
'''
assert code.count(old)==1;code=code.replace(old,insertion+'\n'+old)
assert code.count('COLLAR_REARWARD_M=.045')==1
code=code.replace('COLLAR_REARWARD_M=.045','COLLAR_REARWARD_M=.060')
exec(compile(code,str(base),'exec'),globals())
report.update(attachment='Original chest matrix;60mm rear fitting allowance',mace_collision_margin_m=.01,displayed_mantle='R2 physical cloak | Shoulder wrap')
(OUT/'report.json').write_text(json.dumps(report,indent=2))
