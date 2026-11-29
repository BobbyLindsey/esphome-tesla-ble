#pragma once

#include <pb_encode.h>
#include <car_server.pb.h>

namespace esphome {
namespace tesla_ble_vehicle {

// The TeslaBLE dependency does not yet declare this VehicleAction oneof member.
// Teslemetry/tesla-protocol 6.3.2: dashcamSaveClipAction = 47, empty message.
// See docs/dashcam-save-clip.md for the schema source and compatibility notes.
static constexpr uint32_t DASHCAM_SAVE_CLIP_TAG = 47;

inline bool encode_dashcam_save_clip_action(pb_ostream_t *stream) {
  pb_byte_t vehicle_action[8];
  auto vehicle_stream = pb_ostream_from_buffer(vehicle_action, sizeof(vehicle_action));
  // Empty submessage, not an omitted field: presence triggers the command.
  if (!pb_encode_tag(&vehicle_stream, PB_WT_STRING, DASHCAM_SAVE_CLIP_TAG) ||
      !pb_encode_varint(&vehicle_stream, 0))
    return false;
  return pb_encode_tag(stream, PB_WT_STRING, CarServer_Action_vehicleAction_tag) &&
         pb_encode_string(stream, vehicle_action, vehicle_stream.bytes_written);
}

}  // namespace tesla_ble_vehicle
}  // namespace esphome
