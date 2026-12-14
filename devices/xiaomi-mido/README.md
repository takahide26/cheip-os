# Xiaomi Redmi Note 4X (mido) — unofficial personal port

Target: Snapdragon 625 / MSM8953, aarch64, 4 GB RAM, 64 GB storage. Not a flashable release.

## Bring-up gates

1. Verify fastboot product is mido and bootloader is unlocked; keep a verified off-device backup and Android recovery path.
2. Select a pinned Nura/pmaports revision and confirm qcom-msm8953 package, mido DTB, lk2nd target and boot image layout. Do not reuse another device's image.
3. Build plain Nura console image with pmbootstrap. Prefer nonpersistent testing where supported; confirm exact partition layout and obtain owner approval before any storage write.
4. Verify USB networking, SSH, display, touch, battery and charging, Wi-Fi and DRM/Mesa GPU. Record logs locally; redact serial numbers, MAC addresses and credentials before sharing.
5. Integrate Cheip using scripts/pmaports-cheip.sh from a committed checkout, then build and verify the lock screen. Record exact source revisions and checksums.
6. Test audio, modem, sensors, Bluetooth, camera, suspend and Waydroid separately. Update device.json only with observed results.

## Personal fork rules

Keep main unchanged. Work on mido-dev only. No upstream PRs or issues. No public release artifacts until explicitly requested. Preserve upstream license and credits. Never commit vendor dumps, personal logs or private signing keys. Disable official Cheip update routing before personal image deployment; use independent signing and repository configuration if personal OTA is enabled later (see docs/OTA.md). Do not enable upstream publishing workflows or reuse upstream secrets.

No fastboot flash/erase, dd, partition changes or bootloader writes without explicit owner approval. No hardware has been validated yet. The install field in device.json is provisional.
