"""Fresh equipped audit with R74 pose and foot path."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=HERE.parent/'shooting_recovery_r73/audit.py'
code=source.read_text().replace("code=(HERE/'render.py').read_text()", "import runpy;code=runpy.run_path(str(HERE/'render.py'),run_name='r74_recipe')['code']")
exec(compile(code,str(source),'exec'),{'__file__':str(HERE/'audit.py'),'__name__':'__main__'})
