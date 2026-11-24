# VM Cross-Check: TCP Congestion Control Lab (Mininet VM, kernel 5.4)

CS3001 Computer Networks, Fall 2026, Project 10.
Author of this file: Aiman Misbah (24K-0842).
Original implementation and main dataset: Maryam Saleem (24K-0779). See README.md.

This file documents the cross-check of the project on a second machine
(Mininet VM, Linux 5.4) and the Reno and BBR packet captures. Maryam's .py
files were run unchanged. Only the paths and environment differ.

## 1. Summary

- Kernel: 5.4.0-42-generic (uname -r), Mininet VM on VirtualBox.
- BBR: loads with sudo modprobe tcp_bbr. sysctl net.ipv4.tcp_available_congestion_control
  lists: reno cubic bbr.
- Tasks: A (VM setup and tests), B (architecture diagram and addressing plan),
  C (VM cross-check runs) and D (Reno and BBR captures with Wireshark analysis)
  are finished.
- Notes:
  - Each condition was run once (n = 1), so the sd columns in results_vm/tables
    are 0.0. This is a single-run cross-check. The main 3-run dataset is in results/.
  - sudo chown -R was not needed: the project folder is a VirtualBox shared
    folder where every file already shows as owned by the VM user.
  - Results are kept in results_vm/ only and are never mixed with results/,
    because the kernels differ.

## 2. Environment

| Item | Value |
|---|---|
| Machine | Mininet VM (VirtualBox), project folder shared with Windows |
| Kernel | 5.4.0-42-generic |
| Mininet | 2.3.0 |
| Python | 3.8.5 (all project .py files parse and run on it) |
| matplotlib | 3.1.2 |
| TShark (VM) | 3.2.3 |
| Wireshark (Windows) | 4.6.9 |

Maryam's machine: WSL2 Ubuntu 22.04, kernel 6.18.x.

## 3. Shared folder

D:\cn_proj on Windows is mounted in the VM at /mnt/cn_proj, so files made in
the VM are visible in Windows immediately.

    sudo mkdir -p /mnt/cn_proj
    sudo mount -t vboxsf -o uid=$(id -u),gid=$(id -g) cn_proj /mnt/cn_proj
    cd /mnt/cn_proj

Repeat the mount after every VM restart, together with:

    sudo service openvswitch-switch start
    sudo modprobe tcp_bbr

## 4. Checks and commands run

Environment and topology check:

    uname -r
    sudo modprobe tcp_bbr
    sysctl net.ipv4.tcp_available_congestion_control
    sudo mn -c
    sudo python3 topo.py

- pingall: 0% dropped (30/30 received; the count includes r1 and r2).
- traceroute h1 -> h3: 3 hops, 10.0.1.1, 10.0.2.2, 10.0.3.10 (hop 2 at about 51 ms,
  the 50 ms RTT netem delay).

Pipeline test (3 short runs, then deleted):

    sudo python3 sweep.py --duration 5 --max 3 --results results_vm_test

Cross-check runs (task C):

    sudo mn -c
    sudo python3 sweep.py --runs 1 --results results_vm
    sudo python3 compete_all.py --runs 1 --results results_vm
    CN_RESULTS=results_vm python3 tables.py

Both sweep.py and compete_all.py resume if stopped: run the same command again.

## 5. Cross-check results (results_vm/, n = 1)

Files: summary.csv (21 rows), compete.csv (5 rows), raw/, tables/.
Every row records kernel 5.4.0-42-generic.

Single flow, throughput in Mbps (50 ms RTT, 1 x BDP unless stated):

| Condition | Reno | CUBIC | BBR |
|---|---|---|---|
| 0% loss | 9.307 | 9.250 | 8.954 |
| 2% loss | 1.874 | 1.532 | 9.334 |
| 5% loss | 0.923 | 0.860 | 9.238 |

Two-flow competition (RTT 50 ms, 0% loss), Jain's index:

| Pair | Buffer | Jain |
|---|---|---|
| CUBIC vs BBR | 0.5 x BDP | 0.629 |
| CUBIC vs BBR | 1 x BDP | 0.709 |
| CUBIC vs BBR | 2 x BDP | 0.966 |
| CUBIC vs CUBIC | 1 x BDP | 0.995 |
| Reno vs CUBIC | 1 x BDP | 1.000 |

Comparison with Maryam's 3-run means (kernel 6.18):

- Same patterns: BBR keeps about 9.2 to 9.3 Mbps under 2% and 5% loss while Reno
  and CUBIC fall to about 1 to 1.9 Mbps; BBR keeps much lower queueing delay; with
  a small buffer BBR takes most of the link from CUBIC, and the split evens out
  at 2 x BDP.
- No-loss throughput differs by up to about 0.5 Mbps, and the Jain indexes differ
  by up to about 0.06.
- Kernel and single-run differences are expected, so only trends are compared.

## 6. Packet captures (2% loss, 50 ms RTT, 1 x BDP, 15 s)

Commands:

    sudo mn -c
    sudo python3 capture_demo.py --algo reno --loss 2 --duration 15
    sudo python3 capture_demo.py --algo bbr --loss 2 --duration 15
    editcap -F pcapng pcaps/capture_reno_rtt50_loss2_buf1.pcap pcaps/capture_reno_rtt50_loss2_buf1.pcapng
    editcap -F pcapng pcaps/capture_bbr_rtt50_loss2_buf1.pcap pcaps/capture_bbr_rtt50_loss2_buf1.pcapng

tcpdump records on h1-eth0 (port 5201), and editcap only converts the format.
The CUBIC capture is Maryam's, recorded on her kernel 6.18.

Wireshark filters used: tcp.flags.syn==1, tcp.analysis.duplicate_ack,
tcp.analysis.retransmission, tcp.flags.fin==1.
Screenshots are in docs/screenshots/ (reno_* and bbr_*), each showing the
"Displayed" count.

| | Reno (yours) | BBR (yours) | CUBIC (Maryam's) |
|---|---|---|---|
| Kernel | 5.4.0-42 | 5.4.0-42 | 6.18 |
| Total packets | 3,545 | 21,120 | 2,838 |
| SYN (tcp.flags.syn==1) | 4 | 4 | 4 |
| Duplicate ACKs | 368 (10.4%) | 6,113 (28.9%) | 222 (7.8%) |
| Retransmissions | 52 (1.47%) | 374 (1.77%) | 45 (1.59%) |
| FIN (tcp.flags.fin==1) | 3 | 2 | 2 |
| iperf3 retransmits (cross-check) | 51 | 374 | not available |

Percentages are shares of all captured packets, including returning ACKs.

All three captures use the same conditions and contain two TCP connections to
port 5201 (the iperf3 control and data connections), so each shows 4 SYN packets
(2 SYNs and 2 SYN-ACKs).

Reno and CUBIC look alike: both are loss-based, so both cut their window after
loss, and both show roughly 8 to 10% duplicate ACKs and 45 to 52 retransmissions.
BBR is the outlier, with 28.9% duplicate ACKs and 374 retransmissions. Its
retransmission share is similar to the others', so it is not losing a larger
fraction of its packets. It is sending about six to seven times as many, because
it does not treat random loss as congestion and keeps its window full. That
likely explains the extra duplicate ACKs, since many packets follow each lost
segment, but the mechanism was not verified packet by packet. The FIN counts
depend on where each capture stopped, not on the algorithm.

Each capture is a single run. The CUBIC capture was recorded on a different
kernel (6.18) from Reno and BBR (5.4), so a small part of any difference may come
from the kernel.

Counts were taken with Wireshark 4.6.9 on the saved .pcapng files. TShark 3.2.3
in the Mininet VM classified duplicate ACKs and retransmissions differently for
the same files, so it was not used. Wireshark's retransmission counts agree with
iperf3's kernel counters (BBR 374 vs 374, Reno 52 vs 51).

## 7. Notes and limits

- Fixed settings (README.md section 6) were not changed.
- Do not mix results_vm/ with results/ in one graph or table (different kernels).
- The pcaps/ folder holds captures from both kernels; see the note in section 6.
- Single runs only (n = 1) for results_vm/ and for each capture.

## 8. Files added by this cross-check

- results_vm/: summary.csv, compete.csv, raw/, tables/
- pcaps/: capture_reno_rtt50_loss2_buf1.pcap and .pcapng,
  capture_bbr_rtt50_loss2_buf1.pcap and .pcapng
- docs/: topology.drawio, architecture_diagram.png, screenshots/
- README_VM.md (this file)
