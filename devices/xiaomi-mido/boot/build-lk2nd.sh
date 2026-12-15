#!/usr/bin/env bash
set -euo pipefail
# Linux host only. No phone access or flashing.
repo=https://github.com/msm8916-mainline/lk2nd.git
tag=22.0
out="$(realpath -m "${1:-./mido-lk2nd-output}")"
mkdir -p "$out"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
git clone --branch "$tag" --depth 1 "$repo" "$tmp/lk2nd"
cd "$tmp/lk2nd"
git rev-parse HEAD | tee "$out/source-commit.txt"
git rev-parse HEAD | grep -q '^215e45f' || { echo 'Unexpected upstream revision'; exit 1; }
git submodule update --init --recursive
git grep -il mido -- lk2nd/device | tee "$out/mido-device-files.txt"
test -s "$out/mido-device-files.txt"
make -j"$(nproc)" TOOLCHAIN_PREFIX=arm-none-eabi- lk2nd-msm8953
img=build-lk2nd-msm8953/lk2nd.img
test -s "$img"
test "$(stat -c %s "$img")" -le 67108864
cp "$img" "$out/lk2nd-msm8953.img"
(cd "$out"; sha256sum lk2nd-msm8953.img > SHA256SUMS)
echo 'Experimental build only. Not validated on Mido; do not flash.'
