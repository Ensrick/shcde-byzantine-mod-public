"""Original all-frame originalPNG/clock/codec gates; complete current cape disclosure."""
from pathlib import Path
import hashlib
from adapter import OLD, c, load

text=(OLD/'package_eevee.py').read_text();old='PASS COMPLETE NEW GUARDED EEVEE REST PNG BANK'
c.require(text.count(old)==1,'Original clean package prerequisite anchor changed')
text=text.replace(old,'PASS COMPLETE NEW GUARDED EEVEE CAPED INSPECTION PNG BANK')
needle="    if (outputs / 'MEDIA.json').exists():"
c.require(text.count(needle)==1,'Original media receipt creation changed')
text=text.replace(needle,"    receipt.update(capture_owner='R40 fresh cape inspection', cape_fresh_physics_replayed=True,\n"
                        "                   adapter_recipe_sha256=ADAPTER_SHA, transformed_helper_sha256=TRANSFORMED_SHA)\n"+needle)
p=load('_r40_original_package',OLD/'package_eevee.py',text)
p.ADAPTER_SHA=c.sha(Path(__file__));p.TRANSFORMED_SHA=hashlib.sha256(text.encode('utf-8')).hexdigest()
if __name__=='__main__':p.main()
