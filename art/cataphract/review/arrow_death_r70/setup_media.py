from pathlib import Path
H=Path(__file__).resolve().parent
src=(H.parent/'lance_drop_r69/render.py').read_text(encoding='utf-8')
src=src.replace('R69','R70').replace('lance_drop_r69','arrow_death_r70').replace('preservation_and_drop_regression.json','saved_checks.json').replace('read_text()',"read_text(encoding='utf-8')")
src=src.replace('for f in [*range(1,154,2),193]:','for f in ([1,73,193] if "--keys" in sys.argv else [*range(1,154,2),193]):')
src=src.replace('for f in range(155,193,2):shutil.copyfile','for f in ([] if "--keys" in sys.argv else range(155,193,2)):shutil.copyfile')
(H/'render.py').write_text(src,encoding='utf-8')
src=(H.parent/'lance_drop_r69/compose.py').read_text(encoding='utf-8').replace('lance_drop_r69','arrow_death_r70').replace('ordinary_death','arrow_death').replace('r69','r70').replace('read_text()',"read_text(encoding='utf-8')")
(H/'compose.py').write_text(src,encoding='utf-8')
