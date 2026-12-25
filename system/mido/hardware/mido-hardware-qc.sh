#!/bin/sh
# Read-only Mido hardware qualification. No root or sysfs writes required.
set -eu
if ! tr '\000' '\n' < /proc/device-tree/compatible | grep -qx xiaomi,mido; then
    echo "Unsupported device" >&2
    exit 1
fi

read_field() {
    [ -r "$1" ] || return 0
    printf '%s=%s\n' "${1##*/}" "$(cat "$1" 2>/dev/null || printf unavailable)"
}

echo "=== BUILD / BOOT ==="
uname -r
read_field /opt/cheip-native-current/RELEASE
findmnt -no SOURCE /
pidof weston >/dev/null && echo "Weston running" || echo "No Weston"
echo "=== PROFILE REBOOT CHECK ==="
read_field /etc/cheip/mido-performance
for d in /sys/devices/system/cpu/cpufreq/policy[0-9]*; do
    [ -d "$d" ] || continue
    echo "${d##*/}"
    for f in scaling_governor scaling_min_freq scaling_max_freq cpuinfo_max_freq; do
        read_field "$d/$f"
    done
done
echo "=== LED / FLASH ==="
for d in /sys/class/leds/*; do
    [ -d "$d" ] || continue
    echo "${d##*/}"
done
echo "=== BATTERY / USB POWER (three samples, 5 seconds apart) ==="
for n in 1 2 3; do
    date -Iseconds
    for d in /sys/class/power_supply/qcom-battery /sys/class/power_supply/qcom-smbchg-usb; do
        [ -d "$d" ] || continue
        echo "${d##*/}"
        for f in status health online usb_type charge_type capacity temp voltage_now current_now input_current_limit constant_charge_current constant_charge_current_max; do
            read_field "$d/$f"
        done
    done
    [ "$n" = 3 ] || sleep 5
done
echo "=== CAMERA ==="
for d in /sys/class/video4linux/v4l-subdev*; do
    [ -r "$d/name" ] || continue
    case "$(cat "$d/name")" in
        *s5k3l8*)
            echo "${d##*/}: $(cat "$d/name")"
            if command -v v4l2-ctl >/dev/null 2>&1; then
                v4l2-ctl -d "/dev/${d##*/}" --list-ctrls || true
            fi
            ;;
    esac
done
echo "=== DONE: no device settings were changed ==="
