from pathlib import Path
ACTION='standing_aim_4'
exec(compile((Path(__file__).resolve().parent/'validate_clean.py').read_text(),str(Path(__file__).resolve().parent/'validate_clean.py'),'exec'))
