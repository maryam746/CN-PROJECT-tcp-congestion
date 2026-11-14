#!/usr/bin/env python3
"""Competition figure: throughput split and Jain's index per pair."""
import csv
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get('CN_RESULTS', os.path.join(HERE, 'results'))
FIG = os.path.join(RES, 'figures')


def load():
    path = os.path.join(RES, 'tables', 'compete_summary.csv')
    with open(path) as f:
        return [dict(r) for r in csv.DictReader(f)]


def label(r):
    return '%s vs %s\n%gx BDP' % (r['flow1'], r['flow2'], float(r['buf_x_bdp']))


def main():
    rows = load()
    names = [label(r) for r in rows]
    t1 = [float(r['tput1_mbps_mean']) for r in rows]
    t2 = [float(r['tput2_mbps_mean']) for r in rows]
    jn = [float(r['jain_mean']) for r in rows]
    js = [float(r['jain_sd']) for r in rows]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.5))
    xs = range(len(rows))
    a.bar(xs, t1, label='first algorithm (h1)', color='#4c72b0')
    a.bar(xs, t2, bottom=t1, label='second algorithm (h2)', color='#dd8452')
    a.set_xticks(list(xs))
    a.set_xticklabels(names, fontsize=8)
    a.set_ylabel('Throughput (Mbps)')
    a.set_title('Bandwidth split (mean of 3 runs)')
    a.legend()
    b.bar(xs, jn, yerr=js, capsize=3, color='#55a868')
    b.axhline(1.0, color='gray', linestyle='--', linewidth=0.8)
    b.axhline(0.5, color='gray', linestyle=':', linewidth=0.8)
    b.set_xticks(list(xs))
    b.set_xticklabels(names, fontsize=8)
    b.set_ylim(0, 1.05)
    b.set_ylabel("Jain's fairness index")
    b.set_title('Fairness (1.0 = equal, 0.5 = one flow takes all)')
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    out = os.path.join(FIG, 'fig_compete.png')
    fig.savefig(out, dpi=150)
    print('Saved', out)


if __name__ == '__main__':
    main()
