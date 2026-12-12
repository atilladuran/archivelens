#!/usr/bin/env bash
set -euo pipefail
command -v python3 >/dev/null || { echo 'Python 3 is required.' >&2; exit 1; }
runner=()
command -v nice >/dev/null && runner+=(nice -n 19)
if command -v ionice >/dev/null && ionice -c3 true 2>/dev/null; then runner+=(ionice -c3); else echo '[WARN] Idle I/O priority unavailable.' >&2; fi
exec "${runner[@]}" python3 "$(dirname "$(realpath "$0")")/archivelens.py" "$@"
