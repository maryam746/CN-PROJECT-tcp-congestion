#!/usr/bin/env python3
import argparse
from mininet.net import Mininet
from mininet.node import Node, OVSBridge
from mininet.cli import CLI
from mininet.log import setLogLevel, info

from bottleneck import apply_bottleneck, show_bottleneck


class LinuxRouter(Node):
    """A node with IP forwarding switched on, so it behaves as a router."""

    def config(self, **params):
        super(LinuxRouter, self).config(**params)
        self.cmd('sysctl -w net.ipv4.ip_forward=1')

    def terminate(self):
        self.cmd('sysctl -w net.ipv4.ip_forward=0')
        super(LinuxRouter, self).terminate()


def build_network():
    net = Mininet(controller=None, switch=OVSBridge)

    s1 = net.addSwitch('s1')
    s2 = net.addSwitch('s2')

    r1 = net.addHost('r1', cls=LinuxRouter, ip=None)
    r2 = net.addHost('r2', cls=LinuxRouter, ip=None)

    h1 = net.addHost('h1', ip='10.0.1.10/24', defaultRoute='via 10.0.1.1')
    h2 = net.addHost('h2', ip='10.0.1.20/24', defaultRoute='via 10.0.1.1')
    h3 = net.addHost('h3', ip='10.0.3.10/24', defaultRoute='via 10.0.3.1')
    h4 = net.addHost('h4', ip='10.0.3.20/24', defaultRoute='via 10.0.3.1')

    # Subnet 1: h1, h2 -> s1 -> r1-eth0
    net.addLink(h1, s1)
    net.addLink(h2, s1)
    net.addLink(s1, r1, intfName2='r1-eth0', params2={'ip': '10.0.1.1/24'})

    # Router-to-router link: the bottleneck
    net.addLink(r1, r2,
                intfName1='r1-eth1', params1={'ip': '10.0.2.1/30'},
                intfName2='r2-eth0', params2={'ip': '10.0.2.2/30'})

    # Subnet 3: r2-eth1 -> s2 -> h3, h4
    net.addLink(s2, r2, intfName2='r2-eth1', params2={'ip': '10.0.3.1/24'})
    net.addLink(h3, s2)
    net.addLink(h4, s2)

    return net, (h1, h2, h3, h4), (r1, r2)


def setup_network(rtt_ms=50, loss_pct=0.0, buf_mult=1.0):
    """Build, start, route, and apply the bottleneck. Reused by run_exp.py."""
    net, hosts, routers = build_network()
    r1, r2 = routers
    net.start()

    # Static routes: each router learns the subnet on the far side
    r1.cmd('ip route add 10.0.3.0/24 via 10.0.2.2')
    r2.cmd('ip route add 10.0.1.0/24 via 10.0.2.1')

    # Normal-size packets: offloads off on every interface
    for node in list(hosts) + list(routers):
        for intf in node.intfNames():
            node.cmd('ethtool -K %s tso off gso off gro off' % intf)

    limit = apply_bottleneck(r1, r2, rtt_ms, loss_pct, buf_mult)
    return net, hosts, routers, limit


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtt', type=float, default=50,
                        help='total RTT in ms (20, 50, 100)')
    parser.add_argument('--loss', type=float, default=0,
                        help='data-direction loss in percent (0, 2, 5)')
    parser.add_argument('--buf', type=float, default=1.0,
                        help='buffer size in multiples of BDP (0.5, 1, 2)')
    args = parser.parse_args()

    setLogLevel('info')
    net, hosts, routers, limit = setup_network(args.rtt, args.loss, args.buf)
    h1 = hosts[0]
    r1, r2 = routers

    info('\n*** Settings: RTT=%g ms, loss=%g%%, buffer=%g x BDP = %d bytes\n'
         % (args.rtt, args.loss, args.buf, limit))
    info('*** r1 routing table\n' + r1.cmd('ip route'))
    info('*** r2 routing table\n' + r2.cmd('ip route'))
    info('*** tc on the bottleneck\n' + show_bottleneck(r1, r2))
    info('*** Ping test between all four hosts\n')
    net.ping(hosts=list(hosts))
    info('\n*** traceroute h1 -> h3\n')
    info(h1.cmd('traceroute -n 10.0.3.10'))

    CLI(net)
    net.stop()


if __name__ == '__main__':
    run()
