"""Conservative APK capability decoding; unknown extension tags stop parsing.

Generated with aurora@aurora-smart-home (ha-integration-dev skill)
https://github.com/tonylofgren/aurora-smart-home
"""

_EXTENSION_WIDTHS = {1: 1, 2: 0, 3: 1, 4: 2, 7: 0, 8: 1, 9: 6, 10: 13, 12: 1, 13: 1, 14: 1}


def _decode_extension_field(payload: bytes, position: int) -> tuple[int, bytes, int] | None:
    """One counted field at `position` -> (tag, value, next position).

    Returns None for a truncated or unknown-tag field; the caller then
    invalidates the whole extension list (fail closed).
    """
    if position >= len(payload):
        return None
    tag = payload[position]
    position += 1
    if tag == 11:
        if position >= len(payload):
            return None
        width = 1 + payload[position]
    elif tag in _EXTENSION_WIDTHS:
        width = _EXTENSION_WIDTHS[tag]
    else:
        return None  # Unknown tag length means no reliable list.
    if position + width > len(payload):
        return None
    value = payload[position : position + width]
    return tag, value, position + width


def _record_extension(result: dict, tag: int, value: bytes) -> None:
    """Record the capability fields carried by one decoded extension tag."""
    if tag == 2:
        result["scene_loop_advertised"] = True
    elif tag == 8:
        result["music_mode"] = value[0]
    elif tag == 13:
        result["collection_slots_advertised"] = value[0]


def decode_extensions(data: bytes) -> dict:
    """GetDeviceInfoCmd's counted, variable-width extension list.

    Unknown fields have no length marker, so skipping them would invent later
    capabilities. Truncation invalidates the entire extension list.
    """
    if (
        len(data) < 32
        or data[:2] != b"\xaa\x00"
        or data[2] != len(data) - 4
        or sum(data[:-1]) & 255 != data[-1]
    ):
        return {}
    payload = data[3:-1]
    result = {}
    position = 28
    for _ in range(payload[27]):
        decoded = _decode_extension_field(payload, position)
        if decoded is None:
            return {}
        tag, value, position = decoded
        _record_extension(result, tag, value)
    if position != len(payload):
        return {}
    return result


RESEARCHED_PROFILES = frozenset(
    {
        ("25025", "4.6.0", 400, 20, 20, 3),
        ("25025", "4.7.2", 400, 20, 20, 3),
    }
)
BSL78A_441_PROFILE = ("BSL78A", "4.4.1", 400, 20, 20, 3)


def _profile_key(info: dict | None) -> tuple | None:
    if info is None:
        return None
    return tuple(
        info.get(k) for k in ("model", "firmware", "led_count", "columns", "rows", "diy_type")
    )


def is_bsl78a_441_profile(info: dict | None) -> bool:
    """Match the curtain tested with additive-checksum music commands."""
    return _profile_key(info) == BSL78A_441_PROFILE


def is_researched_profile(info: dict | None) -> bool:
    """New native controls remain restricted to verified model/firmware profiles."""
    return _profile_key(info) in RESEARCHED_PROFILES


def is_music_supported(info: dict | None, extensions: dict | None) -> bool:
    """Return True when built-in device microphone music mode is supported.

    Firmware 4.4.1 can use the built-in mic without tag 08, based on the
    hardware test in issue #15. Firmware 4.5.1 uses different command framing.
    """
    if extensions is None:
        return False
    music_mode = extensions.get("music_mode")
    if is_bsl78a_441_profile(info):
        return music_mode in (None, 1, 3)
    return is_researched_profile(info) and music_mode == 3
