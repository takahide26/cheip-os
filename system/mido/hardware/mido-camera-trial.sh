#!/bin/sh
# Run as root on Mido only. A camera trial never replaces OS packages.
set -eu
unit=cheip-camera-050-rollback
drop=/run/systemd/system/cheip-native.service.d/99-camera-050-trial.conf
target=/opt/cheip-camera-050
[ "$(id -u)" = 0 ] || { echo "Run with sudo"; exit 1; }
tr '\000' '\n' < /proc/device-tree/compatible | grep -qx xiaomi,mido
if [ "${1:-}" = rollback ]; then
    rm -f "$drop"
    systemctl daemon-reload
    systemctl restart cheip-native.service
    systemctl stop "$unit.timer" 2>/dev/null || true
    echo "CAMERA ROLLBACK PASS (original libraries)"
    exit 0
fi
[ "$#" = 2 ] || { echo "Usage: $0 archive.tar.gz SHA256 | rollback"; exit 1; }
archive=$1
hash=$2
printf '%s\n' "$hash" | grep -Eq '^[0-9a-fA-F]{64}$'
[ "$(findmnt -no SOURCE /)" = /dev/mmcblk0p24 ] || { echo "Unexpected root"; exit 1; }
[ ! -e "$drop" ] && [ ! -e "$target" ] && [ ! -L "$target" ] || { echo "Existing camera trial or prefix: stop and inspect"; exit 1; }
systemctl is-active --quiet cheip-native.service
! pidof weston >/dev/null
stage=$(mktemp -d /opt/.cheip-camera-050.XXXXXX)
trap 'rm -rf "$stage"' EXIT
cp "$archive" "$stage/bundle.tar.gz"
printf '%s  %s\n' "$(printf '%s' "$hash" | tr A-F a-f)" "$stage/bundle.tar.gz" | sha256sum -c -
python3 - "$stage" <<'PY'
import pathlib
import sys
import tarfile

stage = pathlib.Path(sys.argv[1])
with tarfile.open(stage / "bundle.tar.gz", "r:gz") as t:
    members = t.getmembers()
    if not members or any(not pathlib.PurePosixPath(m.name).parts or
        pathlib.PurePosixPath(m.name).parts[0] != "cheip-camera-050" or
        not (m.isfile() or m.isdir() or m.issym() or m.islnk()) for m in members):
        raise SystemExit("Unexpected archive layout")
    t.extractall(stage, filter="data")
PY
candidate="$stage/cheip-camera-050"
test -x "$candidate/bin/cam"
test -s "$candidate/lib/gstreamer-1.0/libgstlibcamera.so"
test -s "$candidate/lib/libcamera/ipa/ipa_softisp.so.sign"
mv "$candidate" "$target"
# The library has its own compiled-in /opt prefix, so inspect it there.
if ! env LD_LIBRARY_PATH="$target/lib:/opt/cheip-native-current/lib" \
  GST_PLUGIN_PATH_1_0="$target/lib/gstreamer-1.0" \
  GST_PLUGIN_SYSTEM_PATH_1_0=/usr/lib/gstreamer-1.0 \
  GST_PLUGIN_SCANNER=/usr/libexec/gstreamer-1.0/gst-plugin-scanner \
  GST_REGISTRY="$stage/registry.bin" gst-inspect-1.0 libcamerasrc > "$stage/inspect.txt" 2>&1 ||
  ! grep -F "$target/lib/gstreamer-1.0/libgstlibcamera.so" "$stage/inspect.txt"; then
    cat "$stage/inspect.txt"
    rm -rf "$target"
    echo "Camera dependency gate failed; original unchanged" >&2
    exit 1
fi
# Arm rollback before creating a transient systemd override; never write /etc.
systemd-run --unit="$unit" --on-active=20min /bin/sh -c \
  'rm -f /run/systemd/system/cheip-native.service.d/99-camera-050-trial.conf; systemctl daemon-reload; systemctl restart cheip-native.service'
mkdir -p "$(dirname "$drop")"
cat > "$drop" <<'EOF'
[Service]
Environment=LD_LIBRARY_PATH=/opt/cheip-camera-050/lib:/opt/cheip-native-current/lib
Environment=GST_PLUGIN_PATH_1_0=/opt/cheip-camera-050/lib/gstreamer-1.0
Environment=GST_PLUGIN_SYSTEM_PATH_1_0=/usr/lib/gstreamer-1.0
Environment=GST_REGISTRY=/run/cheip-native/gst-camera-050.bin
EOF
systemctl daemon-reload
if ! systemctl restart cheip-native.service; then
    rm -f "$drop"
    systemctl daemon-reload
    systemctl restart cheip-native.service
    exit 1
fi
echo "CAMERA TRIAL STARTED: 20-minute automatic rollback or reboot."
echo "Check preview, still, video and exposure; no OTA was installed."
