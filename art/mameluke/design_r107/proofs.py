from pathlib import Path
import importlib.util
H=Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r107_render',H/'render.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.run('proofs')
