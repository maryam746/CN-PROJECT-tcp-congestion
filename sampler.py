#!/usr/bin/env python3
"""Sample the TCP state of the iperf3 data connection every 50 ms (ss -tin)."""
import argparse
import csv
import re
import subprocess
import time

PATTERNS = {
    'cwnd': re.compile(r'\bcwnd:(\d+)'),
    'ssthresh': re.compile(r'\bssthresh:(\d+)'),
    'rtt': re.compile(r'\brtt:([\d.]+)/([\d.]+)'),
    'mss': re.compile(r'\bmss:(\d+)'),
    'retrans': re.compile(r'\bretrans:(\d+)/(\d+)'),
    'acked': re.compile(r'\bbytes_acked:(\d+)'),
}
HEADER = ['t_s', 'cwnd_pkts', 'mss', 'cwnd_bytes', 'ssthresh',
          'rtt_ms', 'rttvar_ms', 'retrans_total', 'bytes_acked']


def parse_line(line):
    """Turn one ss info line into a dict, or None if it has no cwnd."""
    m = {k: p.search(line) for k, p in PATTERNS.items()}
    if not m['cwnd']:
        return None
    mss = int(m['mss'].group(1)) if m['mss'] else 1448
    cwnd = int(m['cwnd'].group(1))
    return {
        'cwnd': cwnd,
        'mss': mss,
        'cwnd_bytes': cwnd * mss,
        'ssthresh': m['ssthresh'].group(1) if m['ssthresh'] else '',
        'rtt': m['rtt'].group(1) if m['rtt'] else '',
        'rttvar': m['rtt'].group(2) if m['rtt'] else '',
        'retrans': m['retrans'].group(2) if m['retrans'] else 0,
        'acked': int(m['acked'].group(1)) if m['acked'] else 0,
    }


def sample(dst):
    """Return the row for the connection that has moved the most data."""
    out = subprocess.run(['ss', '-tin', 'state', 'established', 'dst', dst],
                         capture_output=True, text=True).stdout
    best = None
    for line in out.splitlines():
        info = parse_line(line)
        if info and (best is None or info['acked'] > best['acked']):
            best = info
    return best


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--dst', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--duration', type=float, default=62)
    p.add_argument('--interval', type=float, default=0.05)
    a = p.parse_args()

    start = time.monotonic()
    next_t = start
    with open(a.out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        while time.monotonic() - start < a.duration:
            s = sample(a.dst)
            if s:
                w.writerow([round(time.monotonic() - start, 3), s['cwnd'],
                            s['mss'], s['cwnd_bytes'], s['ssthresh'],
                            s['rtt'], s['rttvar'], s['retrans'], s['acked']])
            next_t += a.interval
            time.sleep(max(0.0, next_t - time.monotonic()))


if __name__ == '__main__':
    main()
