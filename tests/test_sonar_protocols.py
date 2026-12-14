"""Protocol helpers refactored for complexity: token grammar, rendering, extensions.

These tests lock in the pre-refactor behaviour of parse_tokens (manual
`colour*N` parsing), render_pages (extracted validation/layout/icon helpers)
and decode_extensions (extracted per-tag decoding), including error messages
and error precedence.
"""

from types import SimpleNamespace

import pytest

from custom_components.ha_hello_fairy_ble.native_capabilities import decode_extensions
from custom_components.ha_hello_fairy_ble.pixel_protocol import build_packet
from custom_components.ha_hello_fairy_ble.rendering import render_clock, render_pages
from custom_components.ha_hello_fairy_ble.string_protocol import parse_tokens

from .conftest import INFO_PACKET

_NAMES = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "lightblue": (173, 216, 230),
}


def _name_to_rgb(name):
    if name not in _NAMES:
        raise ValueError(f"no such colour {name}")
    return _NAMES[name]


# ---------------------------------------------------------------------------
# parse_tokens: manual colour*N grammar
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("red", [(0, 1)]),
        ("red*3", [(0, 3)]),
        ("red*003", [(0, 3)]),
        ("red *3", [(0, 3)]),
        ("red* 3", [(0, 3)]),
        ("red * 3", [(0, 3)]),
        (" red*2 ", [(0, 2)]),
        ("red\t*\t2", [(0, 2)]),
        ("red\n*2", [(0, 2)]),
        ("red*2, white*2", [(0, 2), (255, 2)]),
        ("red, green, blue", [(0, 1), (60, 1), (120, 1)]),
        ("#00ff00*2", [(60, 2)]),
        ("off*2", [(254, 2)]),
        ("h120*2", [(60, 2)]),
        ("light blue*2", [(97, 2)]),
        ("light  blue * 2", [(97, 2)]),
        # Unicode decimal digits matched the old \d+ and int() accepts them too.
        ("red*٣", [(0, 3)]),
    ],
)
def test_parse_tokens_whitespace_variants(text, expected):
    assert parse_tokens(text, _name_to_rgb) == expected


@pytest.mark.parametrize(
    "text",
    [
        "*3",
        "*",
        " *3",
        "red*",
        "red**3",
        "red*3x",
        "red*+3",
        "red*-1",
        "red*3.0",
        "red*3 0",
        "red **3",
        "red*3*2",
        "r*d",
        "red*1_0",
        "red*²",  # superscript two is not a decimal digit
    ],
)
def test_parse_tokens_rejects_bad_grammar_text(text):
    with pytest.raises(ValueError, match="cannot read colour"):
        parse_tokens(text, _name_to_rgb)


@pytest.mark.parametrize(
    "item",
    ["", "   ", "*3", "*", "red*", "red**3", "red*3x", "red* 3 x"],
)
def test_parse_tokens_rejects_bad_grammar_list_items(item):
    with pytest.raises(ValueError, match="cannot read colour"):
        parse_tokens([item], _name_to_rgb)


@pytest.mark.parametrize("text", ["", "   "])
def test_parse_tokens_empty_text_needs_a_colour(text):
    with pytest.raises(ValueError, match="at least one colour"):
        parse_tokens(text, _name_to_rgb)


@pytest.mark.parametrize(
    "colors",
    [
        "red*0",
        "red*1000, blue*1000",
        # The LED limit is reported before the colour lookup (old precedence).
        "unknowncolour*0",
        "red*1024, unknowncolour",
        ["red*1024", [999, 0, 0]],
        ["red*1024", "blue"],
    ],
)
def test_parse_tokens_led_limit_precedes_colour_lookup(colors):
    with pytest.raises(ValueError, match="in total"):
        parse_tokens(colors, _name_to_rgb)


def test_parse_tokens_unknown_colour_within_limit():
    with pytest.raises(ValueError, match="unknown colour"):
        parse_tokens("unknowncolour*1001, red*100", _name_to_rgb)
    with pytest.raises(ValueError, match="unknown colour"):
        parse_tokens("sparkly", _name_to_rgb)


def test_parse_tokens_non_string_items():
    assert parse_tokens(["red", [0, 0, 255]], _name_to_rgb) == [(0, 1), (120, 1)]
    assert parse_tokens([[255, 0, 0]], _name_to_rgb) == [(0, 1)]
    assert parse_tokens(["red*2", "blue*3"], _name_to_rgb) == [(0, 2), (120, 3)]


def test_parse_tokens_default_colour_names():
    assert parse_tokens("red*2, white") == [(0, 2), (255, 1)]


# ---------------------------------------------------------------------------
# render_pages: validation, pagination/layout and icon helpers
# ---------------------------------------------------------------------------


def test_render_pages_single_glyph_exact_pixels():
    pages = render_pages("I", width=20, color_byte=7, background_byte=254)
    assert len(pages) == 1
    frame = pages[0]
    assert len(frame) == 400
    rows = ["111", "010", "010", "010", "111"]  # the "I" glyph, left=8, top=7
    expected = {
        (7 + y) * 20 + 8 + x
        for y, row in enumerate(rows)
        for x, bit in enumerate(row)
        if bit == "1"
    }
    assert {index for index, value in enumerate(frame) if value == 7} == expected
    assert all(value == 254 for index, value in enumerate(frame) if index not in expected)


def test_render_pages_lowercase_and_pagination():
    upper = render_pages("HELLO WORLD", width=20, color_byte=5, background_byte=254)
    lower = render_pages("hello world", width=20, color_byte=5, background_byte=254)
    assert lower == upper
    assert len(upper) == 3  # 5 columns per page at width 20
    assert all(len(page) == 400 for page in upper)
    assert all(5 in page for page in upper)

    wide = render_pages("HELLO WORLD", width=40, color_byte=5, background_byte=254)
    assert len(wide) == 2  # 10 columns per page at width 40
    assert all(len(page) == 800 for page in wide)


_ICON_ROWS = {
    "heart": ["01010", "11111", "11111", "01110", "00100"],
    "bell": ["00100", "01110", "01110", "11111", "00100"],
    "door": ["11111", "10001", "10011", "10001", "11111"],
}


def _icon_indexes(icon, width, top):
    return {
        (y + top) * width + (width - 5) // 2 + x
        for y, row in enumerate(_ICON_ROWS[icon])
        for x, bit in enumerate(row)
        if bit == "1"
    }


def test_render_pages_icon_without_text():
    for icon, bits in [("heart", 16), ("bell", 13), ("door", 17)]:
        pages = render_pages("", width=20, color_byte=9, background_byte=254, icon=icon)
        assert len(pages) == 1
        assert pages[0].count(9) == bits
        assert {index for index, value in enumerate(pages[0]) if value == 9} == _icon_indexes(
            icon, 20, 7
        )


def test_render_pages_icon_with_text():
    pages = render_pages("A", width=20, color_byte=9, background_byte=254, icon="door")
    assert len(pages) == 1
    # Door (17 px at top=2) plus "A" glyph (10 px at top=10), no overlap.
    assert pages[0].count(9) == 27
    assert _icon_indexes("door", 20, 2) <= {
        index for index, value in enumerate(pages[0]) if value == 9
    }


@pytest.mark.parametrize(
    "kwargs,message",
    [
        ({"color_byte": -1}, "color byte"),
        ({"color_byte": 181}, "color byte"),
        ({"color_byte": True}, "color byte"),
        ({"background_byte": 199}, "color byte"),
        ({"background_byte": "254"}, "color byte"),
        ({"width": 19}, "Choose one to eight curtains"),
        ({"width": 21}, "Choose one to eight curtains"),
        ({"width": 180}, "Choose one to eight curtains"),
        ({"width": True}, "Choose one to eight curtains"),
        ({"width": "20"}, "Choose one to eight curtains"),
        ({"width": 20.0}, "Choose one to eight curtains"),
        ({"text": None}, "Enter 1"),
        ({"text": 123}, "Enter 1"),
        ({"text": "A" * 161}, "Enter 1"),
        ({"text": ""}, "Enter 1"),
        ({"text": "A@B"}, "Use letters"),
        ({"text": "hi~"}, "Use letters"),
        ({"icon": "star"}, "Choose none, bell, heart or door"),
        ({"icon": None}, "Choose none, bell, heart or door"),
        ({"icon": ["heart"]}, "Choose none, bell, heart or door"),
    ],
)
def test_render_pages_invalid_inputs(kwargs, message):
    call = {"text": "HI", "width": 20, "color_byte": 0, "background_byte": 254, "icon": "none"}
    call.update(kwargs)
    with pytest.raises(ValueError, match=message):
        render_pages(**call)


def test_render_pages_error_precedence():
    # Colour bytes are validated before width, width before text, text
    # length/characters before the icon choice.
    with pytest.raises(ValueError, match="color byte"):
        render_pages("HI", width=19, color_byte=999)
    with pytest.raises(ValueError, match="Choose one to eight curtains"):
        render_pages("A" * 161, width=19)
    with pytest.raises(ValueError, match="Enter 1"):
        render_pages("A" * 161, icon="bogus")
    with pytest.raises(ValueError, match="Use letters"):
        render_pages("A@B", icon="bogus")
    # Empty text only fails the text check with no icon, so a bogus icon
    # reaches the icon check instead.
    with pytest.raises(ValueError, match="Choose none, bell, heart or door"):
        render_pages("", icon="bogus")


def test_render_clock_formats():
    frame = render_clock(
        SimpleNamespace(hour=13, minute=5), width=20, color_byte=7, background_byte=254
    )
    assert frame == render_pages("13:05", 20, 7, 254)[0]

    frame12 = render_clock(
        SimpleNamespace(hour=0, minute=7),
        width=20,
        clock_format="12h",
        color_byte=7,
        background_byte=254,
    )
    assert frame12 == render_pages("12:07", 20, 7, 254)[0]

    with pytest.raises(ValueError, match="Clock format"):
        render_clock(SimpleNamespace(hour=1, minute=2), clock_format="12")


# ---------------------------------------------------------------------------
# decode_extensions: per-tag field decoding, fail-closed on truncation
# ---------------------------------------------------------------------------


def _extension_packet(extensions, count):
    payload = bytearray(INFO_PACKET[3:-1][:28])
    payload[27] = count
    return build_packet(0, payload + bytes(extensions))


def test_decode_extensions_captured_packet():
    assert decode_extensions(INFO_PACKET) == {"music_mode": 3}
    assert decode_extensions(_extension_packet([], 0)) == {}


def test_decode_extensions_recorded_tags():
    assert decode_extensions(_extension_packet([2], 1)) == {"scene_loop_advertised": True}
    assert decode_extensions(_extension_packet([13, 7], 1)) == {"collection_slots_advertised": 7}
    assert decode_extensions(_extension_packet([2, 8, 3, 13, 9], 3)) == {
        "scene_loop_advertised": True,
        "music_mode": 3,
        "collection_slots_advertised": 9,
    }


@pytest.mark.parametrize(
    "field",
    [
        [1, 9],
        [3, 9],
        [4, 1, 2],
        [7],
        [9, 1, 2, 3, 4, 5, 6],
        [10, *range(13)],
        [12, 9],
        [14, 9],
    ],
)
def test_decode_extensions_unrecorded_known_widths(field):
    assert decode_extensions(_extension_packet(field + [8, 3], 2)) == {"music_mode": 3}


@pytest.mark.parametrize(
    "field",
    [
        [11, 2, 0xAA, 0xBB],
        [11, 0],
        [11, 4, 1, 2, 3, 4],
    ],
)
def test_decode_extensions_variable_width_tag11(field):
    assert decode_extensions(_extension_packet(field + [8, 3], 2)) == {"music_mode": 3}


@pytest.mark.parametrize(
    "extensions,count",
    [
        ([11], 1),  # missing tag-11 width byte
        ([11, 4, 1, 2], 1),  # truncated tag-11 value
        ([99], 1),  # unknown tag
        ([8], 1),  # missing tag-8 value
        ([9, 1, 2], 1),  # truncated fixed-width value
        ([8, 3, 99], 1),  # trailing bytes after the counted fields
        ([8, 3], 2),  # count beyond the available fields
        ([8, 3], 0),  # zero count with trailing bytes
        ([2, 8, 3], 1),  # partial result is discarded on trailing bytes
    ],
)
def test_decode_extensions_truncation_invalidates_whole_list(extensions, count):
    assert decode_extensions(_extension_packet(extensions, count)) == {}


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"\xaa\x00\x1e" + bytes(28),
        INFO_PACKET[:-1] + bytes([INFO_PACKET[-1] ^ 1]),
        b"\x00" + INFO_PACKET[1:],
        INFO_PACKET[:2] + bytes([INFO_PACKET[2] ^ 1]) + INFO_PACKET[3:],
    ],
)
def test_decode_extensions_invalid_header(data):
    assert decode_extensions(data) == {}
