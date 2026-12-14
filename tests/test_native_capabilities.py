"""Capability predicates: device-microphone music support per profile (issue #24)."""

import pytest

from custom_components.ha_hello_fairy_ble.native_capabilities import (
    is_bsl78a_441_profile,
    is_music_supported,
)

BSL78A_441 = {
    "model": "BSL78A",
    "firmware": "4.4.1",
    "led_count": 400,
    "columns": 20,
    "rows": 20,
    "diy_type": 3,
}
BSL78A_451 = {**BSL78A_441, "firmware": "4.5.1"}
LEGACY_460 = {
    "model": "25025",
    "firmware": "4.6.0",
    "led_count": 400,
    "columns": 20,
    "rows": 20,
    "diy_type": 3,
}
LEGACY_472 = {**LEGACY_460, "firmware": "4.7.2"}


def test_bsl78a_441_profile_predicate_is_exact():
    assert is_bsl78a_441_profile(BSL78A_441)
    assert not is_bsl78a_441_profile(BSL78A_451)
    assert not is_bsl78a_441_profile({**BSL78A_441, "led_count": 200})
    assert not is_bsl78a_441_profile({**BSL78A_441, "diy_type": 1})
    assert not is_bsl78a_441_profile(None)


@pytest.mark.parametrize(
    "extensions,expected",
    [
        (None, False),  # No extensions read at all.
        ({}, True),  # 4.4.1 works without the music_mode tag.
        ({"music_mode": 1}, True),
        ({"music_mode": 3}, True),
        ({"music_mode": 2}, False),
        ({"scene_loop_advertised": True}, True),
    ],
)
def test_bsl78a_441_music_support(extensions, expected):
    assert is_music_supported(BSL78A_441, extensions) is expected


@pytest.mark.parametrize("info", [BSL78A_451, LEGACY_460, LEGACY_472, None])
def test_music_without_music_mode_tag_rejected_on_other_profiles(info):
    assert is_music_supported(info, {}) is False
    assert is_music_supported(info, None) is False


@pytest.mark.parametrize("info", [LEGACY_460, LEGACY_472])
@pytest.mark.parametrize(
    "extensions,expected",
    [
        ({"music_mode": 3}, True),
        ({"music_mode": 1}, False),
        ({"music_mode": 2}, False),
    ],
)
def test_researched_profiles_keep_requiring_music_mode_3(info, extensions, expected):
    assert is_music_supported(info, extensions) is expected


def test_bsl78a_451_keeps_strict_music_mode_3():
    # 4.5.1 uses different command framing and is not in the researched set.
    assert is_music_supported(BSL78A_451, {"music_mode": 3}) is False
