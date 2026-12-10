# Curtain controls

Details of the curtain-specific features. All actions are registered under the
`ha_hello_fairy_ble` domain.

## Captured BSL78A controls

Profile-scoped support exists for the captured `BSL78A` / firmware `4.5.1` two-curtain
controller (400 LEDs, 20x20 per curtain). The exact device identity, command framing and
vectors were revalidated from original vendor-app captures; the derived vectors are
covered by the codec tests.

- Power, brightness, HSV and preset controls reuse the light entity but use the captured
  outgoing frame terminators for this profile. Legacy string-light and `25025` curtain
  framing is unchanged.
- Two switches expose image flip and the physical remote. Their state is read with the
  captured `E0/00` and `0F/00` queries; write echoes are also parsed, so
  `device_confirmed: true` reflects a device reply, not a guess.
- Actions `ha_hello_fairy_ble.curtain_set_builtin_picture`,
  `ha_hello_fairy_ble.curtain_set_music`, `ha_hello_fairy_ble.curtain_sync_clock`,
  `ha_hello_fairy_ble.curtain_configure_group` and
  `ha_hello_fairy_ble.curtain_release_group` send the captured command bytes. Numeric
  picture fields (including speed at D8 offset 2) and clock offsets are not claimed to
  have verified visual meaning.

Original packet captures stay private and are not part of this repository. No capture or
vendor code is required to run the integration.

## Native text

The `ha_hello_fairy_ble.native_text` action uploads short text through the controller's
own DD/D3 text path. The captured sequence (DD setup, D3 configuration with
acknowledgement, DD text, DD activation) is reproduced exactly.

- Text is limited to 1-15 ASCII printable characters because those are the glyphs and
  lengths present in the capture. Unsupported input is rejected before any write.
- `colour` must be one of the three captured D3 configurations: `[150,120,90]`,
  `[30,60,90]` or `[30,0,150]`.
- Only per-curtain native text is implemented. Native spanning text across grouped
  curtains has no captured evidence and is not claimed.
- Successful completion means all four writes and the D3 acknowledgement completed;
  visible glyph output has not been physically verified.

## Static images

`ha_hello_fairy_ble.static_image` uploads one static 20x20 image using the captured
A6/D0/DA sequence: 13 packets of 30 pixel records plus one final packet of 10, addressing
all 400 pixels exactly once. `ha_hello_fairy_ble.static_group_image` splits a 40x20 canvas
into two ordered 20x20 tiles and uploads them sequentially.

- Provide 400 (or 800 for the group) protocol colour bytes, or RGB triples that are
  converted to the controller's one-byte hue/white/off format.
- Optional rotation/flip corrections are applied once before column-major wire addressing.
- A 182-byte packet capacity check (the A6 palette frame is the largest) runs on the
  active HA proxy connection before each curtain's static-image transfer (an identity
  query may already have been written on a new connection); there is no small-packet
  fallback and no automatic replay of an uncertain transfer.
- Images are static only. No animation upload, frame sequencing, playlist, editor or URL
  fetching is provided.

## Virtual groups

Create a group with **Settings → Devices & services → Add Integration → Hello Fairy
Bluetooth Lights → Add a curtain group (virtual device)**. Select the already-added
curtains (at least two), then set their left-to-right order in the next step.
**Reconfigure** the group entry later to change membership or ordering.

The group appears as its own device with a light entity, picture **speed** and
**brightness** number entities, an **Effect** select (which also sets the picture
direction), music style/sensitivity, a timer and an automatic-colour switch. Picture
changes retransmit the complete captured D8 picture configuration to all members; music
style and automatic-colour changes send a music command, and timer changes send a
countdown command. The timer is unavailable when any member lacks countdown support - the
researched countdown profiles exclude the BSL78A / 4.5.1 profile described above, so a
group of those curtains cannot use it. The native group command (`20`) is reapplied after
setup/reload once the profile is verified.

A picture change can reach the first member before a later member lookup fails: the error
then names the unconfigured device without listing the member that already changed.

Each member also gets an `in_group` diagnostic binary sensor and its device is linked
to the group device.
