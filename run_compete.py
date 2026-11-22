#!/usr/bin/env python3
"""Stage 6: two competing flows (h1->h3 uses algo A, h2->h4 uses algo B)."""
import argparse
import csv
import datetime
import json
import os
import time

from mininet.log import setLogLevel
from topo import setup_network

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ['date', 'kernel', 'flow1', 'flow2', 'rtt_ms', 'loss_pct',
          'buf_x_bdp', 'run', 'duration_s', 'tput1_mbps', 'tput2_mbps',
          'total_mbps', 'share1', 'jain', 'retr1', 'retr2', 'extra_rtt_ms']


def jain(x1, x2):
    return (x1 + x2) ** 2 / (2.0 * (x1 ** 2 + x2 ** 2))


def read_flow(path):
    with open(path) as f:
        d = json.load(f)
    if 'end' not in d:
        return None
    return (d['end']['sum_received']['bits_per_second'] / 1e6,
            d['end']['sum_sent'].get('retransmits', 0))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--a', required=True, choices=['reno', 'cubic', 'bbr'])
    p.add_argument('--b', required=True, choices=['reno', 'cubic', 'bbr'])
    p.add_argument('--rtt', type=float, default=50)
    p.add_argument('--loss', type=float, default=0)
    p.add_argument('--buf', type=float, default=1.0)
    p.add_argument('--run', type=int, default=1)
    p.add_argument('--duration', type=int, default=60)
    p.add_argument('--results', default=os.path.join(HERE, 'results'))
    p.add_argument('--extra-rtt', type=float, default=0)
    a = p.parse_args()

    setLogLevel('warning')
    raw = os.path.join(a.results, 'raw')
    os.makedirs(raw, exist_ok=True)
    tag = 'compete_%s-vs-%s_rtt%g_loss%g_buf%g_x%g_run%d' % (
        a.a, a.b, a.rtt, a.loss, a.buf, a.extra_rtt, a.run)
    j1 = os.path.join(raw, tag + '_f1_iperf.json')
    j2 = os.path.join(raw, tag + '_f2_iperf.json')
    c1 = os.path.join(raw, tag + '_f1_cwnd.csv')
    c2 = os.path.join(raw, tag + '_f2_cwnd.csv')
    sampler = os.path.join(HERE, 'sampler.py')

    net, hosts, routers, limit = setup_network(a.rtt, a.loss, a.buf)
    h1, h2, h3, h4 = hosts
    if a.extra_rtt > 0:
        h2.cmd('tc qdisc add dev h2-eth0 root netem limit 100000 delay %gms' % a.extra_rtt)
    try:
        h3.cmd('iperf3 -s -D')
        h4.cmd('iperf3 -s -D')
        time.sleep(1)
        s1 = h1.popen(['python3', sampler, '--dst', '10.0.3.10',
                       '--out', c1, '--duration', str(a.duration + 2)])
        s2 = h2.popen(['python3', sampler, '--dst', '10.0.3.20',
                       '--out', c2, '--duration', str(a.duration + 2)])
        time.sleep(0.5)
        p1 = h1.popen(['iperf3', '-c', '10.0.3.10', '-t', str(a.duration),
                       '-C', a.a, '-J', '--logfile', j1])
        p2 = h2.popen(['iperf3', '-c', '10.0.3.20', '-t', str(a.duration),
                       '-C', a.b, '-J', '--logfile', j2])
        for proc in (p1, p2, s1, s2):
            proc.wait()
    finally:
        h3.cmd('pkill iperf3')
        net.stop()

    r1 = read_flow(j1)
    r2 = read_flow(j2)
    if r1 is None or r2 is None:
        print('iperf3 failed - check', j1, 'and', j2)
        return
    x1, retr1 = r1
    x2, retr2 = r2
    row = {
        'date': datetime.datetime.now().isoformat(timespec='seconds'),
        'kernel': os.uname().release,
        'flow1': a.a, 'flow2': a.b, 'rtt_ms': a.rtt, 'loss_pct': a.loss,
        'buf_x_bdp': a.buf, 'run': a.run, 'duration_s': a.duration,
        'tput1_mbps': round(x1, 3), 'tput2_mbps': round(x2, 3),
        'total_mbps': round(x1 + x2, 3),
        'share1': round(x1 / (x1 + x2), 3),
        'jain': round(jain(x1, x2), 4), 'retr1': retr1, 'retr2': retr2,
        'extra_rtt_ms': a.extra_rtt,
    }
    csv_path = os.path.join(a.results, 'compete.csv')
    new = not os.path.exists(csv_path)
    with open(csv_path, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)

    print('\n=== %s ===' % tag)
    for k in FIELDS[9:]:
        print('%-12s %s' % (k, row[k]))


if __name__ == '__main__':
    main()
