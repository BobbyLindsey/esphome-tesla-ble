"""Protocol oracle + native encoder + real ESPHome schema/codegen tests.

TESLA_BLE_DIR and NANOPB_DIR must point at checkouts of PedroKTFC/tesla-ble
and nanopb/nanopb (see docs/dashcam-save-clip.md).
"""
import os
from pathlib import Path
import subprocess
import sys

import pytest
from tesla_protocol.command import car_server_pb2 as car_server

ROOT = Path(__file__).resolve().parents[1]


def test_native_encoder_matches_protocol(tmp_path):
    source = tmp_path / "dashcam.cpp"
    source.write_text(r'''
#include <cassert>
#include <cstdio>
#include "dashcam.h"
int main() {
  pb_byte_t buffer[8];
  auto stream = pb_ostream_from_buffer(buffer, sizeof(buffer));
  assert(esphome::tesla_ble_vehicle::encode_dashcam_save_clip_action(&stream));
  assert(stream.bytes_written == 5);
  for (size_t i = 0; i < stream.bytes_written; ++i) std::printf("%02x", buffer[i]);
  for (size_t n = 0; n < 5; ++n) {
    auto small = pb_ostream_from_buffer(buffer, n);
    assert(!esphome::tesla_ble_vehicle::encode_dashcam_save_clip_action(&small));
  }
  return 0;
}
''')
    nanopb = Path(os.environ["NANOPB_DIR"])
    tesla_ble = Path(os.environ["TESLA_BLE_DIR"])
    objects = []
    for name in ("pb_common", "pb_encode"):
        obj = tmp_path / f"{name}.o"
        subprocess.run(["cc", "-c", str(nanopb / f"{name}.c"), "-I", str(nanopb), "-o", str(obj)], check=True)
        objects.append(str(obj))
    binary = tmp_path / "dashcam"
    subprocess.run(["c++", "-std=c++17", str(source), *objects,
                    "-I", str(nanopb), "-I", str(tesla_ble / "include"),
                    "-I", str(ROOT / "components/tesla_ble_vehicle"),
                    "-o", str(binary)], check=True)
    actual = bytes.fromhex(subprocess.check_output([str(binary)], text=True))
    expected = car_server.Action(vehicleAction=car_server.VehicleAction(
        dashcamSaveClipAction=car_server.DashcamSaveClipAction()))
    assert actual == expected.SerializeToString()
    decoded = car_server.Action.FromString(actual)
    assert decoded.WhichOneof("action_msg") == "vehicleAction"
    assert decoded.vehicleAction.WhichOneof("vehicle_action_msg") == "dashcamSaveClipAction"


def test_esphome_schema_and_codegen():
    subprocess.run([sys.executable, "-m", "esphome", "compile",
                    "tests/dashcam-save-clip.yaml", "--only-generate"], cwd=ROOT, check=True)
    generated = (ROOT / "tests/.esphome/build/dashcam-test/src/main.cpp").read_text()
    assert "tesla_ble_vehicle::DashcamSaveClipButton();" in generated
    assert "btn_dashcam_save_clip->set_parent(tesla_ble_vehicle_id)" in generated
    assert 'App.register_button(btn_dashcam_save_clip, "Save dashcam clip"' in generated
