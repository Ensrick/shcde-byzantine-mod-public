"""Prepare a private-index claim containing only this round and its log row."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    rows = [line for line in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines()
            if line.startswith('2026-10-13 Sol CLAIM Hospitaller R26 run cloak and mantle:')]
    assert len(rows)==1
    spec = dict(whole=[path.relative_to(repo).as_posix() for path in here.iterdir()
                       if path.suffix in ('.py','.md')], rows=[dict(path='WORK_LOG.md',text=rows[0])])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('record(hospitaller): claim run cloak and mantle correction\n\n'
                                     'R26; retain failed R25 evidence and original body/gear/colour.\n\n'
                                     'Agent: Sol (ChatGPT Codex)\n')


if __name__ == '__main__':
    main()
