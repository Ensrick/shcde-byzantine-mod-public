"""Unity-thread page reads of ByzantineUnits/ByzantinePreview in one S1 run, each with its chain of parent operations."""
import re
import sys

ops, reads = {}, []
pat = re.compile(r'plugin=(Byzantine\w+) .*?utc=(\S+) .*?event=art-(?:phase|realization) stage=(\S+) '
                 r'asset=("(?:[^"\\]|\\.)*"|\S+) operation_id=(\d+) parent_id=(\d+).*?elapsed_ms=(\S+)')
for line in open(sys.argv[1] + '/LogOutput.log', encoding='utf-8', errors='replace'):
    m = pat.search(line)
    if not m:
        continue
    plugin, utc, stage, asset, op, parent, ms = m.groups()
    ops[(plugin, op)] = (stage, asset, parent, float(ms))
    if stage == 'read' and plugin in ('ByzantineUnits', 'ByzantinePreview'):
        reads.append((plugin, op, parent, float(ms), asset.strip('"')[-60:], utc))
for plugin, op, parent, ms, asset, utc in reads:
    chain, p = [], parent
    while p != '0' and (plugin, p) in ops and len(chain) < 6:
        st, a, pp, pms = ops[(plugin, p)]
        chain.append(f'{st}({pms:.1f})')
        p = pp
    print(f'{plugin[9:]:>8} read {ms:5.1f} ms {utc[11:23]} ...{asset}  <- ' + ' <- '.join(chain))
