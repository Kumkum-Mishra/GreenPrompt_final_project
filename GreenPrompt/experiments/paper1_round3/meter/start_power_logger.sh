#!/bin/zsh
# Records CPU package power every 500 ms for Step 0 and later experiments.
# Run in a separate Terminal window; it asks for your sudo password there.
# Stop with Ctrl-C once the experiment script prints "Done".
set -e
RUN=${1:-m0}
DIR="$(cd "$(dirname "$0")/.." && pwd)/runs/$RUN"
mkdir -p "$DIR"
OUT="$DIR/powermetrics.txt"
echo "Logging package power to $OUT"
sudo powermetrics -i 500 --samplers cpu_power -o "$OUT"
