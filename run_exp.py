#!/usr/bin/env python3
"""Stage 3: one single-flow experiment (h1 -> h3) with sampling and a summary row."""
import argparse
import csv
import datetime
import json
import os
import re
import statistics
import time

from mininet.log import setLogLevel
from topo import setup_network

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('CN_RESULTS', os.path.join(HERE, 'results'))
RAW = os.path.join(OUT, 'raw')
SUMMARY = os.path.join(OUT, 'summary.csv')
DST = '10.0.3.10'
FIELDS = ['date', 'kernel', 'algo', 'rtt_ms', 'loss_pct', 'buf_x_bdp', 'run',
          'duration_s', 'throughput_mbps', 'utilization', 'retransmits',
          'base_rtt_ms', 'mean_rtt_ms', 'queue_delay_ms', 'samples']


def measure_base_rtt(h1):
    """Median ping RTT on the idle network (first reply dropped: ARP)."""
    out = h1.cmd('ping -c 11 -i 0.2 %s' % DST)
    vals = [float(x) for x in re.findall(r'time=([\d.]+) ms', out)][1:]
    return statistics.median(vals) if vals else float('nan')


def mean_sampled_rtt(path):
    vals = []
    with open(path) as f:
        for row in csv.DictReader(f):
            if row['rtt_ms']:
                vals.append(float(row['rtt_ms']))
    return (statistics.mean(vals) if vals else float('nan')), len(vals)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--algo', required=True, choices=['reno', 'cubic', 'bbr'])
    p.add_argument('--rtt', type=float, default=50)
    p.add_argument('--loss', type=float, default=0)
    p.add_argument('--buf', type=float, default=1.0)
    p.add_argument('--run', type=int, default=1)
    p.add_argument('--duration', type=int, default=60)
    a = p.parse_args()

    setLogLevel('warning')
    os.makedirs(RAW, exist_ok=True)
    tag = 'single_%s_rtt%g_loss%g_buf%g_run%d' % (
        a.algo, a.rtt, a.loss, a.buf, a.run)
    samp_csv = os.path.join(RAW, tag + '_cwnd.csv')
    json_path = os.path.join(RAW, tag + '_iperf.json')

    net, hosts, routers, limit = setup_network(a.rtt, a.loss, a.buf)
    h1, h2, h3, h4 = hosts
    try:
        h3.cmd('iperf3 -s -D')
        time.sleep(1)
        base = measure_base_rtt(h1)

        sampler = h1.popen(['python3', os.path.join(HERE, 'sampler.py'),
                            '--dst', DST, '--out', samp_csv,
                            '--duration', str(a.duration + 2)])
        time.sleep(0.5)
        h1.cmd('iperf3 -c %s -t %d -C %s -J > %s'
               % (DST, a.duration, a.algo, json_path))
        sampler.wait()
    finally:
        h3.cmd('pkill iperf3')
        net.stop()

    with open(json_path) as f:
        data = json.load(f)
    if 'end' not in data:
        print('iperf3 failed:', data.get('error', 'unknown error'))
        return
    tput = data['end']['sum_received']['bits_per_second'] / 1e6
    retr = data['end']['sum_sent'].get('retransmits', 0)
    mean_rtt, n = mean_sampled_rtt(samp_csv)

    row = {
        'date': datetime.datetime.now().isoformat(timespec='seconds'),
        'kernel': os.uname().release,
        'algo': a.algo, 'rtt_ms': a.rtt, 'loss_pct': a.loss,
        'buf_x_bdp': a.buf, 'run': a.run, 'duration_s': a.duration,
        'throughput_mbps': round(tput, 3),
        'utilization': round(tput / 10.0, 3),
        'retransmits': retr,
        'base_rtt_ms': round(base, 2),
        'mean_rtt_ms': round(mean_rtt, 2),
        'queue_delay_ms': round(mean_rtt - base, 2),
        'samples': n,
    }
    new_file = not os.path.exists(SUMMARY)
    with open(SUMMARY, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        w.writerow(row)

    print('\n=== %s ===' % tag)
    for k in FIELDS[7:]:
        print('%-16s %s' % (k, row[k]))


if __name__ == '__main__':
    main()
