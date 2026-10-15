"""Preload the original core dispatch before the frozen greeting audit bootstrap."""
from pathlib import Path
import sys

OWN=Path(__file__).resolve().parent
CLOTH=OWN.parent/'cloth'
sys.path.insert(0,str(CLOTH))
from case_common import c,PIPE,load


def install_core_dispatch():
    """Resolve one colliding module name without replacing the greeting contract."""
    c.require(sys.modules.get('contract') is c and Path(c.OWN).resolve()==PIPE.resolve(),
              'Original cached greeting contract identity changed')
    module=load('dispatch',PIPE/'dispatch.py')
    c.require(Path(module.__file__).resolve()==(PIPE/'dispatch.py').resolve()
              and module.c is c and callable(module.free_memory),
              'Saved audit must import free_memory from the original core dispatch')
    c.require(sys.modules['contract'] is c and sys.modules['dispatch'] is module,
              'Core-dispatch preload replaced the greeting contract')
    return module


def main():
    c.require(sys.argv[-2]=='saved_audit','This shim is saved-audit only')
    freeze=c.read(Path(sys.argv[-1]));sources=freeze['orchestration_sha256']
    c.require(sources.get(str(Path(__file__).resolve()))==c.sha(__file__),
              'New native shim absent from actual host orchestration authority')
    c.require(sources.get(str((PIPE/'dispatch.py').resolve()))==c.sha(PIPE/'dispatch.py'),
              'Original core dispatch absent from actual orchestration authority')
    c.verify_files(sources)
    install_core_dispatch()
    bootstrap=load('_r48_original_greeting_native_bootstrap',CLOTH/'native_bootstrap.py')
    c.require(bootstrap.c is c and bootstrap.PIPE==PIPE,
              'Frozen greeting bootstrap lost its cached contract')
    print('R48 original core dispatch/free_memory and greeting contract resolved',flush=True)
    return bootstrap.main()


if __name__=='__main__':main()
