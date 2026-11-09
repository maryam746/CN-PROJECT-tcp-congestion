#!/usr/bin/env python3
"""Stage 4: capture one TCP flow on h1 (sender side) with tcpdump."""
import argparse
import os
import time

from mininet.log import setLogLevel
from topo import setup_network

HERE = os.path.dirname(os.path.abspath(__file__))
PCAPS = os.path.join(HERE, 'pcaps')
DST = '10.0.3.10'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--algo', default='cubic', choices=['reno', 'cubic', 'bbr'])
    p.add_argument('--rtt', type=float, default=50)
    p.add_argument('--loss', type=float, default=2)
    p.add_argument('--buf', type=float, default=1.0)
    p.add_argument('--duration', type=int, default=15)
    a = p.parse_args()

    setLogLevel('warning')
    os.makedirs(PCAPS, exist_ok=True)
    tag = 'capture_%s_rtt%g_loss%g_buf%g' % (a.algo, a.rtt, a.loss, a.buf)
    pcap = os.path.join(PCAPS, tag + '.pcap')

    net, hosts, routers, limit = setup_network(a.rtt, a.loss, a.buf)
    h1, h2, h3, h4 = hosts
    out = ''
    try:
        h3.cmd('iperf3 -s -D')
        time.sleep(1)
        # Start the capture BEFORE the flow so the SYN handshake is included
        cap = h1.popen(['tcpdump', '-i', 'h1-eth0', '-s', '128', '-U',
                        '-Z', 'root', '-w', pcap, 'tcp', 'port', '5201'])
        time.sleep(1)
        out = h1.cmd('iperf3 -c %s -t %d -C %s' % (DST, a.duration, a.algo))
        time.sleep(1)
        h1.cmd('pkill -INT tcpdump')
        time.sleep(1)
        cap.wait()
    finally:
        h3.cmd('pkill iperf3')
        net.stop()

    print('\n'.join(out.strip().splitlines()[-5:]))
    print('\nSaved: %s' % pcap)


if __name__ == '__main__':
    main()
