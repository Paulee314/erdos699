#!/usr/bin/env python3
"""Coverage check for a w699_v3 run made of many checkpoint (CERTFILE) files.

usage: cover_check.py LO HI [--block 1000000] [--gaps] CERTFILE...

Reads every 'B lo hi checked candidates fallback near_misses' line, ignores torn lines
(a run killed mid-write), and checks that the blocks tile [LO, HI) exactly:
1e6-aligned, no overlaps, no gaps. A block seen twice (re-run after a restart) is fine
only if both lines agree exactly. Prints totals, the near-miss blocks, and either
COVERAGE_OK or the missing ranges. With --gaps, prints only the missing ranges
as 'lo hi' lines (merged), for the resume driver.
"""
import sys

def main():
    a = sys.argv[1:]
    gaps_only = '--gaps' in a
    a = [x for x in a if x != '--gaps']
    block = 1000000
    if '--block' in a:
        k = a.index('--block'); block = int(a[k + 1]); del a[k:k + 2]
    LO, HI, files = int(a[0]), int(a[1]), a[2:]
    seen, bad, torn = {}, [], 0
    for f in files:
        for line in open(f, errors='replace'):
            p = line.split()
            if len(p) != 7 or p[0] != 'B' or not all(x.isdigit() for x in p[1:]):
                torn += 1; continue
            lo, hi, *cnt = map(int, p[1:])
            if lo < LO or hi > HI:
                continue
            if lo % block or (hi - lo != block and hi != HI):
                bad.append(f'unaligned block {lo} {hi} in {f}'); continue
            if lo in seen and seen[lo] != (hi, *cnt):
                bad.append(f'conflicting lines for block {lo}: {seen[lo]} vs {(hi, *cnt)}')
            seen[lo] = (hi, *cnt)
    gaps, x = [], LO
    for lo in sorted(seen):
        if lo > x: gaps.append((x, lo))
        x = max(x, seen[lo][0])
    if x < HI: gaps.append((x, HI))
    if gaps_only:
        for g in gaps: print(*g)
        return 0
    tot = [sum(v[i] for v in seen.values()) for i in range(1, 5)]
    print(f'blocks={len(seen)} checked={tot[0]} candidates={tot[1]} fallback={tot[2]} near_misses={tot[3]} torn_lines={torn}')
    for lo in sorted(seen):
        if seen[lo][4]: print(f'near-miss block: {lo} {seen[lo][0]} ({seen[lo][4]})')
    for b in bad: print('ERROR', b)
    for g in gaps: print('GAP', *g)
    if not gaps and not bad: print('COVERAGE_OK')
    return 1 if (gaps or bad) else 0

sys.exit(main())
