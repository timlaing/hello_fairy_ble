# Hello Fairy Bluetooth Lights for Home Assistant

Control Hello Fairy string lights and curtains locally over Bluetooth. Use them like any Home Assistant light: turn them on or off, pick a color, dim them, or choose an animated effect. On supported models, **Hello Fairy Studio** also lets you paint patterns along a string or design pictures, animations, and playlists for one or more curtains.

![Hello Fairy string lights](string.jpg)

## Requirements and compatible devices

- **Home Assistant 2026.9.3 or newer**, with the [Bluetooth integration](https://www.home-assistant.io/integrations/bluetooth/) and a Bluetooth adapter or active ESPHome Bluetooth proxy within range of the lights.
- **String lights:** Models that advertise as `Hello Fairy-*` are discovered automatically. Single-row strings that report DIY type 1, such as the 50-LED M4, also support custom patterns. Some lights are sold under other brands, including Minetom; the brand name alone does not establish compatibility.
- **Curtains:** Studio artwork requires a 400-LED, 20×20 curtain that reports DIY type 3. Music response, countdowns, and schedules depend on the model and firmware. A light that does not support Studio uploads can still use the standard light controls.

## Installation

1. **Install from Marketplace:** Search for **Hello Fairy** in the Home Assistant Settings → Marketplace (formerly HACS) and select **Download**. If it is not listed, add `https://github.com/timlaing/hello_fairy_ble` as a custom repository of type **Integration**, then search again. **Or install manually:** Copy the [hello_fairy_ble folder](custom_components/hello_fairy_ble/) into `config/custom_components/`.
2. **Restart Home Assistant.**
3. Open **Settings → Devices & services** and configure the discovered light. If it is not shown, choose **Add integration → Hello Fairy Bluetooth Lights** and select your device. Some curtains advertise without a name and only appear in this manual list, as `Hello Fairy-XXXX` (the last four digits of the Bluetooth address).

## Usage

- **Everyday controls:** Open the light entity to change power, brightness, color, or effect. Choose from 14 named effects, such as **Fireworks** or **Candy Cane**, or use the separate **Preset** number to try other effects your device supports. The **Speed** slider adjusts animation speed from 0 to 100. Use **Refresh status** to request the device's current state after using its remote.
- **String patterns:** Open **Hello Fairy Studio** in the sidebar as an administrator, select a string, paint its bulbs, and choose **Send to lights**. Choose **Save as new** to make it a named light effect. To enter a pattern without painting, open **Configure → Add a pattern** on the integration entry and enter colors such as `red*5, white*5`. Saved effects can be selected on a dashboard or by name in a `light.turn_on` automation. See the [string pattern guide](docs/STUDIO_GUIDE.md#string-patterns) for motion, editing tools, and action examples.
- **Curtain designs:** In Studio, select your curtains from left to right. Paint or import a picture, add text, or create a two-picture animation. Save designs to the library to recall them with favorite buttons or play them in a playlist. The [Studio guide](docs/STUDIO_GUIDE.md) covers layouts, clocks, messages, automations, and backups.

## Troubleshooting

- **Light not found:** Power on the lights, close the phone app to release its connection, and check that the adapter or proxy is in range. Try **Add integration** for an unnamed curtain. If a proxy holds the connection after a Home Assistant restart, reload it under **Settings → Devices & services → ESPHome** or power-cycle the lights.
- **Strip flickers or the phone app cannot connect:** Under the device's **Configure → Bluetooth connection**, set **Idle Bluetooth disconnect delay** to 3–10 seconds. The default (`0`) keeps the connection open. A short delay also helps prevent a proxy from holding the connection across restarts.
- **Studio missing or an upload blocked:** Check that the integration loaded, sign in as an administrator, and refresh the browser. If Studio shows **Identifying device…**, bring the light into range and select **Read device type**. Check **Device status & last sent** for the reported model and layout. If an upload failed, check what the lights are showing before sending again; partial uploads are not retried automatically.
- **Need more detail?** Enable debug logging from the integration menu in **Settings → Devices & services**, reproduce the problem, then disable logging to download the log.

## Captured BSL78A curtain controls

The fork adds profile-scoped support for the captured `BSL78A` / firmware `4.5.1` two-curtain controller (400 LEDs, 20x20 per curtain). The exact device identity, command framing and vectors were revalidated from original vendor-app captures; the derived vectors are covered by the codec tests.

- Power, brightness, HSV and preset controls reuse the existing light entity but use the captured outgoing frame terminators for this profile. Legacy string-light and `25025` curtain framing is unchanged.
- Two switches expose image flip and the physical remote. Their state is read with the captured `E0/00` and `0F/00` queries; write echoes are also parsed, so `device_confirmed: true` reflects a device reply, not a guess.
- Actions `hello_fairy_ble.curtain_set_builtin_picture`, `hello_fairy_ble.curtain_set_music`, `hello_fairy_ble.curtain_sync_clock`, `hello_fairy_ble.curtain_configure_group` and `hello_fairy_ble.curtain_release_group` send the captured command bytes. Numeric picture fields (including speed at D8 offset 2) and clock offsets are not claimed to have verified visual meaning; physical acceptance is still required.
- Native text and custom static-image uploads remain out of scope for this increment; no placeholder entities or actions are added.

Original packet captures stay private and are not part of this repository. No capture or vendor code is required to run the integration.

## Native curtain text (V2)

The `hello_fairy_ble.native_text` action uploads short text through the controller's own DD/D3 text path. The captured sequence (DD setup, D3 configuration with acknowledgement, DD text, DD activation) is reproduced exactly; software bitmap text in Curtain Studio is a separate, unchanged feature and is never presented as native text.

- Text is limited to 1–15 ASCII printable characters because those are the glyphs and lengths present in the capture. Unsupported input is rejected before any write.
- `colour` must be one of the three captured D3 configurations: `[150,120,90]`, `[30,60,90]` or `[30,0,150]`.
- Only per-curtain native text is implemented. Native spanning text across grouped curtains has no captured evidence and is not claimed.
- Successful action completion means all four writes and the D3 acknowledgement completed; visible glyph output still requires V2 physical acceptance.

## Static curtain images (V3)

`hello_fairy_ble.static_image` uploads one static 20x20 image using the captured A6/D0/DA sequence: 13 packets of 30 pixel records plus one final packet of 10, addressing all 400 pixels exactly once. `hello_fairy_ble.static_group_image` splits a 40x20 canvas into two ordered 20x20 tiles and uploads them sequentially.

- Provide 400 (or 800 for the group) protocol colour bytes, or RGB triples that are converted to the controller's one-byte hue/white/off format.
- Optional rotation/flip corrections are applied once before column-major wire addressing.
- A 95-byte DA packet capacity check runs on the active HA proxy connection before any write; there is no small-packet fallback and no automatic replay of an uncertain transfer.
- Images are static only. No animation upload, frame sequencing, playlist, editor or URL fetching is added.

## Virtual curtain groups

Create a group with **Settings → Devices & services → Add Integration → Hello Fairy Bluetooth Lights → Add a curtain group (virtual device)**. Select the already-added curtains, then set their left-to-right order in the next step. **Reconfigure** the group entry later to change membership or ordering.

The group appears as its own device with a light entity and picture **direction**, **speed** and **brightness** number entities. Each change retransmits the complete captured D8 picture configuration to all members and reports partial failures rather than whole-group success. The native group command (`20`) is reapplied after setup/reload once the profile is verified.

The older `hello_fairy_ble.curtain_configure_group` service and per-device options flow remain for compatibility, but the virtual group entry is the preferred method.

## Acknowledgements

This integration was originally created by [@nzrutman](https://github.com/nzrutman) as
[hello_fairy_ble](https://github.com/nzrutman/hello_fairy_ble), including the Hello Fairy
protocol reverse-engineering and the Hello Fairy Studio panel. This fork continues that work;
documentation for the protocols and validation lives in [docs/](docs/).

## Contributing

[Issues and pull requests](https://github.com/timlaing/hello_fairy_ble) are welcome. For compatibility reports, include the model, firmware, LED count, Bluetooth adapter or proxy, and what you observed on the lights. See the [string protocol](docs/PROTOCOL_STRING.md), [curtain protocol](docs/PROTOCOL_CURTAIN.md), and [validation notes](docs/VALIDATION.md) for packet details, tests, and hardware reports.

## License

This project is provided as-is for personal use. Please respect the original device manufacturer's terms of service.
