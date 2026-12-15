#!/bin/sh
# Host-side, read-only checks. No flashing or device writes.
set -eu
command -v fastboot >/dev/null
product=$(fastboot getvar product 2>&1)
printf '%s\n' "$product"
printf '%s\n' "$product" | grep -Eq 'product: mido([[:space:]]|$)' || { echo 'Not mido; abort'; exit 1; }
info=$(fastboot oem device-info 2>&1)
printf '%s\n' "$info"
printf '%s\n' "$info" | grep -Eq 'Device unlocked: true' || { echo 'Unlock not confirmed; abort'; exit 1; }
echo 'Read-only bootloader preflight passed. No permission to flash implied.'
