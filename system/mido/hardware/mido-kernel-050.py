#!/usr/bin/env python3
"""Prepare Mido-only experimental torch and charger error fixes for v7.1.3-r0."""
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
upstream = Path(__file__).with_name("0014-pmi8950-dual-color-torch.patch").resolve()

def replace(path, old, new):
    f = root / path
    text = f.read_text()
    if text.count(old) != 1:
        raise RuntimeError(f"Unexpected pinned source context: {path}")
    f.write_text(text.replace(old, new, 1))

# Reuse the GPL-2.0-only torch implementation. Do not import Vince board/config.
driver = "drivers/leds/leds-qcom-pmi8950-torch.c"
subprocess.run(["git", "apply", "--check", "--include=" + driver, str(upstream)], cwd=root, check=True)
subprocess.run(["git", "apply", "--include=" + driver, str(upstream)], cwd=root, check=True)
# Restrict the first Mido hardware experiment to 25 mA/channel, two levels.
# Keep the original identity checks, fault lockout, thermal/droop and shutdown.
replace(driver, "PMI8950_TORCH_VINCE_MAX_CURRENT_UA\t50000", "PMI8950_TORCH_VINCE_MAX_CURRENT_UA\t25000")
replace(driver, "PMI8950_TORCH_VINCE_MAX_CURRENT_CODE\t0x03", "PMI8950_TORCH_VINCE_MAX_CURRENT_CODE\t0x01")
replace(driver, "PMI8950_TORCH_MAX_BRIGHTNESS\t\t4", "PMI8950_TORCH_MAX_BRIGHTNESS\t\t2")
replace(driver, "cdev->name = \"white:torch\";", "cdev->name = \"white:torch\"; /* Mido candidate: 25 mA/channel. */")
# Preserve attribution; avoid pretending that the Mido limit was validated on hardware.
replace("drivers/leds/Kconfig", "config LEDS_QNAP_MCU\n", """config LEDS_QCOM_PMI8950_TORCH
	tristate "Qualcomm PMI8950 continuous torch (experimental Mido)"
	depends on LEDS_CLASS_MULTICOLOR && OF && SPMI
	help
	  Continuous torch only. No photo flash or hardware strobe.

config LEDS_QNAP_MCU
""")
replace("drivers/leds/Makefile", "obj-$(CONFIG_LEDS_QNAP_MCU)", "obj-$(CONFIG_LEDS_QCOM_PMI8950_TORCH) += leds-qcom-pmi8950-torch.o\nobj-$(CONFIG_LEDS_QNAP_MCU)")
# The legacy block is on USID 3, not the charger USID 2. Common node stays disabled.
replace("arch/arm64/boot/dts/qcom/pmi8950.dtsi", "\t\tpmi8950_wled: leds@d800 {", """		pmi8950_flash_led: led-controller@d300 {
			compatible = "qcom,pmi8950-flash-led";
			reg = <0xd300>;
			status = "disabled";
		};

		pmi8950_wled: leds@d800 {""")
replace("arch/arm64/boot/dts/qcom/msm8953-xiaomi-mido.dts", "&pmi8950_pwm {", """/* Hardware-test candidate only; low continuous-torch cap. */
&pmi8950_flash_led {
	qcom,torch-max-microamp = <25000>;
	status = "okay";
};

&pmi8950_pwm {""")
# Charging: propagate failures instead of reporting IRQ_NONE (zero = success).
# Log the actual read error rather than an uninitialized stack variable.
charger = "drivers/power/supply/qcom-smbchg.c"
replace(charger, """dev_err(chip->dev, "Failed to set high current mode: %pe\\n",
			ERR_PTR(ret));
		return IRQ_NONE;""", """dev_err(chip->dev, "Failed to set high current mode: %pe\\n",
			ERR_PTR(ret));
		return ret;""")
replace(charger, """int ilim;
	int ret;

	dev_dbg(chip->dev, "AICL done");""", """int ilim;

	dev_dbg(chip->dev, "AICL done");""")
replace(charger, """dev_warn(chip->dev, "Failed to read AICL result: %pe\\n",
			 ERR_PTR(ret));""", """dev_warn(chip->dev, "Failed to read AICL result: %pe\\n",
			 ERR_PTR(ilim));""")
replace(charger, 'dev_dbg(chip->dev, "AICL result: %uuA", ilim);', 'dev_info_ratelimited(chip->dev, "AICL result: %u uA\\n", ilim);')
# Do not alter battery DTS limits, APSD/AICL configuration, or thermal policy.
assert "constant-charge-current-max-microamp = <1000000>;" in (root / "arch/arm64/boot/dts/qcom/msm8953-xiaomi-mido.dts").read_text()
print("Mido torch and charger reliability candidate prepared; NOT hardware qualified.")
