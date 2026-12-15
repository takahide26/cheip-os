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
if ! grep -RinE 'xiaomi[-_]mido|msm8953[-_]mido|(^|[^[:alnum:]])mido([^[:alnum:]]|$)' "$(dirname "$pkg")"; then
  grep -F 'qcom/msm8953-*' "$(dirname "$pkg")/deviceinfo" || { echo "No MSM8953 DTB selector"; exit 1; }
  echo "Generic DTB selector found; Mido DTB presence remains UNVERIFIED until kernel source inspection."
fi
mapfile -t kernels < <(find "$root" -type f -path '*/linux-postmarketos-qcom-msm8953/APKBUILD')
[[ ${#kernels[@]} -ge 1 ]] || { echo "No MSM8953 kernel recipe found"; exit 1; }
for k in "${kernels[@]}"; do
  echo "Kernel candidate: $k"
  cat "$k"
  find "$(dirname "$k")" -maxdepth 1 -type f -name '*config*' -print
done
echo "Source inspection complete; actual kernel DTB, panel and boot layout still require verification."
