# Mido hardware kernel candidate

Experimental, not an OTA or flashable boot image. Based on pinned
msm8953-mainline v7.1.3-r0 and the same Nura configuration.

- Torch: GPL-2.0-only continuous torch driver from Kostiantyn Andriiuk,
  [pinned Vince patch](https://github.com/kotXio/postmarketos-xiaomi-vince/blob/8632bfaa7f0dfdb35e720bb736beda19aafdfb46/patches/kernel/0014-pmi8950-dual-color-torch.patch).
  The original was tested at 50 mA/channel on Vince; Mido's experimental
  limit is reduced to 25 mA/channel. Only Mido enables the node. Identity,
  thermal derating, droop detection, fault lockout and shutdown sequencing
  remain. No photo strobe, no hardware test claim. First test at level 1,
  with a separately booted candidate kernel and matching modules. Never
  grant access to arbitrary PMIC or notification LED controls.
- Charger: fixes two actual error paths in qcom-smbchg and logs the
  automatic input-current-limit result. Retains 1 A battery limit, voltage,
  thermal protection and AICL; this is not an increased charging-rate patch.
  Test charger/cable with external meter; battery identity and safety data
  are still needed before any increased current can be considered.
- Output: Image.gz, Mido DTB(s), and modules for the candidate kernel.
  Not ready to flash: reuse verified boot image structure/initramfs, maintain
  recovery, and test via fastboot boot before replacing anything.

The camera candidate is a separate musl artifact and needs its own rollback
trial before promotion. No OTA manifest is changed by these builds.
