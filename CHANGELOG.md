# Changes

> Generated with [aurora@aurora-smart-home (ha-integration-dev skill)](https://github.com/tonylofgren/aurora-smart-home)

## 2026.12.4

- Bump `home-assistant-frontend` from 20260930.3 to 20261125.6 (#44), from 20261125.6 to 20261125.7 (#57), and from 20261125.7 to 20261223.0 (#59).
- Bump `bleak` from 3.0.2 to 3.1.0 (#45).
- Bump `serialx` from 1.11.0 to 1.15.1 (#46).
- Bump `dbus-fast` from 5.0.22 to 5.2.0 (#47).
- Bump `pytest-homeassistant-custom-component` from 0.13.372 to 0.13.375 (#48).
- Bump `habluetooth` from 7.1.2 to 8.0.0 (#49), from 8.0.0 to 9.0.0 (#52), and from 9.0.0 to 10.0.1 (#58).
- Bump `bluetooth-auto-recovery` from 1.6.4 to 1.7.0 (#50) and from 1.7.0 to 1.7.2 (#53).
- Bump `SonarSource/sonarqube-scan-action` from 8 to 9 (#51).
- Bump `release-drafter/release-drafter/autolabeler` and `release-drafter/release-drafter` from 7.11.0 to 8.0.0 (#54, #55).
- Bump `ruff` from 0.17.7 to 0.17.8 (#56).
- Bump `home-assistant/actions/hassfest` from `9e9565e` to `edeabbe` (#60).
- Fix release-drafter v8 `change-template` variables.

## 2026.12.3

- Remove “bluetooth” from the HACS and integration names for clarity.

## 2026.12.2

- Bump ruff from 0.15.14 to 0.17.6 (#15) and from 0.17.6 to 0.17.7 (#30).
- Drop the SonarCloud coverage badge (no coverage report is uploaded) (#21).
- Read each light's state in the background after startup (#25).
- ci: measure test coverage and upload the XML report (#26).
- Only read back flip and remote state on the captured curtain profile (#27).
- Enable device-microphone music mode on BSL78A firmware 4.4.1 (#28).
- Apply the pyicloud badge style to the README (#29).
- Fix misc Sonar findings: exception logging, redundant TimeoutError, sync native setup (#31).
- Reduce light and config-flow complexity for Sonar (#32).
- Fix simple Sonar findings in api.py (#33).
- Reduce `set_native` to cut Sonar cognitive complexity (#34).
- Reduce Sonar complexity in the protocol helpers (#35).
- Decompose `async_setup` service handlers for Sonar complexity (#36).
- Reduce `api.py` cognitive complexity (#37).
- Single-source dev dependencies in `requirements-dev.txt` and isolate prek hooks (#38).
- Derive `PATCH_VERSION` from `manifest.json` (#40).

## 2026.12.1

- Rewrite the README in the ha_tuya_ble style, move the curtain details to `docs/CURTAIN_CONTROLS.md`, drop the repository image, and remove the unused JavaScript CodeQL language (#8).
- Add community and contribution files: CodeRabbit configuration, `CONTRIBUTING.md`, issue forms and a pull request template (#9).
- Add prek lint and action-reference checks (#10).
- Test only the current Home Assistant plugin version; Python stays 3.14 (#11).
- Add `SECURITY.md`, `CODE_OF_CONDUCT.md` and `SUPPORTED_DEVICES.md` (#12).
- Add Sonar project properties and Dependabot configuration, with daily Dependabot updates (#13).
- Bump `actions/setup-python` from 5 to 7 (#14).
- Add the prek dependency sync workflow for Dependabot branches (#16).
- Replace the deprecated `device_registry.async_get_device` call in `group_parent` with the entry-scoped lookup (#17, #18).

## 2026.12.0

First release of this fork as a standalone integration, maintained by @timlaing and based on the original
hello_fairy_ble work by @nzrutman.

- Rename the integration to `ha_hello_fairy_ble` (folder, domain and action names) and add brand artwork.
  Install as a new integration; the previous component is not migrated.
- Remove the Hello Fairy Studio panel and its frontend. Device features remain available as Home Assistant
  actions and entities (picture, music, colour, flip/remote, groups, native text, static images, string patterns).
- Keep captured BSL78A curtain controls, flip/remote readback, virtual curtain groups with timers
  and mode switching, and the in-group diagnostic sensors.
- Merge upstream v2.2.0 (String Studio, 25025 / 4.7.2 native profile, preset limit 130 and persistence)
  before the Studio removal.
- Align CI with the ha_tuya_ble reference: hassfest, HACS validation, stale issue handling, release drafter
  and autolabelers.
- Documentation now lives under `docs/`, with an acknowledgement of the upstream project in the README.

## 2.2.0

- Bump the integration, Studio header and browser module cache versions to 2.2.0.
- Allowlist firmware `4.7.2` on `25025` 400-LED 20x20 curtains (`("25025", "4.7.2", 400, 20, 20, 3)`) in `is_researched_profile()` after verifying @DaHotmailer's `AA 00` capability payload reports `music_mode: 3` (#16).
- Raise the preset number entity and `set_preset()` limit from `58` to `130`, emit an immediate `_update_callback()` in `set_preset()`, prevent remapped 20x20 curtain `AA 01` status notifications from overwriting a selected preset, preserve `current_preset` across `set_power(False)`, and restore the last known preset across Home Assistant restarts via `RestoreEntity` (#20, reported by @Nohis321).
- Document ESPHome Bluetooth proxy idle-disconnect delay recommendations in `README.md` (#21 by @dpetzel).
- Add string-light patterns for single-row DIY type 1 string lights (#18 by @rgregg, e.g. model M4, firmware 3.1.2):
  - New `hello_fairy_ble.set_string_pattern` action: colours as text (names, `#RRGGBB`, `hNNN` hues, `white`,
    `off`, `*N` runs), repeat or stretch fill, motion (still, scroll forward/backward, blink, breathe), speed,
    brightness, an optional `pattern` to show a saved one and `save_as` (admin only) to save it.
  - Named patterns are kept in the entry options, edited from **Configure** and listed in the light's effect list.
    **Configure** now opens a menu: **Bluetooth connection** (the idle disconnect delay) and the pattern steps.
  - Uploads use the D0/DA sequence hardware-tested on strings by vfxsoup/fairy-lights. Changing brightness while
    a pattern from HA shows re-uploads it instead of sending the preset command.
  - String profiles report scene brightness in percent (it was divided by 10).
  - A pattern upload sets the **Speed** entity to the pattern's speed. Moving the Speed slider (`0x0C`) while
    a pattern shows changes its motion speed on the lights, and a later brightness re-upload keeps that speed.
  - Saving patterns refreshes the effect list without dropping the BLE connection; changing the idle disconnect
    delay still reloads the entry.
- One admin sidebar panel, **Hello Fairy Studio** (formerly Curtain Studio, same `/hello-fairy-studio` address),
  edits every device: the device picker chooses the editor. Picking curtains opens the curtain editor; picking
  a string light opens the new string-light editor, which paints patterns LED by LED: drag painting,
  saturated-hue/white/off colour picker, fill, repeat selection, mirror, flip, shift, undo/redo, motion,
  speed, brightness, a preview, Send to lights (via `set_string_pattern`) and save/update/load/delete of the
  named patterns kept in the entry options. A chosen device whose type has never been read opens neither editor:
  the panel shows **Identifying device…**, reads the type itself when the light is discoverable, then opens the
  editor it needs. The reported device profile is kept in the config entry (`device_profile`) so the type is
  known after a restart, and is replaced when a later read reports a different one.
  `/hello-fairy-strings` is a hidden alias that opens the panel with a string light selected.
- `hello_fairy_ble/studio/devices` now reports each device's `kind` (`curtain`, `string` or `unknown`),
  `led_count` and `current_pattern`. New admin websocket commands `hello_fairy_ble/strings/patterns`,
  `.../save_pattern` and `.../delete_pattern` never contact the lights.
- The light's effect only names a preset or pattern in preset mode; setting a colour, preset or effect clears
  the pattern name.
- Brightness re-uploads a pattern only on string lights, and only one HA uploaded and still owns (a curtain
  showing a Studio picture keeps the preset path).
- `save_as` and the Configure pattern editor strip and validate names: at most 64 characters and 100 saved
  patterns. German and Spanish translations cover the new options.
- The string preview draws only while it animates, and stops when the motion is still, the tab is hidden or
  reduced motion is requested.

## 2.1.1

- Bump the integration, Studio header and browser module cache versions to 2.1.1.
- Add a universal **Speed** number entity (`0-100` slider, command `0x0C`) for preset speed control across all Hello Fairy devices (based on PR #12) with the following fixes:
  - Preserve speed `0` in `native_value` instead of treating `0` as falsy/`unknown`.
  - Push coordinator state immediately after sending command `0x0C` (`expect_ack=False`, since `0x0C` does not emit a 4-byte ACK) and refresh `current_speed` from `0x0C` device notifications or Curtain Studio native inspection without weakening `native.py`'s session capability gate.
  - Use `mdi:speedometer`, gate availability on `device_discovered`, validate range before stopping active Studio playlists, add German and Spanish entity translations, and add unit/HA integration tests.
- Add a per-device **Idle Bluetooth disconnect delay** option (`0-600` seconds, default `0` to stay connected) under **Configure** so LED strip controllers that flicker while holding an active BLE link (#8) can automatically close the connection after commands finish and free the BLE link for phone-app/remote use.
- Upload two-picture animations split over several curtains and started from the Library, Favorites or Playlists in step (#14): every curtain gets the same clock (`05`), the official app's single-curtain group place (`20`) and each upload/playback packet at the same moments, then restarts on picture 1 together, so curtains no longer change pictures out of phase. Falls back to the previous one-after-the-other upload, with no in-step write sent, when the curtains exceed the shared BLE connection slots or one fails its DIY preflight.
- Allow adding Hello Fairy curtains that advertise no Bluetooth name, only a MAC-embedded `49535343-<mac>-9fafd205e455` service UUID, from **Add Integration** (#17). They are named `Hello Fairy-XXXX` after the last four characters of their address.

## 2.1.0

- Bump the integration, Studio header and browser module cache versions to 2.1.0.
- Acquire the negotiated ATT MTU on local BlueZ adapters (`_acquire_mtu`) before preflight checks so direct Linux Bluetooth adapters are not falsely blocked at the default MTU 23 (#9).
- Add an explicit diagnostic **Refresh status** button entity and `hello_fairy_ble.refresh_status` service to query current device state (command `01`) without polling at startup or interrupting active Studio playlists (#1).
- Fix standard light controls: preserve existing or requested brightness in `set_color_rgb`, eliminate the intermediate white-flash `set_brightness` call when turning on with `rgb_color` or `effect`, keep preset mode active when dimming, avoid coercing explicit `0` brightness to `50`, clear stale `current_preset` outside preset mode, and wait 0.1s after power-on when applying standalone brightness (#8).
- Surface the device-reported hardware profile (`model`, `firmware`, `led_count`, `columns`, `rows`, `diy_type`) in DIY-blocked errors/logs and in Curtain Studio's **Device status & last sent** panel while keeping the strict 400-LED 20×20 DIY type 3 safety gate (#10).
- Add shared LRU BLE connection slot management (`HelloFairyConnectionPool`, keeping at most 2 active Hello Fairy connections open and evicting the least-recently-used idle device) so 4+ lights can share a single 3-slot ESPHome Bluetooth proxy reliably without exhausting connection slots.
- Keep live BLE connections that already negotiate sufficient MTU/write capacity in DIY preflight without forcing an uncached GATT reconnect; when capacity is insufficient or low, wait 1.5s after cache clear before uncached discovery (with a 25s timeout) and format bare `TimeoutError` failures cleanly.
- Show each curtain's Home Assistant device name alongside its Bluetooth name in Curtain Studio, and fix overlapping controls in the **Installation corrections** section.
- Request connectable Bluetooth advertisements only (`connectable=True`), refresh the target `BLEDevice` via `ble_device_callback` on each connect/retry, and pause briefly after BLE slot eviction so multi-curtain setups with passive scanners and ESPHome proxies route reliably through connectable proxies.

## 2.0.0

- Bump the integration, Studio header and browser module cache versions to 2.0.0.
- Restore original string-light documentation, protocol details, troubleshooting, contribution history and License wording; document Studio in an additive section.
- Restore still-applicable API/coordinator comments and remove generated-attribution headers from the existing API, coordinator, light and number modules.
- Validate and normalize DIY service payloads and resolve all target coordinators before stopping a running playlist. Invalid inputs and missing targets now leave playback running without writes; valid requests still stop it before taking over.
- Add active-playlist regression coverage for invalid pixel/frame/animation/playback/virtual-frame requests, missing targets and valid manual takeover.

## 1.1.0rc5

- Add integrated experimental native controls with one-curtain explicit capability inspection and an exact model/firmware gate.
- Add built-in microphone music modes only when advertised by the device, with status verification and no phone audio streaming.
- Add preset speed only after a genuine capability reply and current built-in-scene status, with readback verification.
- Add explicit device-clock synchronization, a one-time power countdown/cancel, and single-slot device schedules after both timer banks are read successfully.
- Convert schedules through the APK's UTC+08 time basis with weekday rollover; document fixed-offset and daylight-saving limits.
- Inspect font support without exposing unverified native text transfers, true firmware pause, scene loops or device storage writes.
- Keep capability discovery tied to the current connection and preserve the existing working controls, image preflight and bounded connection recovery.
- Include a sanitized native-protocol evidence audit and one controlled music-response check. rc3 was physically confirmed by the user; the user subsequently reported release validation of rc5. Per-feature and long-term execution evidence remains separate.

## 1.1.0rc4

- Add named curtain layouts and validated complete-library JSON backup/import, with safe merge and explicit replacement.
- Add a separate local estimated movement preview with no device writes, no automatic playback and reduced-motion support.
- Add playlist pause/resume that freezes remaining hold time and honors queued navigation without re-uploading the current design.
- Show per-curtain transfer completion, current design/cycle and remaining hold time; preserve partial counts on error.
- Block competing Studio sends/status/layout changes during an import and preserve the editor draft.
- Add allowlisted Home Assistant diagnostics without images, private names/addresses or new BLE queries.
- Record the user's successful rc3 test report separately from unconfirmed rc4 hardware behavior.

## 1.1.0rc3

- Add pixel text, local time snapshots, hue palettes and custom palette input.
- Add curtain/rectangular drawing selections, region patterns/fill/erase, mirroring, centered rotation and tile repetition; edits stay local and undoable.
- Persist per-curtain clockwise rotation and flips, applied once at Studio/backend output while saved artwork remains portable.
- Add favorite recall with explicit saved targets and generated Home Assistant button entities.
- Add up to 20 named playlists, finite cycles, shuffle, queued next/previous and an optional final design.
- Add minute-resolution clock and paginated text/icon notifications with an optional explicit final saved design, using existing guarded full-frame transfers.
- Add automation actions for recall, navigation, messages, clocks and explicit playlist IDs.
- Keep shared clients current using compact status/revision checks; do not repeatedly download image catalogs.
- Retain ordinary controls, MTU/model preflight, bounded connection setup and no partial-transfer replay. Native animation hardware limits remain unchanged.

## 1.1.0rc2

- Add a persistent shared design library with named thumbnails, replacement and deletion, and editor recall without writes.
- Add one HA-owned ordered playlist with per-step hold time, repeat, graceful stop and automation start/stop actions. It continues with the browser closed and never resumes automatically after restart.
- Stop background playback before manual light/preset/Studio controls or integration unload. Preserve transfer errors even if Stop was requested during a failing upload.
- Bound storage and playlist sizes, validate saved frame/settings data and refuse deletion of referenced designs.
- Retain every feature from the combined rc1 candidate below.

## 1.1.0rc1

- Bundle Curtain Studio with the integration: image import, painting, patterns, saved designs and ordered multi-curtain layouts.
- Add capture-shaped full-frame and two-picture native uploads, guarded by fresh model information and verified transport capacity.
- Add APK-derived movement, speed and DIY brightness controls, with timestamped device status distinct from upload history.
- Bound connection setup retries; clean up failed clients, stop sequential transfers at the first failure and avoid partial image replay.
- Use config-entry runtime data and preserve existing entity identifiers and standard command formats.
- Share validated brightness decoding between Studio and HA entities; retain legacy scaling for unverified models.
- Add real HA framework tests, browser workflow tests and CI; declare minimum HA 2026.9.3.

Experimental release candidate: physical regression on this package and native-control verification remain outstanding. See VALIDATION.md.
