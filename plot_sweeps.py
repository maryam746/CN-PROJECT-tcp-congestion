#!/usr/bin/env python3
"""Figures from single_flow_summary.csv (grouped bars, mean +/- sd)."""
import csv
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get('CN_RESULTS', os.path.join(HERE, 'results'))
FIG = os.path.join(RES, 'figures')
ALGOS = ['reno', 'cubic', 'bbr']
COLORS = {'reno': '#4c72b0', 'cubic': '#dd8452', 'bbr': '#55a868'}


def load():
    path = os.path.join(RES, 'tables', 'single_flow_summary.csv')
    with open(path) as f:
        return [dict(r) for r in csv.DictReader(f)]


def pick(rows, algo, rtt, loss, buf):
    for r in rows:
        if (r['algo'] == algo and float(r['rtt_ms']) == rtt and
                float(r['loss_pct']) == loss and
                float(r['buf_x_bdp']) == buf):
            return r
    raise KeyError((algo, rtt, loss, buf))


def bars(ax, xlabels, conds, metric, ylabel, rows):
    width = 0.25
    for i, algo in enumerate(ALGOS):
        ys, es = [], []
        for (rtt, loss, buf) in conds:
            r = pick(rows, algo, rtt, loss, buf)
            ys.append(float(r[metric + '_mean']))
            es.append(float(r[metric + '_sd']))
        xs = [j + (i - 1) * width for j in range(len(conds))]
        ax.bar(xs, ys, width, yerr=es, capsize=3, label=algo,
               color=COLORS[algo])
    ax.set_xticks(range(len(conds)))
    ax.set_xticklabels(xlabels)
    ax.set_ylabel(ylabel)
    ax.grid(axis='y', alpha=0.3)


def figure(name, conds, xlabels, xtitle, metrics, rows):
    fig, axes = plt.subplots(1, len(metrics),
                             figsize=(5.2 * len(metrics), 4))
    if len(metrics) == 1:
        axes = [axes]
    for ax, (metric, ylabel) in zip(axes, metrics):
        bars(ax, xlabels, conds, metric, ylabel, rows)
        ax.set_xlabel(xtitle)
    axes[0].legend()
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    out = os.path.join(FIG, name)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print('Saved', out)


def main():
    rows = load()
    thr = ('throughput_mbps', 'Throughput (Mbps)')
    qd = ('queue_delay_ms', 'Queueing delay (ms)')
    rt = ('retransmits', 'Retransmissions per 60 s')
    figure('fig_rtt.png', [(20, 0, 1), (50, 0, 1), (100, 0, 1)],
           ['20', '50', '100'], 'RTT (ms)', [thr, qd], rows)
    figure('fig_loss.png', [(50, 0, 1), (50, 2, 1), (50, 5, 1)],
           ['0', '2', '5'], 'Packet loss (%)', [thr, rt], rows)
    figure('fig_buffer.png', [(50, 0, 0.5), (50, 0, 1), (50, 0, 2)],
           ['0.5', '1', '2'], 'Buffer (x BDP)', [thr, qd], rows)


if __name__ == '__main__':
    main()
