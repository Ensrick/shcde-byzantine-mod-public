from pathlib import Path
ACTION='standing_aim_0'
exec(compile((Path(__file__).resolve().parent/'validate_final.py').read_text(),str(Path(__file__).resolve().parent/'validate_final.py'),'exec'))
