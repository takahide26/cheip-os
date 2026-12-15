# Mido boot chain bring-up

Unofficial personal port; no upstream PR or public release. Android baseline: MSM8953, aarch64, Tianma NT35596 FHD single DSI, FocalTech FT5435 (I2C 0x38), Adreno 506, DWC3/xHCI USB host. Wired mouse works in Android; touch is intermittent. No Linux hardware claim yet.

Owner verified fastboot product mido, unlocked and critical unlocked; USB and wireless ADB, Magisk root and SELinux enforcing. Twelve selected partition images matched device SHA256 (modemst1 and persist verified using second captures). Restore not tested; userdata and full eMMC are not backed up. Keep backups offline and private.

## Candidate sources
- https://github.com/msm8916-mainline/lk2nd (target lk2nd-msm8953; mido listed)
- https://gitlab.com/postmarketOS/pmaports (candidate qcom-msm8953; verify device selection and DTB at pinned revision)
- https://gitlab.com/postmarketOS/pmaports/-/merge_requests/1717 (historical Tianma panel support)

## Build gates
1. Select immutable upstream revisions; confirm Mido DTB and panel selection, kernel package and image layout.
2. Build plain console Nura with pmbootstrap, before Cheip integration. Verify USB gadget networking, SSH, display and USB host/HID separately. Keep Android boot and recovery backups; validate actual restore route before any persistent install. Never write aboot or other critical partitions for lk2nd.
3. Verify DRM/Mesa GPU, WiFi, charging and input. Then integrate Cheip packages and isolate OTA routing from official releases.

Boot partition is 64 MiB; recovery 64 MiB; current vendor is cust (832 MiB). These are observations, not instructions to flash. No storage writes authorized. No private data, firmware dumps, or keys in git.
