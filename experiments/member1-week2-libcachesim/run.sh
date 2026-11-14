#!/usr/bin/env bash
set -euo pipefail

inputs="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
output="$(mktemp -d "$inputs/results.XXXXXX")"
build="$(mktemp -d)"
echo "Results: $output"
echo "Build directory: $build"

(cd -- "$inputs" && sha256sum -c SHA256SUMS)
tar -xzf "$inputs/libcachesim-6bc49d9.tar.gz" -C "$build"
cmake -S "$build/libCacheSim" -B "$build/build" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DUSE_HUGEPAGE=OFF -DENABLE_TESTS=OFF -DSUPPORT_ZSTD_TRACE=OFF \
  2>&1 | tee "$output/configure.log"
cmake --build "$build/build" --target cachesim --parallel 2 \
  2>&1 | tee "$output/build.log"

cd -- "$output"
for ratio in 0.05 0.10 0.20; do
  # Two capacities select the multi-cache path, which counts all requests
  # at zero warmup even when multiple initial timestamps are zero.
  "$build/build/bin/cachesim" "$inputs/twitter52-first10000.oracleGeneral.bin" \
    oracleGeneral S3FIFO 100,500 --ignore-obj-size 1 --warmup-sec 0 \
    --num-thread 1 --eviction-params "fifo-size-ratio=$ratio" \
    2>&1 | tee "cachesim-$ratio.log"
done
python3 "$inputs/compare.py" "$inputs/python-results.csv" "$output"
