"""Root-only native entry; this file never dispatches a child itself."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_common import install, case_from_freeze, stage_source, preload_core_dispatch, PIPE


def main():
    stage, freeze = sys.argv[-2], Path(sys.argv[-1])
    if stage not in ('prepare', 'solve', 'saved_audit'):
        raise ValueError('Explicit native stage required')
    c = install(case_from_freeze(freeze))
    if stage == 'saved_audit':
        core = preload_core_dispatch()
        c.require(core.c is c, 'R48 core dispatch/contract identity differs')
    import native_common, completed_output
    c.require(Path(native_common.__file__).resolve() == (PIPE / 'native_common.py').resolve()
              and Path(completed_output.__file__).resolve() == (PIPE / 'completed_output.py').resolve(),
              'Original native/output helper identity differs')
    if stage != 'saved_audit':
        c.validate_freeze(c.read(freeze))
    from verify_model import verify
    verify(c, stage)
    recipe, text = stage_source(stage)
    exec(compile(text, str(recipe), 'exec'), {'__name__': '__main__', '__file__': str(recipe)})


if __name__ == '__main__':
    main()
