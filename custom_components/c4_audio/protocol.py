"""Encode/decode Control4 Ethernet audio UDP strings.

Packet shape captured from a C4-AMP108-1B (port 8750):

    0se76c c4.amp.out 02 01\\r\\n
    0re76c v01
    0t0040 sa c4.amp.mute 02 00

The C4-8AMP1-B and C4-16AMP3-B use the same `c4.amp.*` names, with 4 and 8 zone slots.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

try:
    from .const import (
        CMD_PREFIX_GET,
        CMD_PREFIX_SET,
        REPLY_PREFIX,
        STATUS_PREFIX,
        VOLUME_OFFSET,
    )
except ImportError:  # running tests without the HA package
    from const import (  # type: ignore
        CMD_PREFIX_GET,
        CMD_PREFIX_SET,
        REPLY_PREFIX,
        STATUS_PREFIX,
        VOLUME_OFFSET,
    )

_HEX_BYTE = re.compile(r"^[0-9a-fA-F]{2}$")


def to_hex_byte(value: int) -> str:
    return f"{int(value) & 0xFF:02x}"


def from_hex_byte(token: str) -> int:
    return int(token.strip(), 16)


def volume_percent_to_hex(percent: float) -> str:
    pct = max(0, min(100, int(round(percent))))
    return to_hex_byte(pct + VOLUME_OFFSET)


def volume_hex_to_percent(token: str) -> int:
    raw = from_hex_byte(token)
    return max(0, min(100, raw - VOLUME_OFFSET))


def signed_gain_to_hex(db: int) -> str:
    """Map -12..+12 dB to a two's-complement hex byte."""
    db = max(-12, min(12, int(db)))
    return to_hex_byte(db & 0xFF)


def hex_to_signed_gain(token: str) -> int:
    raw = from_hex_byte(token)
    if raw >= 128:
        raw -= 256
    return max(-12, min(12, raw))


def hex_to_signed(token: str) -> int:
    raw = from_hex_byte(token)
    return raw - 256 if raw >= 128 else raw


def build_frame(prefix: str, sequence: int, body: str) -> bytes:
    seq = sequence & 0xFFFF
    payload = f"{prefix}{seq:04x} {body.strip()}\r\n"
    return payload.encode("ascii")


def next_sequence(current: int) -> int:
    return (current + 1) & 0xFFFF


def split_user_command(text: str) -> tuple[str, str]:
    """Turn a Developer Tools body into (0s|0g, command without sequence)."""
    stripped = text.strip()
    if stripped.startswith(("0s", "0g")):
        prefix = stripped[:2]
        rest = stripped[2:].lstrip()
        parts = rest.split(None, 1)
        if (
            parts
            and len(parts[0]) == 4
            and all(char in "0123456789abcdefABCDEF" for char in parts[0])
        ):
            body = parts[1] if len(parts) > 1 else ""
        else:
            body = rest
        return prefix, body

    get_bodies = {
        "c4.sy.fwv",
        "c4.sy.info",
        "c4.amp.ain",
        "c4.amp.avol",
        "c4.amp.amut",
        "c4.amp.psave",
        "c4.amp.abss",
        "c4.amp.atrb",
        "c4.amp.abal",
    }
    prefix = "0g" if stripped in get_bodies or stripped.startswith("c4.amp.digi") else "0s"
    if " " not in stripped and stripped.startswith("c4."):
        prefix = "0g"
    return prefix, stripped


@dataclass(slots=True)
class ParsedPacket:
    kind: str  # "reply" | "status" | "other"
    sequence: int | None
    status_code: str | None
    command: str | None
    args: list[str]
    raw: str


def parse_packet(data: bytes | str) -> ParsedPacket | None:
    if isinstance(data, bytes):
        try:
            text = data.decode("utf-8", errors="replace")
        except Exception:
            return None
    else:
        text = data
    text = text.strip()
    if not text:
        return None

    parts = text.split()
    header = parts[0]
    if len(header) < 3:
        return ParsedPacket("other", None, None, None, [], text)

    tag = header[:2]
    seq_hex = header[2:]
    sequence = None
    if seq_hex and all(c in "0123456789abcdefABCDEF" for c in seq_hex):
        try:
            sequence = int(seq_hex, 16)
        except ValueError:
            sequence = None

    if tag == REPLY_PREFIX:
        # 0rXXXX 000 [command args...]
        # 0rXXXX v01
        # 0rXXXX n01
        rest = parts[1:]
        status = rest[0] if rest else None
        cmd = None
        args: list[str] = []
        if len(rest) >= 2 and rest[1].startswith("c4."):
            cmd = rest[1]
            args = rest[2:]
        return ParsedPacket("reply", sequence, status, cmd, args, text)

    if tag == STATUS_PREFIX:
        # 0t0040 sa c4.amp.mute 02 00
        rest = parts[1:]
        if rest and rest[0] in {"sa", "nsa"}:
            rest = rest[1:]
        cmd = rest[0] if rest else None
        args = rest[1:] if len(rest) > 1 else []
        return ParsedPacket("status", sequence, None, cmd, args, text)

    return ParsedPacket("other", sequence, None, None, parts[1:], text)


def parse_hex_list(tokens: list[str]) -> list[int | None]:
    values: list[int | None] = []
    for token in tokens:
        if _HEX_BYTE.match(token):
            values.append(from_hex_byte(token))
        else:
            values.append(None)
    return values


class AmpCommands:
    """Builders for c4.amp.* commands."""

    ns = "c4.amp"

    def get_firmware(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, "c4.sy.fwv"

    def get_info(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, "c4.sy.info"

    def get_power_save(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.psave"

    def set_power_save(self, mode: str) -> tuple[str, str]:
        return CMD_PREFIX_SET, f"{self.ns}.psave {mode}"

    def get_inputs(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.ain"

    def get_volumes(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.avol"

    def get_mutes(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.amut"

    def get_bass(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.abss"

    def get_treble(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.atrb"

    def get_balance(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.abal"

    def get_digital(self, input_index: int) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.digi {to_hex_byte(input_index)}"

    def set_output(self, zone: int, source: int) -> tuple[str, str]:
        return CMD_PREFIX_SET, f"{self.ns}.out {to_hex_byte(zone)} {to_hex_byte(source)}"

    def set_mute(self, zone: int, muted: bool) -> tuple[str, str]:
        return CMD_PREFIX_SET, f"{self.ns}.mute {to_hex_byte(zone)} {to_hex_byte(1 if muted else 0)}"

    def encode_volume(self, percent: float) -> str:
        return volume_percent_to_hex(percent)

    def decode_volume(self, token: str) -> int:
        return volume_hex_to_percent(token)

    def set_volume(self, zone: int, percent: float) -> tuple[str, str]:
        return CMD_PREFIX_SET, f"{self.ns}.chvol {to_hex_byte(zone)} {self.encode_volume(percent)}"

    def set_balance(self, zone: int, value: int) -> tuple[str, str]:
        """Confirmed on the 16AMP3 (`bal 08 01`). Read back after sending on other models."""
        return CMD_PREFIX_SET, f"{self.ns}.bal {to_hex_byte(zone)} {to_hex_byte(value)}"

    def get_input_gain(self, source: int) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.igain {to_hex_byte(source)}"

    def set_input_gain(self, source: int, db: int) -> tuple[str, str]:
        """Source leveling. Captured on AMP108, confirmed on the 16AMP3 (`igain 01 ff` = -1 dB)."""
        return CMD_PREFIX_SET, f"{self.ns}.igain {to_hex_byte(source)} {to_hex_byte(db)}"

    def get_volume_limits(self) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.vlim"

    def set_volume_max(self, zone: int, percent: float) -> tuple[str, str]:
        """Composer volume limit. Same hex scale as chvol. Do not send while the zone is playing."""
        return CMD_PREFIX_SET, f"{self.ns}.chvolmax {to_hex_byte(zone)} {self.encode_volume(percent)}"

    def set_bass(self, zone: int, db: int) -> tuple[str, str]:
        return CMD_PREFIX_SET, f"{self.ns}.bassgain {to_hex_byte(zone)} {signed_gain_to_hex(db)}"

    def set_treble(self, zone: int, db: int) -> tuple[str, str]:
        return CMD_PREFIX_SET, f"{self.ns}.trebgain {to_hex_byte(zone)} {signed_gain_to_hex(db)}"

    def get_eq(self, zone: int) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.eq {to_hex_byte(zone)}"

    def set_eq(self, zone: int, bands: list[tuple[int, int, int]]) -> tuple[str, str]:
        """All five bands at once, each (gain dB, frequency index, Q index)."""
        return CMD_PREFIX_SET, f"{self.ns}.eq {to_hex_byte(zone)} " + " ".join(
            encode_eq_band(*band) for band in bands
        )

    def get_shelf_freq(self, zone: int, which: str) -> tuple[str, str]:
        return CMD_PREFIX_GET, f"{self.ns}.{_SHELF[which]} {to_hex_byte(zone)}"

    def set_shelf_freq(self, zone: int, which: str, index: int) -> tuple[str, str]:
        return CMD_PREFIX_SET, f"{self.ns}.{_SHELF[which]} {to_hex_byte(zone)} {to_hex_byte(index)}"


_SHELF = {"bass": "bassfreq", "treble": "trebfreq"}


def encode_eq_band(gain: int, freq: int, q: int) -> str:
    """One parametric band as the amp stores it: GGFFQQ (gain is signed)."""
    return f"{int(gain) & 0xFF:02x}{int(freq):02x}{int(q):02x}"


def decode_eq_band(token: str) -> tuple[int, int, int] | None:
    if len(token) != 6:
        return None
    try:
        gain, freq, q = (int(token[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return None
    return (gain - 256 if gain > 127 else gain), freq, q
