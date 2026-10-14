from pathlib import Path
import runpy,sys
path=Path(__file__).resolve().parent/'build.py'
sys.argv=[str(path),'--','lamellar']
runpy.run_path(str(path),run_name='__main__')
