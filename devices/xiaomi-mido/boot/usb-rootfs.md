# USB rootfs experiment

Owner confirmed the SanDisk Ultra 64 GB OTG drive can be erased. Android recognized it as sda, 60088320 KiB; internal eMMC is mmcblk0. Device names may change; never identify a write target by name alone. Recheck removable media by capacity, model and unplug/replug before any write.

The console CI image uses ext2 boot and ext4 root partitions. Android OTG detection does not prove lk2nd USB boot or Linux USB host support. Prefer temporary fastboot testing of the bootloader where supported. For USB rootfs, verify kernel DWC3, xHCI, USB storage, SCSI disk, PHY, role switching and ext4 dependencies in the actual installed kernel and initramfs. Verify root discovery by filesystem label/UUID and avoid assuming sda. A USB device/host role switch and cable change may be necessary; this path remains experimental. Wi-Fi or local console access must be established because USB SSH and a directly attached OTG drive cannot coexist on the single port.

The public fork must not publish images without explicit approval. Build usable images locally or in an authorized private delivery channel with owner-controlled SSH credentials. Previous CI images were discarded and had a random unknown login password. No eMMC writes authorized. Restore procedure remains untested.
