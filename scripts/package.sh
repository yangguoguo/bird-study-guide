#!/usr/bin/env bash
# 打包成可上传的 bird-study-guide.zip（根目录为 bird-study-guide/，只含文本与脚本）
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$root/bird-study-guide.zip}"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/bird-study-guide"
tar -C "$root" -cf - \
  --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' \
  --exclude='.bird-photo-cache' --exclude='dist' --exclude='dist-light' \
  --exclude='light' --exclude='light-cache' --exclude='.DS_Store' --exclude='*.zip' \
  . | tar -C "$stage/bird-study-guide" -xf -
rm -f "$out"
(cd "$stage" && zip -qrX "$out" bird-study-guide)
echo "$out"
du -h "$out" | cut -f1
