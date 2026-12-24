# Mido 0.6.48 preparation

Before publishing a bundle with cheip-web, update the existing device's root-owned
platform files from this reviewed commit. This is a one-time platform migration,
not an action performed automatically by the signed shell OTA.

| Source (system/mido/) | Destination | Mode |
|---|---|---|
| cheip-helper | /usr/libexec/cheip/cheip-helper | 0755 |
| mido-hw-permissions | /usr/libexec/cheip/mido-hw-permissions | 0755 |
| mido-wifi-control | /usr/libexec/cheip/mido-wifi-control | 0755 |
| 90-cheip-mido-wifi.conf | /etc/doas.d/90-cheip-mido-wifi.conf | 0600 |
| mido-dhcp-watch | /usr/local/bin/mido-dhcp-watch | 0755 |
| cheip-dhcp-watch.service | /etc/systemd/system/cheip-dhcp-watch.service | 0644 |

Install as root from a verified local checkout; preserve existing OTA public key,
update.json, existing doas rules, boot image and userdata. Reload systemd, enable
the DHCP watchdog. Network control deliberately disconnects SSH when switched off;
test with a working local mouse and a known recovery path. Wi-Fi off is a runtime
state; boot networking still starts on reboot. Switching to unfamiliar SSIDs is
not implemented here. No NetworkManager migration or broad doas access.

The native bundle now contains cheip-web, covered by the archive hash and file
checksums. Old helpers reject that extra member; upgrade the helper before OTA.
Older bundles remain accepted. Neither version number nor OTA manifest is changed
by this development batch.

Camera preview drops the first 350 ms and avoids redundant frame copies; it
does not change sensor AE tuning or fix all recording flicker. Camera/rotation,
browser wheel input, LED color mapping and timeout behavior require hardware QC.
Flashlight support still needs a correct device-specific driver and device tree.
