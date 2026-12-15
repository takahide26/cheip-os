#!/usr/bin/env bash
set -euo pipefail
# Host-only audit, no device access. Accept an existing pmaports checkout.
root="$(realpath "${1:?Usage: audit-pmaports.sh /path/to/pmaports}")"
git -C "$root" rev-parse HEAD
mapfile -t packages < <(find "$root/device" -type f -path '*/device-qcom-msm8953/APKBUILD')
[[ ${#packages[@]} -eq 1 ]] || { echo "Generic device package missing or ambiguous"; exit 1; }
pkg="${packages[0]}"
echo "Device recipe: $pkg"
cat "$pkg"
find "$(dirname "$pkg")" -type f -name 'deviceinfo*' -print -exec cat {} \;
echo "Mido declarations:"
grep -RinE 'xiaomi[-_]mido|msm8953[-_]mido|(^|[^[:alnum:]])mido([^[:alnum:]]|$)' "$(dirname "$pkg")"
mapfile -t kernels < <(find "$root/device" -type f -path '*/linux*msm8953*/APKBUILD')
[[ ${#kernels[@]} -ge 1 ]] || { echo "No MSM8953 kernel recipe found"; exit 1; }
for k in "${kernels[@]}"; do
  echo "Kernel candidate: $k"
  cat "$k"
  find "$(dirname "$k")" -maxdepth 1 -type f -name '*config*' -print
done
echo "Source inspection complete; actual kernel DTB, panel and boot layout still require verification."
