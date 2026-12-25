# Mido hardware development (0.6.50 candidate)

Do not publish an OTA or replace the existing boot image based on this experiment.

## Camera
The running libcamera 0.8.0 logs no S5K3L8 sensor helper and uses generic soft ISP
tuning. Mainline s5k2xx passes analogue gain directly to sensor register 0x0204;
the measured control range is 32..512. The same sensor's vendor driver
[documents 64 units as 1x and divides by two before writing that register](https://github.com/OnePlusOSS/android_kernel_oneplus_mt6893/blob/48f1797695e24d46986a7c87dd91dd21cbf8c342/drivers/misc/mediatek/imgsensor/src/common/v1/s5k3l8_mipi_raw/s5k3l8mipiraw_Sensor.c).
The experimental helper therefore converts code / 32, with a round-trip test
for every code in the observed range. No invented black level, exposure delay,
or colour tuning. This is a gain-model correction, not proof that brightness
is fixed. Test preview, photo and video in steady indoor light and daylight.

The Ubuntu qualification workflow compiled the helper and passed the gain-model
unit test. The separate ARM64 musl workflow builds an isolated prefix
`/opt/cheip-camera-050`, with its own libcamera, SoftISP IPA, signatures, and
GStreamer plugin. Verify its artifact and dependencies on the phone before
using it; never overwrite distro libraries or the shell. Actual exposure and
camera quality remain unverified.

## Flashlight
Xiaomi's [stock Mido kernel](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/mido-m-oss/arch/arm/boot/dts/qcom/msm8953-mtp.dtsi)
uses qcom,qpnp-flash-led. The current mainline driver accepts newer 3-/4-channel
subtypes, not a verified PMI8950 implementation. Do not simply enable the
newer driver or write PMIC registers; a real port with fault, current, thermal
and droop protections is needed. Notification LED is separate and stays intact. The [stock legacy driver](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/mido-m-oss/drivers/leds/leds-qpnp-flash.c) explicitly supports flash peripheral subtypes 0x01/0x02, distinct from the mainline driver's 0x03/0x04/0x07.

## Charging
Current DTS caps battery charge current at 1 A; the observed USB input limit is
950 mA (DCP). Leave automatic input current limiting active. Do not raise
battery limits based on the charger's advertised wattage. Verify stock Mido
battery profile, battery condition and thermal controls before any increase.
The [stock QRD device tree](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/mido-m-oss/arch/arm/boot/dts/qcom/msm8953-qrd.dtsi) references several different 4100 mAh battery profiles. Some explicitly specify 2 A, but not all do; this does not establish the installed battery's identity or the safe current limit for the present mainline driver. No charging-current changes in this candidate.

`mido-hardware-qc.sh` collects the saved CPU profile and actual policy caps,
LED names, three charging samples and camera controls in one read-only report.

## Release gates
- Camera preview/photo/video brightness and auto-exposure in varied light.
- Performance profile persists after reboot.
- Native boot, charging wake, indicator LED, Wi-Fi, OTG, browser regressions.
- No kernel flash prior to temporary boot and verified recovery path.
