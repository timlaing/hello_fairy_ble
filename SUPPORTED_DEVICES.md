# Supported devices

Hello Fairy makes Bluetooth LE LED string lights and curtains. This
integration drives them locally through Home Assistant's Bluetooth stack.

The protocol work started in [hello_fairy_ble](https://github.com/nzrutman/hello_fairy_ble)
by [@nzrutman](https://github.com/nzrutman); this fork continues it with the
`ha_hello_fairy_ble` domain.

## Requirements

- Home Assistant 2026.12 or newer
- The [Bluetooth integration](https://www.home-assistant.io/integrations/bluetooth/)
  and a Bluetooth adapter or an active ESPHome Bluetooth proxy in range of the lights
- The phone app must not hold the connection while Home Assistant talks to the device

## How devices are identified

- String lights and most curtains advertise a name starting with `Hello Fairy-`.
- Some curtains advertise no name at all: their service UUID embeds the
  Bluetooth address as `49535343-<mac>-9fafd205e455`. They only appear in the
  manual **Add integration** list, titled `Hello Fairy-XXXX` (the last four
  digits of the address).
- The integration reads the model, firmware, LED count, matrix size and DIY
  type from the device. The **Download diagnostics** output reports them as
  `device_profile`, which is the quickest way to tell what a device is.

Compatibility is decided by the reported profile, not by the brand printed on
the box: lights are sold under other brands (for example Minetom), and the
brand alone does not establish compatibility.

## String lights

| Device                                                       | Status    | Notes                                                                                |
| ------------------------------------------------------------ | --------- | ------------------------------------------------------------------------------------ |
| Hello Fairy BLE string lights (`Hello Fairy-*`)              | Supported | Power, brightness, colour, 14 named effects, preset number, speed and refresh status |
| Single-row strings reporting DIY type 1 (e.g. the 50-LED M4) | Supported | Everything above, plus custom string patterns and saved patterns                     |

## Curtains

Curtain picture uploads require a **400-LED, 20×20** curtain reporting **DIY
type 3**. Two curtain profiles have captured behaviour:

| Profile (model / firmware) | Status    | Notes                                                                                         |
| -------------------------- | --------- | --------------------------------------------------------------------------------------------- |
| `25025` / `4.6.0`          | Supported | Upstream profile; pictures, animations and standard controls                                  |
| `BSL78A` / `4.5.1`         | Supported | Captured controls: power, colour, picture, music, flip, remote, native text and static images |

Other Hello Fairy curtains still use the standard light controls, but
picture and native features fail closed when the profile is not one of the
captured ones.

## Feature availability

Feature availability depends on the model and firmware:

- Music response, countdowns and schedules are only exposed when the device
  reports support.
- Pixel readback is not supported: artwork cannot be read back from a device.
- A light that does not support picture uploads still works as a light.

## Not supported

- Devices that do not use the Hello Fairy BLE service
  (`49535343-fe7d-4ae5-8fa9-9fafd205e455`)
- Migrating entries from the original `hello_fairy_ble` component: change the
  domain and re-add the device
- Devices connected to the phone app at the same time

## Reporting a device

If your device is not listed, open a **Device support request** issue and
include the diagnostics output and what works and what does not. See
[CONTRIBUTING.md](CONTRIBUTING.md) for how to collect the data.
