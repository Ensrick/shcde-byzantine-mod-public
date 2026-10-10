"""Scoped packaging/tracking recipe, executed only after actual visual inspection."""
from pathlib import Path
import ast
H=Path(__file__).resolve().parent;P=H.parent
t=(P/'design_r83/finish.py').read_text()
t=t.replace('design_r83','design_r84').replace('saber_r83','saber_r84').replace('mameluke_slow_walk','mameluke_gallop').replace('Mameluke_R83_Saber_Slow_Walk_Review','Mameluke_R84_Saber_Gallop_Review')
t=t.replace("['mam_r83_build','mam_r83_recover_saved','mam_r83_check','mam_r83_render']", "['mam_r84_build','mam_r84_check','mam_r84_render']")
t=t.replace('horse and walking garments follow the protected original cycle','galloping horse and armor follow the protected original stride').replace('saber walking visual','saber gallop visual')
start=t.index("line='2026-10-10 Sol R83 SABER SLOW WALK")
end=t.index('\nfor n in',start)
t=t[:start]+"line='2026-10-10 Sol R84 SABER GALLOP ready for author native review: original approved R76 coordinated saddle/torso/head balance and entire horse/cloth/tack preserved at65 saved whole/half poses. Five native right-arm carry controls use approved R83 saber posture; original40 fingers, fixed palm grip, source meshes/shaders/actions/guards retained.65 complete saved equipped saber checks and65 actual shield/chest/visible-horse checks pass. Full32-phase40fps action rendered96 actual Cycles frames in game/right/front, complete64-frame two-cycle GIF self-reviewed and Downloads snapshot verified. Original approved gallop rear wrap seam retained, no new horse-armor clearance certificate. Representative appearance only; native author verdict pending. Next full variant/team/horse/loadout eight-facing local gallery and mounted bow independent aim/gait/layer audit. No sprites/runtime/install/game.'"+t[end:]
t=t.replace('review checklist (R83)','review checklist (R84)').replace('Complete native candidate ready; author verdict pending, R83','Shown representative native action author approved, R83').replace('Open; next native action after R83 verdict','Complete native candidate ready; author verdict pending, R84')
t=t.replace("add=' R82 shown native lance walk/armor author approved by exact scene/media hashes in design_r82/AUTHOR_APPROVAL_2026-10-10.json. '+line", "add=' R83 shown native saber slow walk author approved by exact scene/media hashes in design_r83/AUTHOR_APPROVAL_2026-10-10.json. '+line")
t=t.replace('R83 local native review snapshot verified','R84 local native review snapshot verified')
ast.parse(t);(H/'finish.py').write_text(t)
print('R84 finish recipe scoped and AST parsed')
