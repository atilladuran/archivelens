# ArchiveLens

Vendor-neutral Linux archive and disk usage analyzer. Designed for log archives and storage diagnostics without reading file contents.

## Requirements
Linux, Bash, Python 3. Optional: `nice`, `ionice`. No third-party Python packages.

## Usage
```bash
git clone https://github.com/atilladuran/archivelens.git
cd archivelens
chmod +x archivelens.sh
./archivelens.sh
./archivelens.sh /mnt/archive
./archivelens.sh /mnt/archive --group-depth 2 --output-dir /tmp
./archivelens.sh --help
```
Interactive mode lists filesystems and previews the selected directory. Group depth controls source grouping by parent directories. Reports are written to a unique private directory in TXT, CSV and JSON formats. No archive files are modified.

## Methodology
Allocated bytes use `st_blocks * 512`; logical bytes use `st_size`. Dates are inferred from relative paths (year/month or compact/separated dates), falling back to local modification time. Symlinks are ignored, hard links counted once, and different device IDs skipped by default. Same-device bind mounts are not detected by this boundary check. Shared extents, compression and filesystem metadata can make totals differ from `df`. Hard-linked files are attributed to the first encountered source. Monthly totals describe retained files, not historical ingestion rates. Scan results are not atomic; active archives may change during scanning. Reports can contain sensitive path names; review before sharing.

Exit codes: 0 complete, 1 operational error, 2 partial scan or invalid arguments, 130 cancelled. Low scheduling priority is best effort and does not guarantee zero production impact.

## Status
Version 1.0.0. Production validation pending. No license selected yet.
