from pathlib import Path
H=Path(__file__).resolve().parent
src=(H/'render_fit_c.py').read_text(encoding='utf8').replace("H/'fit_c_receipt.json'","H/'medium_d_receipt.json'").replace('for f in [0,13]:','for f in [0,20]:').replace("W/'fit_c_views'","W/'medium_d_close'").replace("H/'fit_c_render.json'","H/'medium_d_close_render.json'").replace('## R105C','## R105D')
p=H/'render_medium_close.py';assert not p.exists();p.write_text(src,encoding='utf8')
