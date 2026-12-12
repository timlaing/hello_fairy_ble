# Hello Fairy Bluetooth Lights for Home Assistant

[![Build Status](https://github.com/timlaing/hello_fairy_ble/actions/workflows/tests.yaml/badge.svg)](https://github.com/timlaing/hello_fairy_ble/actions/workflows/tests.yaml)
[![GitHub stars](https://img.shields.io/github/stars/timlaing/hello_fairy_ble.svg)](https://github.com/timlaing/hello_fairy_ble/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/timlaing/hello_fairy_ble.svg)](https://github.com/timlaing/hello_fairy_ble/issues)
[![GitHub license](https://img.shields.io/github/license/timlaing/hello_fairy_ble.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/timlaing/hello_fairy_ble)](https://github.com/timlaing/hello_fairy_ble/releases)

[![HACS badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.12%2B-blue)](https://www.home-assistant.io/)
[![Python](https://img.shields.io/badge/python-3.14-blue)](https://www.python.org/)

[![Lines of Code](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=ncloc)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Duplicated Lines (%)](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=duplicated_lines_density)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=coverage)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)

[![Vulnerabilities](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=vulnerabilities)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Security Rating](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=security_rating)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Maintainability Rating](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=sqale_rating)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Reliability Rating](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=reliability_rating)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Code Smells](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=code_smells)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Bugs](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=bugs)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)
[![Technical Debt](https://sonarcloud.io/api/project_badges/measure?project=timlaing_hello_fairy_ble&metric=sqale_index)](https://sonarcloud.io/summary/new_code?id=timlaing_hello_fairy_ble)

## Overview

This integration controls Hello Fairy Bluetooth LED string lights and curtains locally
over Bluetooth Low Energy. Lights appear as normal Home Assistant light entities
(power, brightness, colour and effects), and the device-specific features are exposed as
entities and actions.

**Home Assistant 2026.12 or newer** is required, with the
[Bluetooth integration](https://www.home-assistant.io/integrations/bluetooth/) and a
Bluetooth adapter or active ESPHome Bluetooth proxy in range of the lights.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=timlaing&repository=hello_fairy_ble&category=integration)

Add `https://github.com/timlaing/hello_fairy_ble` as a custom integration repository in HACS
and install **Hello Fairy lights (bluetooth)**.

### Manual

Copy the [`ha_hello_fairy_ble` folder](custom_components/ha_hello_fairy_ble/) into
`config/custom_components/`.

### Setup

1. Restart Home Assistant.
2. Open **Settings → Devices & services**. Configure the discovered light, or choose
   **Add integration → Hello Fairy Bluetooth Lights** and select the device.
   Curtains that advertise without a name appear only in this manual list, as
   `Hello Fairy-XXXX` (the last four digits of the Bluetooth address).

The integration domain is `ha_hello_fairy_ble`. It is a new integration: setups from the
original `hello_fairy_ble` component are not migrated.

## Usage

- **Everyday controls:** Open the light entity to change power, brightness, colour or
  effect. Fourteen named effects are available (for example **Fireworks** or **Candy Cane**),
  the **Preset** number reaches the other effects your device supports, and **Speed**
  adjusts animation speed. **Refresh status** requests the device's current state after
  using its remote.
- **String patterns:** Open **Configure → Add a pattern** on the entry and enter colours
  such as `red*5, white*5`, with fill, motion, speed and brightness. Saved patterns appear
  in the light's effect list. The `ha_hello_fairy_ble.set_string_pattern` action sends one
  without saving it.
- **Curtain designs:** Use the `ha_hello_fairy_ble.*` actions to send pictures, animations,
  native text and static images, configure native groups and synchronise the clock.

See [Documentation](#documentation) for the details of each feature.

## Supported devices

- **String lights:** devices advertising as `Hello Fairy-*`. Single-row strings that report
  DIY type 1 (for example the 50-LED M4) also support custom patterns. Some lights are sold
  under other brands, including Minetom; the brand alone does not establish compatibility.
- **Curtains:** picture uploads require a 400-LED, 20×20 curtain reporting DIY type 3.
  Captured BSL78A controls additionally cover power, colour, picture, music, flip, remote,
  native text and static images.
- Music response, countdowns and schedules depend on the model and firmware. A light that
  does not support picture uploads still uses the standard light controls.

## Troubleshooting

- **Light not found:** power on the lights, close the phone app to release its connection
  and check that the adapter or proxy is in range. For an unnamed curtain use
  **Add integration**. If a proxy holds the connection after a restart, reload it under
  **Settings → Devices & services → ESPHome** or power-cycle the lights.
- **Strip flickers or the phone app cannot connect:** open the device's
  **Configure → Bluetooth connection** and set **Idle Bluetooth disconnect delay** to
  3–10 seconds. The default (`0`) keeps the connection open.
- **Upload blocked or a device not identified:** check that the integration loaded and
  bring the light into range. Failed uploads are not retried automatically; check what the
  lights show before sending again.

## Debug logging

Enable debug logging from the integration menu in **Settings → Devices & services**,
reproduce the problem, then disable logging to download the log.

## Diagnostics

The integration and every device offer **Download diagnostics**, which produces an
allowlisted JSON file without addresses, names or artwork for bug reports.

## Documentation

| Document                                     | Content                                                          |
| -------------------------------------------- | ---------------------------------------------------------------- |
| [Curtain controls](docs/CURTAIN_CONTROLS.md) | Captured controls, native text, static images and virtual groups |
| [String protocol](docs/PROTOCOL_STRING.md)   | String-light commands and pattern format                         |
| [Curtain protocol](docs/PROTOCOL_CURTAIN.md) | Curtain framing, commands and fields                             |
| [Native evidence](docs/NATIVE_EVIDENCE.md)   | What the app protocol does and does not prove                    |
| [Validation](docs/VALIDATION.md)             | Automated checks and hardware reports                            |

## Contributing

[Issues and pull requests](https://github.com/timlaing/hello_fairy_ble) are welcome. For
compatibility reports include the model, firmware, LED count, Bluetooth adapter or proxy
and what you observed on the lights.

## Acknowledgements

This integration was originally created by [@nzrutman](https://github.com/nzrutman) as
[hello_fairy_ble](https://github.com/nzrutman/hello_fairy_ble), including the Hello Fairy
protocol reverse-engineering. This fork continues that work.

## License

MIT - see [LICENSE](LICENSE).
