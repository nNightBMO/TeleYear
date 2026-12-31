#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

# Flet 0.28.3 requires libmpv.so.1, while newer Arch mpv provides libmpv.so.2.
if [ ! -e .flet-libs/libmpv.so.1 ] && [ ! -e /usr/lib/libmpv.so.1 ] && [ -e /usr/lib/libmpv.so.2 ]; then
  mkdir -p .flet-libs
  ln -sfn /usr/lib/libmpv.so.2 .flet-libs/libmpv.so.1
fi

export LD_LIBRARY_PATH="$PWD/.flet-libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export FLET_APP_STORAGE_DATA="${FLET_APP_STORAGE_DATA:-$PWD/.data}"
exec .venv/bin/python src/main.py "$@"
