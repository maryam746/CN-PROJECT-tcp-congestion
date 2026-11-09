#!/usr/bin/env python3
"""Stage 5: unattended one-factor-at-a-time sweep. Safe to re-run (resumes)."""
import argparse
import csv
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ALGOS = ['reno', 'cubic', 'bbr']


def conditions():
    """(rtt_ms, loss_pct, buf_x_bdp); baseline = 50 ms, 0 %, 1 x BDP."""
    conds = [(r, 0.0, 1.0) for r in (20.0, 50.0, 100.0)]   # RTT sweep
    conds += [(50.0, l, 1.0) for l in (2.0, 5.0)]          # loss sweep
    conds += [(50.0, 0.0, b) for b in (0.5, 2.0)]          # buffer sweep
    return conds


def load_done(path):
    done = set()
    if os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                done.add((r['algo'], float(r['rtt_ms']), float(r['loss_pct']),
                          float(r['buf_x_bdp']), int(r['run']),
                          int(r['duration_s'])))
    return done


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--duration', type=int, default=60)
    p.add_argument('--runs', type=int, default=3)
    p.add_argument('--results', default=os.path.join(HERE, 'results'))
    p.add_argument('--max', type=int, default=0, help='stop after N runs')
    p.add_argument('--list', action='store_true', help='only list the runs')
    a = p.parse_args()

    summary = os.path.join(a.results, 'summary.csv')
    done = load_done(summary)
    todo = []
    for run in range(1, a.runs + 1):
        for (rtt, loss, buf) in conditions():
            for algo in ALGOS:
                key = (algo, rtt, loss, buf, run, a.duration)
                if key not in done:
                    todo.append(key)
    if a.max:
        todo = todo[:a.max]

    print('%d runs to do, about %.0f minutes' %
          (len(todo), len(todo) * (a.duration + 6) / 60.0))
    if a.list:
        for t in todo:
            print('  %s rtt=%g loss=%g buf=%g run=%d' % t[:5])
        return

    env = os.environ.copy()
    env['CN_RESULTS'] = a.results
    for i, (algo, rtt, loss, buf, run, dur) in enumerate(todo, 1):
        print('\n##### [%d/%d] %s rtt=%g loss=%g buf=%g run=%d #####' %
              (i, len(todo), algo, rtt, loss, buf, run))
        sys.stdout.flush()
        subprocess.run(['mn', '-c'], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        cmd = [sys.executable, os.path.join(HERE, 'run_exp.py'),
               '--algo', algo, '--rtt', str(rtt), '--loss', str(loss),
               '--buf', str(buf), '--run', str(run), '--duration', str(dur)]
        r = subprocess.run(cmd, cwd=HERE, env=env)
        if r.returncode != 0:
            print('!!! run failed (exit code %d)' % r.returncode)
        time.sleep(2)

    missing = [t for t in todo if t not in load_done(summary)]
    print('\nDone. Missing runs: %d' % len(missing))
    if missing:
        print('Re-run the same command to retry them.')


if __name__ == '__main__':
    main()
