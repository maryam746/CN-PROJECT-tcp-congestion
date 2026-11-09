#!/usr/bin/env python3
"""Stage 2: 10 Mbps bottleneck between r1 and r2, using Linux tc."""

RATE_MBIT = 10
MTU = 1500


def bdp_bytes(rtt_ms, rate_mbit=RATE_MBIT):
    """Bandwidth-delay product in bytes = rate (bytes/s) x RTT (s)."""
    return int(rate_mbit * 1e6 / 8 * rtt_ms / 1000.0)


def shape_interface(node, intf, delay_ms, loss_pct, limit_bytes,
                    rate_mbit=RATE_MBIT):
    """netem (delay, loss) first, then tbf (rate + buffer) behind it."""
    node.cmd('tc qdisc del dev %s root 2>/dev/null' % intf)
    netem = ('tc qdisc add dev %s root handle 1: netem limit 100000 '
             'delay %gms' % (intf, delay_ms))
    if loss_pct > 0:
        netem += ' loss %g%%' % loss_pct
    tbf = ('tc qdisc add dev %s parent 1:1 handle 10: tbf '
           'rate %dmbit burst 32kbit limit %d'
           % (intf, rate_mbit, limit_bytes))
    for cmd in (netem, tbf):
        out = node.cmd(cmd)
        if out.strip():
            print('tc error on %s: %s' % (node.name, out.strip()))


def apply_bottleneck(r1, r2, rtt_ms, loss_pct, buf_mult):
    """Set RTT, loss and buffer (in multiples of BDP). Returns buffer bytes."""
    one_way = rtt_ms / 2.0
    limit = max(int(buf_mult * bdp_bytes(rtt_ms)), 2 * MTU)
    # r1-eth1 sends data toward r2: delay + loss + rate + buffer
    shape_interface(r1, 'r1-eth1', one_way, loss_pct, limit)
    # r2-eth0 sends ACKs back: delay + rate + buffer, no loss
    shape_interface(r2, 'r2-eth0', one_way, 0, limit)
    return limit


def show_bottleneck(r1, r2):
    return (r1.cmd('tc qdisc show dev r1-eth1') +
            r2.cmd('tc qdisc show dev r2-eth0'))
