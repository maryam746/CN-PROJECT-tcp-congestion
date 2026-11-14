#!/usr/bin/env python3
"""cwnd over time for one run of each algorithm."""
import csv
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get('CN_RESULTS', os.path.join(HERE, 'results'))
FIG = os.path.join(RES, 'figures')
ALGOS = ['reno', 'cubic', 'bbr']
COLORS = {'reno': '#4c72b0', 'cubic': '#dd8452', 'bbr': '#55a868'}


def load(algo, rtt, loss, buf, run):
    name = ('single_%s_rtt%g_loss%g_buf%g_run%d_cwnd.csv'
            % (algo, rtt, loss, buf, run))
    path = os.path.join(RES, 'raw', name)
    t, kb = [], []
    with open(path) as f:
        for r in csv.DictReader(f):
            if int(r['bytes_acked']) > 100000:
                t.append(float(r['t_s']))
                kb.append(int(r['cwnd_bytes']) / 1000.0)
    return t, kb


def main():
    loss = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    for ax, algo in zip(axes, ALGOS):
        t, kb = load(algo, 50, loss, 1.0, 1)
        ax.plot(t, kb, color=COLORS[algo], linewidth=1)
        ax.axhline(125, color='gray', linestyle='--', linewidth=0.8)
        ax.set_ylabel('%s cwnd (KB)' % algo)
        ax.grid(alpha=0.3)
    axes[0].set_title('cwnd over time (RTT 50 ms, loss %g%%, buffer 1x BDP)' % loss)
    axes[-1].set_xlabel('Time (s)')
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    out = os.path.join(FIG, 'fig_cwnd_loss%g.png' % loss)
    fig.savefig(out, dpi=150)
    print('Saved', out)


if __name__ == '__main__':
    main()
