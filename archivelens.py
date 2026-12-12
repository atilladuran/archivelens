#!/usr/bin/env python3
"""Metadata-only archive capacity analysis for Linux."""
import argparse
import collections
import csv
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time

VERSION = '1.0.0'
DATE = re.compile(r'(?<!\d)((?:19|20)\d{2})[-_.]?(0[1-9]|1[0-2])(?:[-_.]?(?:0[1-9]|[12]\d|3[01]))?(?:[-_.]?(?:[01]\d|2[0-3]))?(?!\d)')

def month(parts):
    for i, part in enumerate(parts):
        if re.fullmatch(r'(?:19|20)\d{2}', part) and i+1 < len(parts) and re.fullmatch(r'0?[1-9]|1[0-2]', parts[i+1]):
            return f'{part}-{int(parts[i+1]):02d}'
        match = DATE.search(part)
        if match:
            return '-'.join(match.groups())
    return None

def choose():
    print('Available filesystems:')
    subprocess.run(['df', '-hT'], check=False)
    while True:
        root = Path(input('Archive directory (e.g. /mnt/archive): ').strip()).expanduser()
        if root.is_dir():
            break
        print('[WARN] Directory not found.')
    print('Directory preview (up to 30 immediate entries):')
    with os.scandir(root) as entries:
        for i, entry in enumerate(entries):
            if i >= 30:
                break
            print('  ' + repr(entry.name))
    if input('Scan this directory? [y/N]: ').lower() != 'y':
        raise SystemExit(0)
    return root

def scan(root, depth, cross):
    device = root.stat().st_dev
    rows = collections.defaultdict(lambda: [0, 0, 0])
    stats = collections.Counter(files=0, errors=0, skipped=0, hardlinks=0, mtime=0)
    links = set()
    stack = [(root, ())]
    start = last = time.monotonic()
    while stack:
        path, parts = stack.pop()
        try:
            with os.scandir(path) as entries:
                for entry in entries:
                    try:
                        s = entry.stat(follow_symlinks=False)
                        if not cross and s.st_dev != device:
                            stats['skipped'] += 1
                            continue
                        rel = parts + (entry.name,)
                        if stat.S_ISDIR(s.st_mode):
                            stack.append((entry.path, rel))
                            continue
                        if not stat.S_ISREG(s.st_mode):
                            continue
                        if s.st_nlink > 1:
                            key = (s.st_dev, s.st_ino)
                            if key in links:
                                stats['hardlinks'] += 1
                                continue
                            links.add(key)
                        source = '/'.join(parts[:depth]) or '[ROOT]'
                        date = month(rel)
                        if not date:
                            date = dt.datetime.fromtimestamp(s.st_mtime).strftime('%Y-%m')
                            stats['mtime'] += 1
                        row = rows[source, date]
                        row[0] += s.st_blocks * 512
                        row[1] += s.st_size
                        row[2] += 1
                        stats['files'] += 1
                    except (OSError, ValueError, OverflowError):
                        stats['errors'] += 1
                    now = time.monotonic()
                    if now-last >= 5:
                        print(f'[SCAN] {stats["files"]:,} files | {now-start:.0f}s', file=sys.stderr)
                        last = now
        except OSError:
            stats['errors'] += 1
    return rows, dict(stats), round(time.monotonic()-start, 2)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path', nargs='?', type=Path)
    p.add_argument('--group-depth', type=int, default=1, help='Number of parent directory levels used as source')
    p.add_argument('--cross-filesystems', action='store_true')
    p.add_argument('--output-dir', type=Path, help='Existing report destination; default: private temporary directory')
    p.add_argument('--version', action='version', version=VERSION)
    a = p.parse_args()
    if a.group_depth < 1:
        p.error('group depth must be positive')
    if not a.path and not sys.stdin.isatty():
        p.error('path required in non-interactive mode')
    root = (a.path or choose()).resolve()
    if not root.is_dir():
        p.error('path must be a directory')
    if a.output_dir and not a.output_dir.is_dir():
        p.error('output directory must exist')
    print(f'ArchiveLens v{VERSION} | Metadata-only scan | {root}')
    rows, stats, elapsed = scan(root, a.group_depth, a.cross_filesystems)
    disk = shutil.disk_usage(root)
    records = [dict(source=k[0], month=k[1], allocated_bytes=v[0], logical_bytes=v[1], files=v[2]) for k,v in sorted(rows.items())]
    sources = collections.Counter(); months = collections.Counter(); counts = collections.Counter()
    for r in records:
        sources[r['source']] += r['allocated_bytes']; months[r['month']] += r['allocated_bytes']; counts[r['source']] += r['files']
    total = sum(sources.values())
    gib = lambda n: f'{n/1024**3:,.3f}'
    lines = ['='*76, ' ARCHIVELENS | STORAGE ANALYSIS REPORT', '='*76, f'Path: {root}', f'Allocated: {gib(total)} GiB | Logical: {gib(sum(r["logical_bytes"] for r in records))} GiB', f'Filesystem capacity: {gib(disk.total)} GiB | Available: {gib(disk.free)} GiB', f'Elapsed: {elapsed}s | Counters: {stats}', '', 'SOURCE RANKING (allocated GiB / files / share)']
    for source,b in sources.most_common():
        lines.append(f'{source!r}: {gib(b)} | {counts[source]:,} | {100*b/total if total else 0:.2f}%')
    lines += ['', 'MONTHLY TOTALS (allocated GiB)'] + [f'{m}: {gib(b)}' for m,b in sorted(months.items())]
    lines += ['', 'SOURCE / MONTH (allocated GiB)'] + [f'{r["source"]!r} / {r["month"]}: {gib(r["allocated_bytes"])}' for r in records]
    lines += ['', 'Dates are inferred from paths, then local mtime. Directory metadata excluded.', 'Hard links counted once; shared extents may be counted more than once.']
    if stats['errors']:
        lines.append('[WARN] Partial scan: access or metadata errors occurred.')
    report = '\n'.join(lines)+'\n'
    out = Path(tempfile.mkdtemp(prefix='archivelens-', dir=a.output_dir))
    (out/'report.txt').write_text(report, encoding='utf-8')
    (out/'report.json').write_text(json.dumps(dict(path=str(root), elapsed_seconds=elapsed, counters=stats, filesystem=dict(total=disk.total, used=disk.used, free=disk.free), records=records), indent=2), encoding='utf-8')
    with (out/'report.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['source','month','allocated_bytes','logical_bytes','files']); writer.writeheader(); writer.writerows(records)
    print(report); print(f'[OK] Reports: {out}')
    return 2 if stats['errors'] else 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('\n[WARN] Scan cancelled; no complete report generated.', file=sys.stderr); sys.exit(130)
    except (OSError, EOFError) as exc:
        print(f'[ERROR] {exc}', file=sys.stderr); sys.exit(1)
