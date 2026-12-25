# Mido 0.6.49 candidate platform

Install the root-owned files from the verified candidate commit, after the 0.6.48 migration. Preserve existing keys and doas rules.

| Source (system/mido/) | Destination | Mode |
|---|---|---|
| mido-performance | /usr/libexec/cheip/mido-performance | 0755 |
| 91-cheip-mido-performance.conf | /etc/doas.d/91-cheip-mido-performance.conf | 0600 |
| mido-hw-permissions | /usr/libexec/cheip/mido-hw-permissions | 0755 |

Performance profiles use advertised stock CPU frequencies only, up to 2016000 kHz. Saver caps at an available step no higher than 1420800 kHz; Balanced uses schedutil and stock top; Performance uses the stock performance governor and may increase power/heat. GPU, boost, voltage, thermal and charging controls stay unchanged. The helper preflights all policies and restores prior settings on failure. Successful choices persist, default untouched until selected. Selecting Balanced exits Saver or Performance. UI reports the applied state from root-owned storage. Hardware QC required.

Camera: request +0.5 EV via libcamerasrc if the float property is exposed (rear Mido S5K3L8 only). This is an experimental metering adjustment for preview, stills and recording, not calibrated sensor gain; it may not help when the sensor is saturated. Retain 0.6.48 camera pipeline/resolution. Test bright and dim scenes, startup, saved images, video and flicker. Full SoftISP sensor helper/tuning still needs vendor gain mapping and measured calibration.

Charging: Mido's v7.1.3-r0 DTS specifies 1000000 uA battery charge max. SMBCHG reports 950000 uA USB AICL on the tested adapter. Do not write USB input current limit: the driver's manual high-current path overrides AICL. No charging limit or boot image change in this shell candidate. Compare known-good 5V/2A charger/cable and verified battery/stock configuration before proposing any kernel change.

Deferred: flashlight (missing QCOM flash kernel support/device-tree node), front camera (sensor identification/DT and driver), system suspend (wake-source qualification), redistributable fastboot and kernel OTA (independent recovery and signed image work). No unverified kernel/partition modifications in this candidate. 0.6.48 remains rollback baseline.
