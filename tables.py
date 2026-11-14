#!/usr/bin/env python3
"""Mean and std-dev tables (no pandas)."""
import csv
import os
import statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get('CN_RESULTS', os.path.join(HERE, 'results'))
OUT = os.path.join(RES, 'tables')


def val(x):
    try:
        return float(x)
    except ValueError:
        return x


def sd(v):
    return statistics.stdev(v) if len(v) > 1 else 0.0


def summarize(path, keys, cols, out):
    g = defaultdict(lambda: defaultdict(list))
    with open(path) as f:
        for r in csv.DictReader(f):
            k = tuple(val(r[c]) for c in keys)
            for c in cols:
                g[k][c].append(float(r[c]))
    header = list(keys) + ['n']
    for c in cols:
        header += [c + '_mean', c + '_sd']
    rows = []
    for k in sorted(g):
        row = list(k) + [len(g[k][cols[0]])]
        for c in cols:
            row += [round(statistics.mean(g[k][c]), 3),
                    round(sd(g[k][c]), 3)]
        rows.append(row)
    os.makedirs(OUT, exist_ok=True)
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print('Wrote %s (%d rows)' % (out, len(rows)))


def main():
    single = os.path.join(RES, 'summary.csv')
    compete = os.path.join(RES, 'compete.csv')
    if os.path.exists(single):
        summarize(single, ['rtt_ms', 'loss_pct', 'buf_x_bdp', 'algo'],
                  ['throughput_mbps', 'utilization', 'retransmits',
                   'queue_delay_ms'],
                  os.path.join(OUT, 'single_flow_summary.csv'))
    if os.path.exists(compete):
        summarize(compete, ['flow1', 'flow2', 'buf_x_bdp'],
                  ['tput1_mbps', 'tput2_mbps', 'jain'],
                  os.path.join(OUT, 'compete_summary.csv'))


if __name__ == '__main__':
    main()
