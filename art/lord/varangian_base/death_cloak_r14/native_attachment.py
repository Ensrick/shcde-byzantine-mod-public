"""Death fitting trial: actual mantle triangle targets and mace collision margin.

Changes private simulation attachments/collision only. The native v1/v2 setups
and archives remain separate and unchanged. No body posing or projection.
"""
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
MANTLE_SURFACE_BIND=True
'''
assert code.count(old)==1;code=code.replace(old,insertion+'\n'+old)
exec(compile(code,str(base),'exec'),globals())
report.update(attachment='Displayed mantle triangle barycentrics plus12mm outward normal',mace_collision_margin_m=.01)
(OUT/'report.json').write_text(json.dumps(report,indent=2))
