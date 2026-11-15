#!/usr/bin/env python3
"""Real Reno cwnd vs simulated Reno/Tahoe cwnd."""
import csv
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, 'results')
FIG = os.path.join(RES, 'figures')


def load_real(loss):
    name = 'single_reno_rtt50_loss%g_buf1_run1_cwnd.csv' % loss
    t, kb = [], []
    with open(os.path.join(RES, 'raw', name)) as f:
        for r in csv.DictReader(f):
            if int(r['bytes_acked']) > 100000:
                t.append(float(r['t_s']))
                kb.append(int(r['cwnd_bytes']) / 1000.0)
    return t, kb


def load_sim(algo, loss):
    name = 'sim_%s_rtt50_loss%g_buf1.csv' % (algo, loss)
    t, kb = [], []
    with open(os.path.join(RES, 'sim', name)) as f:
        for r in csv.DictReader(f):
            t.append(float(r['t_s']))
            kb.append(float(r['cwnd_kb']))
    return t, kb


def stats(kb):
    return (sum(kb) / len(kb), min(kb), max(kb))


def main():
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    print('%-8s %-10s %8s %8s %8s' % ('loss', 'series', 'mean_KB', 'min_KB', 'max_KB'))
    for ax, loss in zip(axes, (0, 2)):
        rt, rk = load_real(loss)
        ax.plot(rt, rk, color='#4c72b0', linewidth=1, label='real Reno (Mininet)')
        for algo, col, ls in (('reno', '#dd8452', '-'), ('tahoe', '#55a868', '--')):
            st, sk = load_sim(algo, loss)
            ax.plot(st, sk, color=col, linestyle=ls, linewidth=1, label='simulated ' + algo)
            print('%-8s %-10s %8.1f %8.1f %8.1f' % ((loss, 'sim ' + algo) + stats(sk)))
        print('%-8s %-10s %8.1f %8.1f %8.1f' % ((loss, 'real reno') + stats(rk)))
        ax.axhline(125, color='gray', linestyle=':', linewidth=0.8)
        ax.set_ylabel('cwnd (KB)')
        ax.set_title('RTT 50 ms, loss %g%%, buffer 1x BDP' % loss)
        ax.set_xlim(0, 60)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    axes[-1].set_xlabel('Time (s)')
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    out = os.path.join(FIG, 'fig_sim_vs_real.png')
    fig.savefig(out, dpi=150)
    print('Saved', out)


if __name__ == '__main__':
    main()
