#!/usr/bin/env python3
"""Round-by-round Tahoe/Reno congestion window simulator."""
import argparse
import csv
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'results', 'sim')
RATE_MBPS = 10.0
PKT_WIRE = 1500
MSS = 1448


def simulate(algo, rtt_ms, loss, buf, duration, overhead, seed):
    """One step per RTT. Returns rows and a summary dict."""
    rng = random.Random(seed)
    rtt0 = (rtt_ms + overhead) / 1000.0
    pkt_time = PKT_WIRE * 8 / (RATE_MBPS * 1e6)
    bdp = rtt0 / pkt_time
    buf_pkts = buf * (rtt_ms / 1000.0) / pkt_time
    cap = bdp + buf_pkts
    cwnd, ssthresh, t = 10.0, 1e9, 0.0
    rows, delivered, losses = [], 0.0, 0
    while t < duration:
        rows.append((round(t, 3), round(cwnd, 2), round(cwnd * MSS / 1000.0, 1)))
        queue = min(max(cwnd - bdp, 0.0), buf_pkts)
        rtt = rtt0 + queue * pkt_time
        delivered += min(cwnd, rtt / pkt_time)
        lost = cwnd > cap or rng.random() < 1 - (1 - loss / 100.0) ** cwnd
        if lost:
            losses += 1
            ssthresh = max(cwnd / 2.0, 2.0)
            cwnd = 1.0 if algo == 'tahoe' else ssthresh
        elif cwnd < ssthresh:
            cwnd = min(cwnd * 2.0, ssthresh)
        else:
            cwnd += 1.0
        t += rtt
    gput = delivered * MSS * 8 / t / 1e6
    summary = {'throughput_mbps': round(gput, 3), 'loss_events': losses,
               'mean_cwnd_kb': round(sum(r[2] for r in rows) / len(rows), 1),
               'max_cwnd_kb': max(r[2] for r in rows),
               'min_cwnd_kb': min(r[2] for r in rows)}
    return rows, summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--algo', required=True, choices=['tahoe', 'reno'])
    p.add_argument('--rtt', type=float, default=50)
    p.add_argument('--loss', type=float, default=0)
    p.add_argument('--buf', type=float, default=1.0)
    p.add_argument('--duration', type=float, default=60)
    p.add_argument('--overhead', type=float, default=3.0)
    p.add_argument('--seed', type=int, default=1)
    a = p.parse_args()
    rows, s = simulate(a.algo, a.rtt, a.loss, a.buf, a.duration, a.overhead, a.seed)
    os.makedirs(OUT, exist_ok=True)
    name = 'sim_%s_rtt%g_loss%g_buf%g.csv' % (a.algo, a.rtt, a.loss, a.buf)
    path = os.path.join(OUT, name)
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['t_s', 'cwnd_pkts', 'cwnd_kb'])
        w.writerows(rows)
    print('Saved', path)
    for k, v in s.items():
        print('%-16s %s' % (k, v))


if __name__ == '__main__':
    main()
