# ArchiveLens

**English** | [Türkçe](README.tr.md)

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
Interactive mode lists filesystems and previews the selected directory. Group depth controls source grouping by parent directories. Reports are disabled by default. Explicit --output-dir enables private TXT, CSV and JSON exports. No archive files are modified.


## Architecture & workflow

```mermaid
flowchart LR
    A["CLI / Interactive"] --> B["Discovery &<br/>Low-priority launch"] --> C["Metadata scan &<br/>Deduplication"] --> D["Storage analytics<br/>Source / Month"] --> E["Reports<br/>TXT · CSV · JSON"]
    classDef input fill:#1e3a5f,stroke:#60a5fa,color:#fff;
    classDef engine fill:#134e4a,stroke:#2dd4bf,color:#fff;
    classDef output fill:#433878,stroke:#a78bfa,color:#fff;
    class A,B input;
    class C,D engine;
    class E output;
```

| Layer | Responsibility |
|---|---|
| Interface | Interactive selection or CLI arguments |
| Execution | Best-effort low CPU and I/O scheduling priority |
| Discovery | Filesystem listing and directory preview in interactive mode |
| Scanner | Read file metadata, skip symlinks, deduplicate hard links |
| Analytics | Source grouping, date inference and storage aggregation |
| Reporting | Terminal output and TXT, CSV, JSON exports |

The scanner does not read log payloads or modify archive files.

## Production safeguards

- Default scan budget: 300 seconds, 250,000 entries, 500 entries/second.
- Override with --max-duration, --max-entries and --max-rate.
- Linux address-space cap: 256 MiB; bounded directory queue, hard-link set and aggregation groups.
- Per-user nonblocking scan lock; no persistent application logs.
- Explicit exports are limited to ten entries in a private per-user report directory under the selected destination. Move old reports manually; no automatic deletion.
- Limit exhaustion returns exit 2 and marks results PARTIAL SCAN.
- Blocking filesystem calls (especially NFS) may exceed the cooperative deadline. Scheduling priority is best effort; use the Bash launcher.
- Limits apply per invocation/user, not across multiple users or hosts.

## Methodology
Allocated bytes use `st_blocks * 512`; logical bytes use `st_size`. Dates are inferred from relative paths (year/month or compact/separated dates), falling back to local modification time. Symlinks are ignored, hard links counted once, and different device IDs skipped by default. Same-device bind mounts are not detected by this boundary check. Shared extents, compression and filesystem metadata can make totals differ from `df`. Hard-linked files are attributed to the first encountered source. Monthly totals describe retained files, not historical ingestion rates. Scan results are not atomic; active archives may change during scanning. Reports can contain sensitive path names; review before sharing.

Exit codes: 0 complete, 1 operational error, 2 partial scan or invalid arguments, 130 cancelled. Low scheduling priority is best effort and does not guarantee zero production impact.

## Status
Version 1.1.0. Production validation pending. No license selected yet.

## Terminal preview

![Illustrative terminal output](docs/terminal-preview.svg)

*Illustrative output using synthetic data; not a captured execution. Some lines are abbreviated for readability.*
