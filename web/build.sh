#!/bin/sh
set -eu
code=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
work=${BENCH_WORK:-${BENCH_DATA:-"$code/../数据"}/运行}
mkdir -p "$work/交付/资源" "$work/交付/方法"
"$code/web/node_modules/.bin/esbuild" "$code/web/index.mjs" --bundle --minify --format=iife --target=safari16,chrome110 --outfile="$work/交付/资源/view.js"
cat "$code/web/node_modules/three/LICENSE" "$code/web/node_modules/lucide/LICENSE" > "$work/交付/方法/播放器开源许可.txt"
