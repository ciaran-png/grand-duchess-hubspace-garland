"""Protocol tests: every vector below was captured on real hardware.

STOCK_* frames were sniffed on header H2 while the stock radio drove U13 (button presses).
STEP_9A_* pairs were sent by a bench serial adapter with the stock radio held in reset,
and the reply read back from U13. See docs/02-STC8H-UART-PROTOCOL.md.
"""
from __future__ import annotations

from pathlib import Path
import re

import pytest

import stc8h_protocol as proto

ROOT = Path(__file__).resolve().parent.parent
YAML_PATH = ROOT / "esphome" / "grand-duchess-garland-takeover.yaml"


def h(text: str) -> bytes:
    return bytes.fromhex(text.replace(" ", ""))


# Commands the stock radio sent to U13 at 100 %, one per mode (sniffed on H2-2).
STOCK_MODE_COMMANDS = {
    20001: "af 01 0b 04 00 21 4e 64 01 ab",
    20002: "af 01 0b 04 00 22 4e 64 01 a8",
    20003: "af 01 0b 04 00 23 4e 64 01 a9",
    20004: "af 01 0b 04 00 24 4e 64 01 ae",
    20005: "af 01 0b 04 00 25 4e 64 01 af",
    20006: "af 01 0b 04 00 26 4e 64 01 ac",
    20007: "af 01 0b 04 00 27 4e 64 01 ad",
    20008: "af 01 0b 04 00 28 4e 64 01 a2",
    20009: "af 01 0b 04 00 29 4e 64 01 a3",
    20010: "af 01 0b 04 00 2a 4e 64 01 a0",
}

# U13's replies to the stock radio (sniffed on H2-3).
STOCK_MODE_ACKS = {
    20001: "af 02 0b 04 00 21 4e 64 01 a8",
    20002: "af 02 0b 04 00 22 4e 64 01 ab",
    20003: "af 02 0b 04 00 23 4e 64 01 aa",
    20004: "af 02 0b 04 00 24 4e 64 01 ad",
    20010: "af 02 0b 04 00 2a 4e 64 01 a3",
}

STOCK_POWER_OFF = "af 01 07 07 00 00 00 00 00 00 00 00 ae"
STOCK_TIMER_CLEAR = "af 02 0c 00 00 a1"
STOCK_TIMER_6H = "af 01 0c 04 00 01 68 01 00 ce"

# The five Step 9A takeover proofs: (name, mode, percent, sent, received).
STEP_9A = [
    ("1_steady_warm_white_100pct", 20001, 100, "af 01 0b 04 00 21 4e 64 01 ab", "af 02 0b 04 00 21 4e 64 01 a8"),
    ("2_steady_warm_white_50pct_dim", 20001, 50, "af 01 0b 04 00 21 4e 32 01 fd", "af 02 0b 04 00 21 4e 32 01 fe"),
    ("3_twinkle_warm_white_15pct_dim", 20003, 15, "af 01 0b 04 00 23 4e 0f 01 c2", "af 02 0b 04 00 23 4e 0f 01 c1"),
    ("4_demo_mode_100pct", 20010, 100, "af 01 0b 04 00 2a 4e 64 01 a0", "af 02 0b 04 00 2a 4e 64 01 a3"),
    ("5_power_off_cmd_0x07", None, None, "af 01 07 07 00 00 00 00 00 00 00 00 ae", "af 02 07 07 00 00 00 00 00 00 00 aa 07"),
]


# ── Mode table ───────────────────────────────────────────────────────────────


def test_mode_table_is_the_ten_codes_20001_to_20010():
    assert list(proto.MODES) == list(range(20001, 20011))
    assert list(proto.MODE_NAMES) == list(range(20001, 20011))
    assert [f"0x{code:04X}" for code in (min(proto.MODES), max(proto.MODES))] == ["0x4E21", "0x4E2A"]


def test_mode_slugs_match_the_cloud_value_names():
    assert proto.MODES == {
        20001: "steady-warm-white-mcu",
        20002: "steady-multi-mcu",
        20003: "twinkle-warm-white-mcu",
        20004: "slow-fade-warm-white-mcu",
        20005: "slow-fade-multi-mcu",
        20006: "slow-color-variable-mcu",
        20007: "fast-flip-mcu",
        20008: "slow-flip-mcu",
        20009: "slow-fade-mcu",
        20010: "demo-mcu",
    }


@pytest.mark.parametrize("code", sorted(proto.MODES))
def test_effect_name_and_slug_agree(code):
    slug = proto.MODE_NAMES[code].lower().replace(" ", "-") + "-mcu"
    assert slug == proto.MODES[code]


# ── Encoding, checked against captures ───────────────────────────────────────


@pytest.mark.parametrize("code", sorted(STOCK_MODE_COMMANDS))
def test_encode_all_ten_modes_matches_the_stock_radio(code):
    frame = proto.encode_mode_frame(code, 100)
    assert frame == h(STOCK_MODE_COMMANDS[code])
    assert len(frame) == 10
    assert frame[5:7] == code.to_bytes(2, "little")
    assert proto.is_valid_frame(frame)


@pytest.mark.parametrize("code", sorted(STOCK_MODE_ACKS))
def test_expected_ack_matches_what_u13_sent_the_stock_radio(code):
    assert proto.expected_ack(h(STOCK_MODE_COMMANDS[code])) == h(STOCK_MODE_ACKS[code])


@pytest.mark.parametrize(("name", "mode", "percent", "tx", "rx"), STEP_9A, ids=[v[0] for v in STEP_9A])
def test_step_9a_live_takeover_vectors(name, mode, percent, tx, rx):
    built = proto.encode_power_off_frame() if mode is None else proto.encode_mode_frame(mode, percent)
    assert built == h(tx)
    assert proto.is_valid_frame(h(tx))
    assert proto.is_valid_frame(h(rx))
    assert proto.expected_ack(h(tx)) == h(rx)

    ack = proto.decode_frame(h(rx))
    assert ack.valid and ack.is_ack
    if mode is None:
        assert ack.cmd == proto.CMD_POWER_OFF
        assert len(ack.raw) == 13
        assert ack.payload == bytes(6) + b"\xaa"
        assert ack.checksum == 0x07
    else:
        assert (ack.cmd, ack.mode, ack.brightness, ack.power) == (proto.CMD_SET_MODE, mode, percent, True)


def test_power_off_frame():
    frame = proto.encode_power_off_frame()
    assert frame == h(STOCK_POWER_OFF)
    assert len(frame) == 13
    assert frame[5:12] == bytes(7)


def test_timer_frames():
    assert proto.encode_timer_6h_frame() == h(STOCK_TIMER_6H)
    assert proto.encode_timer_clear_frame() == h(STOCK_TIMER_CLEAR)
    assert proto.TIMER_6H_MINUTES == 360 == 0x0168
    timer = proto.decode_frame(h(STOCK_TIMER_6H))
    assert timer.timer_minutes == 360
    assert timer.payload == bytes((0x01, 0x68, 0x01, 0x00))
    clear = proto.decode_frame(h(STOCK_TIMER_CLEAR))
    assert (clear.direction, clear.cmd, clear.payload) == (proto.DIR_ACK, proto.CMD_TIMER, b"")
    assert clear.timer_minutes is None


def test_no_ack_is_documented_for_the_timer_command():
    with pytest.raises(proto.FrameError):
        proto.expected_ack(proto.encode_timer_6h_frame())
    with pytest.raises(proto.FrameError):
        proto.expected_ack(proto.encode_timer_clear_frame())


# ── Continuous dimming ───────────────────────────────────────────────────────


@pytest.mark.parametrize("percent", range(1, 101))
def test_every_brightness_step_from_1_to_100_encodes(percent):
    frame = proto.encode_mode_frame(20001, percent)
    assert frame[7] == percent
    assert proto.is_valid_frame(frame)
    decoded = proto.decode_frame(frame)
    assert (decoded.mode, decoded.brightness, decoded.power) == (20001, percent, True)
    assert proto.decode_frame(proto.expected_ack(frame)).brightness == percent


@pytest.mark.parametrize("percent", [0, -1, 101, 255, 1.5, "50", True, None])
def test_brightness_outside_1_to_100_is_rejected(percent):
    with pytest.raises(ValueError):
        proto.encode_mode_frame(20001, percent)


# ── Mode lookup ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "given",
    [20003, "20003", "0x4E23", "0x4e23", "twinkle-warm-white-mcu", "twinkle-warm-white", "Twinkle Warm White", " twinkle_warm_white "],
)
def test_resolve_mode_accepts_codes_and_names(given):
    assert proto.resolve_mode(given) == 20003


@pytest.mark.parametrize("given", [0, 20000, 20011, 19999, "0x4E2B", "sparkle", "", True])
def test_resolve_mode_rejects_unknown(given):
    with pytest.raises(ValueError):
        proto.resolve_mode(given)


# ── XOR validation ───────────────────────────────────────────────────────────


def test_xor_of_every_captured_frame_is_zero():
    captured = [*STOCK_MODE_COMMANDS.values(), *STOCK_MODE_ACKS.values(), STOCK_POWER_OFF, STOCK_TIMER_CLEAR, STOCK_TIMER_6H]
    captured += [v[3] for v in STEP_9A] + [v[4] for v in STEP_9A]
    for text in captured:
        assert proto.xor_checksum(h(text)) == 0, text
        assert proto.is_valid_frame(h(text)), text


def test_xor_checksum_basics():
    assert proto.xor_checksum(b"") == 0
    assert proto.xor_checksum(b"\xaf") == 0xAF
    assert proto.xor_checksum(h("af 01 0b 04 00 21 4e 64 01")) == 0xAB


@pytest.mark.parametrize("position", range(10))
def test_any_single_flipped_bit_breaks_the_checksum(position):
    frame = bytearray(h(STOCK_MODE_COMMANDS[20001]))
    frame[position] ^= 0x04
    assert not proto.is_valid_frame(bytes(frame))


def test_is_valid_frame_rejects_wrong_shapes():
    good = h(STOCK_MODE_COMMANDS[20001])
    assert not proto.is_valid_frame(b"")
    assert not proto.is_valid_frame(good[:-1])
    assert not proto.is_valid_frame(good + b"\x00")
    assert not proto.is_valid_frame(b"\xae" + good[1:])


def test_build_frame_round_trip_and_limits():
    frame = proto.build_frame(0x01, 0x55, b"\x01\x02\x03")
    assert frame[:5] == bytes((0xAF, 0x01, 0x55, 0x03, 0x00))
    assert proto.is_valid_frame(frame)
    assert proto.decode_frame(frame).payload == b"\x01\x02\x03"
    with pytest.raises(ValueError):
        proto.build_frame(0x100, 0x0B)
    with pytest.raises(ValueError):
        proto.build_frame(0x01, -1)


# ── Decoding ─────────────────────────────────────────────────────────────────


def test_decode_frame_reports_a_bad_checksum_without_raising():
    bad = bytearray(h(STOCK_MODE_ACKS[20001]))
    bad[-1] ^= 0xFF
    frame = proto.decode_frame(bytes(bad))
    assert frame.valid is False
    assert "XOR BAD" in frame.describe()


@pytest.mark.parametrize("data", [b"", b"\xaf\x01", h("ae 01 0b 04 00 21 4e 64 01 ab"), h("af 01 0b 04 00 21 4e 64 01"), h("af 01 0b 04 00 21 4e 64 01 ab 00")])
def test_decode_frame_rejects_malformed_input(data):
    with pytest.raises(proto.FrameError):
        proto.decode_frame(data)


def test_describe_is_readable():
    assert proto.decode_frame(h(STEP_9A[1][4])).describe() == (
        "U13 -> host: mode 20001 (Steady Warm White) at 50%, power ON [XOR OK]"
    )
    assert proto.decode_frame(h(STOCK_POWER_OFF)).describe() == "host -> U13: power OFF [XOR OK]"
    assert proto.decode_frame(h(STOCK_TIMER_CLEAR)).describe() == "host -> U13: timer clear [XOR OK]"
    assert "360 minutes" in proto.decode_frame(h(STOCK_TIMER_6H)).describe()


def test_non_mode_frames_have_no_mode_fields():
    frame = proto.decode_frame(h(STOCK_POWER_OFF))
    assert (frame.mode, frame.mode_name, frame.brightness, frame.power) == (None, None, None, None)


def test_split_frames_handles_the_stock_power_off_burst():
    # The stock radio sends power-off and timer-clear back to back, 19 bytes in one burst.
    frames, tail = proto.split_frames(h(STOCK_POWER_OFF) + h(STOCK_TIMER_CLEAR))
    assert [f.cmd for f in frames] == [proto.CMD_POWER_OFF, proto.CMD_TIMER]
    assert tail == b""


def test_split_frames_skips_noise_and_keeps_a_partial_tail():
    # A stray 0xFF was seen on H2-3 at power-up, ahead of the first real frame.
    stream = b"\xff" + h(STOCK_MODE_ACKS[20001]) + b"\x00\x13" + h(STOCK_MODE_ACKS[20010]) + h("af 02 0b 04")
    frames, tail = proto.split_frames(stream)
    assert [f.mode for f in frames] == [20001, 20010]
    assert tail == h("af 02 0b 04")
    more, tail = proto.split_frames(tail + h("00 21 4e 32 01 fe"))
    assert [(f.mode, f.brightness) for f in more] == [(20001, 50)]
    assert tail == b""


def test_split_frames_drops_a_corrupt_frame():
    corrupt = bytearray(h(STOCK_MODE_ACKS[20002]))
    corrupt[7] ^= 0x01
    frames, tail = proto.split_frames(bytes(corrupt) + h(STOCK_MODE_ACKS[20003]))
    assert [f.mode for f in frames] == [20003]
    assert tail == b""


# ── Hex helpers and command line ─────────────────────────────────────────────


@pytest.mark.parametrize("text", ["af 01 0b", "AF:01:0B", "0xAF,0x01,0x0B", "af010b", " af\t01\n0b "])
def test_parse_hex_formats(text):
    assert proto.parse_hex(text) == b"\xaf\x01\x0b"


@pytest.mark.parametrize("text", ["af 0", "zz", "af 01 0g"])
def test_parse_hex_rejects_garbage(text):
    with pytest.raises(ValueError):
        proto.parse_hex(text)


def test_format_hex():
    assert proto.format_hex(b"\xaf\x01\x0b") == "af 01 0b"


def test_cli_encode_and_decode(capsys):
    assert proto._cli(["encode", "mode", "steady-warm-white", "--brightness", "50", "--ack"]) == 0
    assert capsys.readouterr().out.split("\n")[:2] == [STEP_9A[1][3], STEP_9A[1][4]]

    assert proto._cli(["encode", "off", "--ack"]) == 0
    assert capsys.readouterr().out.split("\n")[:2] == [STEP_9A[4][3], STEP_9A[4][4]]

    assert proto._cli(["encode", "timer-6h"]) == 0
    assert capsys.readouterr().out.strip() == STOCK_TIMER_6H
    assert proto._cli(["encode", "timer-clear"]) == 0
    assert capsys.readouterr().out.strip() == STOCK_TIMER_CLEAR

    assert proto._cli(["decode", STEP_9A[2][4]]) == 0
    assert "mode 20003 (Twinkle Warm White) at 15%" in capsys.readouterr().out

    assert proto._cli(["modes"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 10


def test_cli_reports_errors(capsys):
    assert proto._cli(["encode", "mode", "20001", "--brightness", "0"]) == 2
    assert proto._cli(["encode", "mode", "nope"]) == 2
    assert proto._cli(["decode", "zz"]) == 2
    assert proto._cli(["decode", "af 01 0b 04 00 21 4e 64 01 00"]) == 1
    capsys.readouterr()


# ── ESPHome config parity ────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def esphome_yaml() -> str:
    return YAML_PATH.read_text(encoding="utf-8")


def _c_array(text: str, name: str) -> bytes:
    match = re.search(rf"const uint8_t {name}\[\d+\] = \{{([^}}]*)\}};", text)
    assert match, f"array {name} not found in the ESPHome config"
    return bytes(int(token, 0) for token in match.group(1).replace(" ", "").split(","))


def test_esphome_select_options_are_the_ten_effect_names_in_order(esphome_yaml):
    block = esphome_yaml.split("select:", 1)[1].split("set_action:", 1)[0]
    options = re.findall(r'^\s+- "([^"]+)"$', block, flags=re.M)
    assert options == [proto.MODE_NAMES[code] for code in sorted(proto.MODE_NAMES)]


def test_esphome_light_effects_carry_the_right_mode_codes(esphome_yaml):
    block = esphome_yaml.split("light:", 1)[1].split("\nselect:", 1)[0]
    names = re.findall(r'^\s+name: "([^"]+)"$', block, flags=re.M)
    assert names == ["Garland"] + [proto.MODE_NAMES[code] for code in sorted(proto.MODE_NAMES)]
    pairs = re.findall(r'id\(cur_mode_code\) = 0x([0-9A-Fa-f]{4}); id\(mode_select\)\.publish_state\("([^"]+)"\)', block)
    assert {name: int(code, 16) for code, name in pairs} == {v: k for k, v in proto.MODE_NAMES.items()}


def test_esphome_name_to_code_lookups_agree_with_the_library(esphome_yaml):
    expected = {name: code for code, name in proto.MODE_NAMES.items()}
    select_map = re.findall(r'\(x == "([^"]+)"\) id\(cur_mode_code\) = 0x([0-9A-Fa-f]{4});', esphome_yaml)
    output_map = re.findall(r'\(eff == "([^"]+)"\) m = 0x([0-9A-Fa-f]{4});', esphome_yaml)
    assert {name: int(code, 16) for name, code in select_map} == expected
    assert {name: int(code, 16) for name, code in output_map} == expected
    button_names = re.search(r"const char \*names\[10\] = \{([^}]*)\};", esphome_yaml)
    assert re.findall(r'"([^"]+)"', button_names.group(1)) == [proto.MODE_NAMES[c] for c in sorted(proto.MODE_NAMES)]


def test_esphome_fixed_frames_match_the_library(esphome_yaml):
    assert _c_array(esphome_yaml, "off_frame") == proto.encode_power_off_frame()
    timer_on, timer_off = re.findall(r"const uint8_t f\[\d+\] = \{([^}]*)\};", esphome_yaml)
    assert bytes(int(t, 0) for t in timer_on.replace(" ", "").split(",")) == proto.encode_timer_6h_frame()
    assert bytes(int(t, 0) for t in timer_off.replace(" ", "").split(",")) == proto.encode_timer_clear_frame()


def test_esphome_mode_frame_template_matches_the_library(esphome_yaml):
    template = re.search(r"uint8_t frame\[10\] = \{\s*0xAF, 0x01, 0x0B, 0x04, 0x00,", esphome_yaml)
    assert template, "the Cmd 0x0B frame header in the ESPHome config changed"
    assert "for (int i = 0; i < 9; i++) x ^= frame[i];" in esphome_yaml
    assert proto.encode_mode_frame(20001, 100)[:5] == bytes((0xAF, 0x01, 0x0B, 0x04, 0x00))


def test_esphome_uart_and_spacing_match_the_library(esphome_yaml):
    assert f"baud_rate: {proto.BAUD_RATE}" in esphome_yaml.split("uart:", 1)[1].split("globals:", 1)[0]
    # State frames wait for U13's reply; timer frames, whose reply is unknown, keep the fixed gap.
    assert f"gap_ms = {proto.MIN_FRAME_GAP_MS};" in esphome_yaml
    assert "if (!waiting && since >= gap_ms)" in esphome_yaml
    assert 'initial_value: "0x4E21"' in esphome_yaml


def test_esphome_has_substitution_defaults_and_no_inline_secrets(esphome_yaml):
    block = esphome_yaml.split("\nsubstitutions:", 1)[1].split("\nesphome:", 1)[0]
    keys = re.findall(r"^  ([a-z_]+):", block, flags=re.M)
    assert keys == ["device_name", "friendly_name", "uart_tx_pin", "uart_rx_pin", "button_pin", "fade_time"]
    for key in ("wifi_ssid", "wifi_password", "api_encryption_key", "ota_password"):
        assert f"!secret {key}" in esphome_yaml
    assert not re.search(r"^\s*(ssid|password|key):\s*(?!\!secret)\S", esphome_yaml, flags=re.M)
