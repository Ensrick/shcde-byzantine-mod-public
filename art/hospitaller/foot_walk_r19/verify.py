"""Verify verbatim native samples and exact absolute-key playback."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_walk_r18/verify_cloth.py'
code=source.read_text()
assert code.count('cloth.settings.quality==10 and cloth.collision_settings.collision_quality==8')==1
code=code.replace('cloth.settings.quality==10 and cloth.collision_settings.collision_quality==8',
                  'cloth.settings.quality==16 and cloth.collision_settings.collision_quality==12')
marker='assert not enabled'
assert code.count(marker)==1
code=code.replace(marker,marker+"\nsheath=bpy.data.objects['Foot R1 | short sheath']\nassert abs(sheath.collision.thickness_outer-r['contact_override']['sheath_outer'])<1e-6\nassert abs(sheath.collision.cloth_friction-r['contact_override']['sheath_friction'])<1e-6")
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r19_native_verify'))
