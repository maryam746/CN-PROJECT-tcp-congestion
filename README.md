# TCP Congestion Control Lab: Reno, CUBIC and BBR

CS3001 Computer Networks, Fall 2026, Project 10 (FAST-NUCES Karachi).
Authors: Maryam Saleem (24K-0779), Aiman Misbah (24K-0842).

We compare TCP Reno, CUBIC and BBR over a controlled 10 Mbps bottleneck
built with Mininet and Linux tc, and measure throughput, congestion window,
RTT, queueing delay, retransmissions, utilization and fairness.

## 1. Topology

    h1 10.0.1.10 --+                              +-- h3 10.0.3.10
                   s1 -- r1 ===10 Mbps=== r2 -- s2
    h2 10.0.1.20 --+                              +-- h4 10.0.3.20

- Subnets: 10.0.1.0/24 (h1, h2), 10.0.2.0/30 (r1-r2 link), 10.0.3.0/24 (h3, h4).
- Static routes on r1 and r2; hosts use r1 (10.0.1.1) and r2 (10.0.3.1) as gateways.
- The r1-r2 link is the bottleneck: rate, delay, loss and buffer are set by tc.

## 2. Files

- topo.py: builds the network (setup_network(rtt, loss, buf)).
- bottleneck.py: tc netem (delay, loss) and tbf (10 Mbps, buffer size).
- sampler.py: samples ss -tin every 50 ms into a CSV.
- run_exp.py: one single-flow experiment (h1 to h3), one summary row.
- sweep.py: all single-flow conditions, 3 algorithms, 3 repeats.
- run_compete.py, compete_all.py: two competing flows and Jain's index.
- capture_demo.py: one flow captured with tcpdump on h1-eth0.
- tables.py: mean and standard deviation tables from the CSV files.
- plot_sweeps.py, plot_cwnd.py, plot_compete.py: figures.
- results/: summary.csv, compete.csv, raw/, tables/, figures/. pcaps/: captures.

## 3. Setup (Ubuntu 22.04, WSL2 or VM)

    sudo apt update
    sudo apt install -y mininet openvswitch-switch iperf3 tcpdump tshark \
      wireshark traceroute iproute2 ethtool net-tools git \
      python3 python3-matplotlib
    sudo service openvswitch-switch start
    sudo modprobe tcp_bbr
    sysctl net.ipv4.tcp_available_congestion_control

The last command must list reno cubic bbr. Repeat the service and modprobe
commands after every restart. Plots need only matplotlib (pandas is not used).

## 4. Run the experiments (always from the project folder)

    sudo mn -c
    sudo python3 topo.py                 # topology check, ping, traceroute
    sudo python3 sweep.py                # 63 single-flow runs, about 70 min
    sudo python3 compete_all.py          # 15 two-flow runs, about 17 min
    sudo python3 capture_demo.py --algo cubic --loss 2 --duration 15
    editcap -F pcapng pcaps/FILE.pcap pcaps/FILE.pcapng
    sudo chown -R $USER:$USER results pcaps

sweep.py and compete_all.py resume if stopped: run the same command again.
Plug in the laptop and disable sleep during runs.

## 5. Tables and figures

    python3 tables.py
    python3 plot_sweeps.py
    python3 plot_cwnd.py 0 && python3 plot_cwnd.py 2
    python3 plot_compete.py

Outputs go to results/tables and results/figures. To keep a second machine's
data separate, add --results results_vm to sweep.py and compete_all.py, and
run the other scripts with CN_RESULTS=results_vm.

## 6. Fixed settings

- Bottleneck: tbf 10 Mbit; buffer = 0.5, 1 or 2 x BDP (BDP = 10 Mbps x RTT).
- RTT 20, 50 or 100 ms: RTT/2 of netem delay on each direction of r1-r2.
- Loss 0, 2 or 5 percent on the data direction only.
- TSO, GSO and GRO are turned off on every interface.
- Baseline: 50 ms, 0 percent loss, 1 x BDP. Sweeps change one factor at a time.
- Every flow runs 60 s with iperf3 -C reno, cubic or bbr; 3 repeats each.
- Measured baseline RTT is about 53 ms when set to 50 ms; queueing delay is
  the mean sampled RTT minus the base RTT measured before each run.
- Utilization is goodput divided by 10 Mbps, so it cannot reach 1.0.

## 7. Notes

- Mininet hosts share the host kernel, so results depend on its kernel.
  Every results row stores uname -r. Sweep: 6.18.54.1-microsoft-standard-WSL2;
  two-flow runs: 6.18.58.1-microsoft-standard-WSL2 (WSL updated in between).
- Do not mix results from different kernels in one graph or table.
- netem loss is random, not caused by congestion, so it favours BBR.
- BBR is the kernel's built-in tcp_bbr module.

## 8. Packet capture

pcaps/capture_cubic_rtt50_loss2_buf1.pcapng shows the SYN and SYN-ACK
handshakes, data, duplicate ACKs, retransmissions and FIN packets. In
Wireshark use the filters tcp.flags.syn==1, tcp.analysis.duplicate_ack,
tcp.analysis.retransmission and tcp.flags.fin==1.
