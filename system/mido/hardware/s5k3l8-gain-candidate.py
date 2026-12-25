#!/usr/bin/env python3
"""Prepare the pinned libcamera 0.8.0 S5K3L8 gain-model experiment."""
import pathlib
import subprocess
import sys

root = pathlib.Path(sys.argv[1]).resolve()
expected = "df8e348d64b4932a0676256ed24f0da3ee9438bc"
assert subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() == expected
helper = root / "src/ipa/libipa/camera_sensor_helper.cpp"
source = helper.read_text()
anchor = "class CameraSensorHelperVd55g1 : public CameraSensorHelper"
assert source.count(anchor) == 1 and 'REGISTER_CAMERA_SENSOR_HELPER("s5k3l8"' not in source
addition = """class CameraSensorHelperS5k3l8 : public CameraSensorHelper
{
public:
	CameraSensorHelperS5k3l8()
	{
		/* S5K3L8 register 0x0204: code 32 = 1x, code 512 = 16x.
		 * See OnePlusOSS/android_kernel_oneplus_mt6893
		 * 48f1797695e24d46986a7c87dd91dd21cbf8c342,
		 * s5k3l8mipiraw_Sensor.c (gain2reg / set_gain).
		 * Do not assume a black level without measurement.
		 */
		gain_ = AnalogueGainLinear{ 1, 0, 0, 32 };
	}
};
REGISTER_CAMERA_SENSOR_HELPER("s5k3l8", CameraSensorHelperS5k3l8)

"""
helper.write_text(source.replace(anchor, addition + anchor))
test_dir = root / "test/ipa/libipa"
meson = test_dir / "meson.build"
source = meson.read_text()
anchor = "libipa_test = ["
assert source.count(anchor) == 1
meson.write_text(source.replace(anchor, anchor + "\n    {'name': 's5k3l8_gain', 'sources': ['s5k3l8_gain.cpp']},"))
(test_dir / "s5k3l8_gain.cpp").write_text("""/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "camera_sensor_helper.h"
#include <cmath>
#include <cstdint>
#include "test.h"

using namespace libcamera;
using namespace ipa;

class S5k3l8GainTest : public Test
{
protected:
	int run()
	{
		auto helper = CameraSensorHelperFactoryBase::create("s5k3l8");
		if (!helper || helper->blackLevel().has_value())
			return TestFail;
		for (uint32_t code = 32; code <= 512; ++code) {
			const double gain = code / 32.0;
			if (std::abs(helper->gain(code) - gain) > 1e-9 ||
			    helper->gainCode(gain) != code)
				return TestFail;
		}
		return TestPass;
	}
};
TEST_REGISTER(S5k3l8GainTest)
""")
print("S5K3L8 gain-model candidate prepared; hardware QC still required.")
