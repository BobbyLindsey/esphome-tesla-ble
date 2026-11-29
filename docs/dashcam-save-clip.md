# Save dashcam clip

`packages/client.yml` now exposes **Save dashcam clip** as an ESPHome button.
With the native API connected to Home Assistant, press that button using the
Home Assistant `button.press` action. This queues a save request; a button press
is not proof that footage was saved. Check the ESPHome log for the vehicle's
acknowledgement/errors and inspect the vehicle's saved clips to confirm.

For a custom configuration, add this optional entity to your existing vehicle:

```yaml
tesla_ble_vehicle:
  id: tesla_ble_vehicle_id
  # Keep your existing ble_client_id, vin and sensor configuration.
  dashcam_save_clip:
    id: btn_dashcam_save_clip
    name: Save dashcam clip
```

ESPHome automations can call `button.press: btn_dashcam_save_clip`. Existing
C++ automations can also use `sendCarServerVehicleActionMessage` with
`BLE_CarServer_VehicleAction::SAVE_DASHCAM_CLIP` and parameter `0`.

The request saves the recent dashcam footage on the vehicle's storage, not on
ESPHome or Home Assistant. It does not download video. The car needs compatible
firmware, recording enabled, usable dashcam storage, an authorized BLE key, and
to be in BLE range. The existing queue can wake the vehicle, establish the
Infotainment session and retry failed/timed-out commands. This may delay the
save and may result in repeated requests if acknowledgements are lost. No new
periodic polling or automatic save trigger is added. Vehicle testing is required
before relying on this to preserve footage.

## Protocol compatibility

The current `PedroKTFC/tesla-ble` generated nanopb declarations do **not** contain
a dashcam action. The published Tesla vehicle-command schema does not declare
it either. Do not use nonexistent `CarServer_DashcamSaveAction` or
`CarServer_VehicleAction_dashcam_save_tag` symbols.

The extension is independently documented by
[Teslemetry/tesla-protocol](https://github.com/Teslemetry/tesla-protocol), package
version **6.3.2**: `CarServer.Action.vehicleAction` is field 2, and
`VehicleAction.dashcamSaveClipAction` is field 47 with an empty
`DashcamSaveClipAction` message. Its serialized action is `12 03 fa 02 00`.
[Teslemetry's BLE implementation](https://github.com/Teslemetry/python-tesla-fleet-api/blob/e055bc91318854e229b83e97833e1ee8566bf3e3/tesla_fleet_api/tesla/vehicle/commands.py)
uses this action. This is an extended protocol command, not a guarantee of
support on every Tesla firmware version.

`dashcam.h` encodes only this missing oneof using nanopb primitives. It does not
modify or replace the dependency's generated declarations. `actions.cpp` wraps
that payload with the dependency's real `buildUniversalMessageWithPayload`
Infotainment encryption/signature API and the same two-byte big-endian BLE
length prefix used by `buildCarServerActionPayload`. The normal action table,
priority queue, session invalidation, timeout and response handling are reused.
There is no honk, Sentry toggle, cloud request, or other fallback command.

## Tests (no vehicle needed)

Use Python 3.12 or newer. In a virtual environment:

```sh
pip install -r requirements.txt -r tests/requirements.txt
git clone https://github.com/PedroKTFC/tesla-ble.git ../tesla-ble
git -C ../tesla-ble checkout 969f05f9dfdd5bfb9f3da5ad6b9f5c2265be133b
git clone --branch 0.4.9.1 https://github.com/nanopb/nanopb.git ../nanopb
TESLA_BLE_DIR=../tesla-ble NANOPB_DIR=../nanopb python -m pytest tests/test_dashcam.py
esphome compile tests/dashcam-save-clip.yaml
```

The native C++ encoder is compared against the independent Python protocol
implementation and tested with undersized buffers. The codegen test validates
the real YAML package/schema and verifies a registered button bound to the
vehicle. The ESP32 compile fixture uses dummy identifiers and local components;
**never flash it**. No test pairs with or sends commands to a vehicle.
