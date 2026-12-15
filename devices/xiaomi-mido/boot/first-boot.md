# First boot preparation — experimental, not a release

CI evidence: lk2nd run 49536566178; kernel run 49538393131 (Linux 7.1.3, msm8953-xiaomi-mido.dtb compatible xiaomi,mido qcom,msm8953); console run 49543115463 (Nura pmaports e7cd2512e0039f544cfc2f2cec44ae22b2095fff). Console exported qcom-msm8953.img, lk2nd.img, vmlinuz, initramfs and dtbs. No artifacts retained for download. The packaged kernel and lk2nd versions must be verified independently; successful standalone compilation does not establish that these binaries were used in the rootfs.

## Before device testing
- Verify installed APK versions, exported Mido DTB, extlinux configuration and partition layout. Record hashes. Check whether lk2nd temporary boot is supported on this exact device and build; do not assume it is.
- Prefer a spare microSD with at least 8 GB capacity if supported by the boot chain. Writing an image erases the card; confirm target and owner authorization before writing. Do not target internal eMMC.
- Build a usable console image with owner-controlled login or SSH key; the CI-only image had a random discarded password and is not a usable owner test image.
- Obtain explicit permission before any image publication. Public fork Actions artifacts are not a private delivery mechanism.
- Preserve verified Android backups, obtain a compatible recovery/ROM and document restore route. No persistent flash until owner approves and recovery is ready.

## First boot QC (all pending)
- Bootloader UI or USB enumeration; return to original Android without persistent changes where supported.
- Kernel boot and USB networking/SSH; capture sanitized logs.
- Verify LCD, OTG HID mouse, touch, battery and charging, WiFi and DRM/Mesa separately.
- No Cheip UI integration until plain console boot is established. No hardware capability is marked working by CI alone.
