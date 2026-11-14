#!/usr/bin/env python3
"""Stage 6: all competition runs. Safe to re-run (resumes)."""
import argparse
import csv
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
# (flow1 algo, flow2 algo, buffer in x BDP); RTT 50 ms and 0 % loss
COMBOS = [('cubic', 'cubic', 1.0), ('cubic', 'bbr', 1.0),
          ('reno', 'cubic', 1.0), ('cubic', 'bbr', 0.5),
          ('cubic', 'bbr', 2.0)]


def load_done(path):
    done = set()
    if os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                done.add((r['flow1'], r['flow2'], float(r['buf_x_bdp']),
                          int(r['run']), int(r['duration_s'])))
    return done


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--duration', type=int, default=60)
    p.add_argument('--runs', type=int, default=3)
    p.add_argument('--results', default=os.path.join(HERE, 'results'))
    p.add_argument('--list', action='store_true')
    a = p.parse_args()

    csv_path = os.path.join(a.results, 'compete.csv')
    done = load_done(csv_path)
    todo = []
    for run in range(1, a.runs + 1):
        for (f1, f2, buf) in COMBOS:
            key = (f1, f2, buf, run, a.duration)
            if key not in done:
                todo.append(key)

    print('%d runs to do, about %.0f minutes' %
          (len(todo), len(todo) * (a.duration + 8) / 60.0))
    if a.list:
        for t in todo:
            print('  %s vs %s buf=%g run=%d' % t[:4])
        return

    for i, (f1, f2, buf, run, dur) in enumerate(todo, 1):
        print('\n##### [%d/%d] %s vs %s buf=%g run=%d #####' %
              (i, len(todo), f1, f2, buf, run))
        sys.stdout.flush()
        subprocess.run(['mn', '-c'], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        cmd = [sys.executable, os.path.join(HERE, 'run_compete.py'),
               '--a', f1, '--b', f2, '--buf', str(buf), '--run', str(run),
               '--duration', str(dur), '--results', a.results]
        r = subprocess.run(cmd, cwd=HERE)
        if r.returncode != 0:
            print('!!! run failed (exit code %d)' % r.returncode)
        time.sleep(2)

    missing = [t for t in todo if t not in load_done(csv_path)]
    print('\nDone. Missing runs: %d' % len(missing))
    if missing:
        print('Re-run the same command to retry them.')


if __name__ == '__main__':
    main()
