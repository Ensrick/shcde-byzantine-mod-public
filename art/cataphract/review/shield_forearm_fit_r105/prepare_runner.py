from pathlib import Path
H=Path(__file__).resolve().parent
src=H.parent/'current_shield_downward_r104/run.ps1';dest=H/'run.ps1';assert not dest.exists()
dest.write_text(src.read_text().replace('current_shield_downward_r104','shield_forearm_fit_r105').replace('R104','R105'),encoding='utf8')
