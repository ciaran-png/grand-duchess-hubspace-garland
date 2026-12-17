"""Run the ESPHome config's own link loop against a simulated U13.

The lambda is cut out of the YAML as it stands and compiled with small stand-ins for
ESPHome, so these tests exercise the code that gets flashed, not a copy of it.
"""

import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
YAML = (ROOT / "esphome" / "grand-duchess-garland-takeover.yaml").read_text(encoding="utf-8")
CXX = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")

pytestmark = pytest.mark.skipif(CXX is None, reason="no C++ compiler")


def _block(after: str) -> str:
    """The body of the first '- lambda: |-' after a marker."""
    lines = YAML.split(after, 1)[1].split("- lambda: |-\n", 1)[1].splitlines()
    indent = len(lines[0]) - len(lines[0].lstrip())
    body = []
    for line in lines:
        if line.strip() and len(line) - len(line.lstrip()) < indent:
            break
        body.append(line)
    return textwrap.dedent("\n".join(body))


HARNESS = r"""
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <string>
#include <vector>
#define id(x) x
static uint32_t clock_ms = 1000;
static uint32_t millis() { return clock_ms; }
struct Sensor { int n = 0; float v = -1; void publish_state(float x) { n++; v = x; } };
struct Text { int n = 0; std::string v; void publish_state(const char *x) { n++; v = x; } };
static Sensor frames_sent_sensor, u13_ack_sensor;
static Text last_u13_ack_text;
struct Light { std::string effect = "None"; std::string get_effect_name() { return effect; } } garland_light;
static uint16_t cur_mode_code = 0x4E21; static uint8_t cur_pct = 100, timer_request = 0;
static bool cur_on = false, have_state = false;
static uint32_t tx_count = 0, ack_count = 0, last_sent_sig = 0xFFFFFFFF, last_tx_ms = 0;

struct Frame { uint32_t t; std::vector<uint8_t> b; };
struct Bus {                                  // U13 on the other end of the wire
  uint32_t reply_ms = 4; int drop_every = 0; bool dead = false; int seen = 0;
  std::vector<Frame> log; std::deque<std::pair<uint32_t, uint8_t>> rx;
  int level = -1, mode = -1; bool on = false;
  bool available() { return !rx.empty() && rx.front().first <= clock_ms; }
  bool read_byte(uint8_t *b) { *b = rx.front().second; rx.pop_front(); return true; }
  void write_array(const uint8_t *d, size_t n) {
    log.push_back({clock_ms, std::vector<uint8_t>(d, d + n)});
    uint8_t x = 0; for (size_t i = 0; i < n; i++) x ^= d[i];
    if (x) { printf("BAD CHECKSUM\n"); exit(1); }
    seen++;
    if (dead || (drop_every && seen % drop_every == 0)) return;
    if (d[2] == 0x0C) return;
    std::vector<uint8_t> r(d, d + n); r[1] = 2;
    if (d[2] == 0x0B) { on = true; mode = d[5] | d[6] << 8; level = d[7]; r[9] ^= 3; }
    if (d[2] == 0x07) { on = false; r[11] = 0xAA; r[12] = 0x07; }
    for (uint8_t c : r) rx.push_back({clock_ms + reply_ms, c});
  }
} u13_bus;

static void output_write(float state) { @OUTPUT@ }
static void link_loop() { @LOOP@ }
static uint32_t pass_ms = 16;
static void pass() { link_loop(); clock_ms += pass_ms; }
static void idle(uint32_t ms) { uint32_t end = clock_ms + ms; while (clock_ms < end) pass(); }
static void fade(float from, float to, uint32_t ms) {   // ESPHome's own easing
  uint32_t t0 = clock_ms;
  while (clock_ms - t0 < ms) {
    float p = (clock_ms - t0) / (float) ms, v = p * p * p * (p * (p * 6 - 15) + 10);
    output_write(from + (to - from) * v); pass();
  }
  output_write(to); pass();
}
static void report() {
  uint32_t gap = 99999; int step = 0, prev = -1;
  for (size_t i = 0; i < u13_bus.log.size(); i++) {
    auto &f = u13_bus.log[i];
    if (i) { uint32_t g = f.t - u13_bus.log[i - 1].t; if (g < gap) gap = g; }
    if (f.b[2] == 0x0B) { int l = f.b[7]; if (prev >= 0 && abs(l - prev) > step) step = abs(l - prev); prev = l; }
  }
  printf("frames=%zu first=%02X gap=%u step=%d on=%d level=%d mode=%d tx=%u ack=%u pubs=%d shown_tx=%d shown_ack=%d text=%s\n",
         u13_bus.log.size(), u13_bus.log.empty() ? 0 : u13_bus.log[0].b[2], gap, step, u13_bus.on, u13_bus.level, u13_bus.mode,
         tx_count, ack_count, frames_sent_sensor.n, (int) frames_sent_sensor.v, (int) u13_ack_sensor.v, last_u13_ack_text.v.c_str());
}
int main() { @SCENE@ report(); return 0; }
"""


@pytest.fixture
def run(tmp_path):
    def _run(scene: str) -> dict:
        code = (HARNESS.replace("@OUTPUT@", _block("id: garland_brightness_out"))
                .replace("@LOOP@", _block("\ninterval:\n")).replace("@SCENE@", scene))
        src, exe = tmp_path / "link.cpp", tmp_path / "link"
        src.write_text(code, encoding="utf-8")
        subprocess.run([CXX, "-std=c++17", "-Wall", "-Wextra", "-Wno-unused-function",
                        "-fsanitize=address,undefined", "-o", str(exe), str(src)], check=True)
        out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout
        head, text = out.strip().split(" text=", 1) if " text=" in out else (out.strip(), "")
        got = {k: (v if k == "first" else int(v)) for k, v in re.findall(r"(\w+)=(\w+)", head)}
        return {**got, "text": text}
    return _run


def test_nothing_is_sent_before_the_light_restores_its_state(run):
    assert run("idle(500);")["frames"] == 0


def test_restart_with_the_light_on_never_sends_an_off_frame_first(run):
    r = run('idle(100); cur_mode_code = 0x4E23; idle(50); garland_light.effect = "Twinkle Warm White"; output_write(0.35f); idle(500);')
    assert (r["frames"], r["first"], r["level"], r["mode"]) == (1, "0B", 35, 20003)


def test_restart_with_the_light_off_sends_one_off_frame(run):
    r = run("output_write(0.0f); idle(500);")
    assert (r["frames"], r["first"], r["on"]) == (1, "07", 0)
    assert r["text"] == "Power OFF (0x07 ACK) [XOR OK]"


@pytest.mark.parametrize("pass_ms", [5, 8, 16])
def test_full_fade_is_fine_grained_and_ends_exactly(run, pass_ms):
    r = run(f"pass_ms = {pass_ms}; output_write(0.01f); idle(300); fade(0.01f, 1.0f, 1500); idle(500);")
    assert r["level"] == 100 and r["step"] <= 3 and r["gap"] >= 15
    assert r["frames"] <= 101 and r["tx"] == r["ack"] == r["shown_tx"] == r["shown_ack"]
    assert r["pubs"] <= 5                      # not one Home Assistant update per frame
    assert r["text"] == "Mode 20001 @ 100% (ON) [XOR OK]"


def test_slow_fade_moves_one_percent_at_a_time(run):
    r = run("output_write(0.01f); idle(300); fade(0.01f, 1.0f, 5000); idle(500);")
    assert r["step"] == 1 and r["frames"] == 100


def test_fade_to_off_ends_with_the_off_frame(run):
    r = run("output_write(0.6f); idle(300); fade(0.6f, 0.0f, 1500); idle(500);")
    assert (r["on"], r["level"]) == (0, 1) and r["tx"] == r["ack"]


def test_a_slow_chip_is_never_rushed(run):
    r = run("u13_bus.reply_ms = 60; output_write(0.01f); idle(300); fade(0.01f, 1.0f, 1500); idle(500);")
    assert r["gap"] >= 60 and r["level"] == 100 and r["tx"] == r["ack"]


@pytest.mark.parametrize("drop", [2, 3, 5])
def test_lost_frames_are_sent_again(run, drop):
    r = run(f"u13_bus.drop_every = {drop}; output_write(0.2f); idle(400); fade(0.2f, 0.9f, 1500); idle(800);"
            "for (int i = 1; i <= 9; i++) { output_write(i / 10.0f); idle(500); if (u13_bus.level != i * 10) return 1; }")
    assert r["level"] == 90


def test_a_dead_chip_gets_three_tries_then_silence(run):
    r = run("u13_bus.dead = true; output_write(0.5f); idle(5000);")
    assert r["frames"] == 3 and r["ack"] == 0 and r["shown_tx"] == 3


def test_timer_frames_wait_their_turn(run):
    r = run("output_write(0.5f); timer_request = 1; idle(400); timer_request = 2; output_write(0.6f); idle(400);"
            "if (u13_bus.log.size() != 4 || u13_bus.log[1].b[2] != 0x0C || u13_bus.log[3].b[1] != 0x02) return 1;")
    assert r["level"] == 60 and r["gap"] >= 15
