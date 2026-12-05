"""Parse the Intel Berkeley Research lab Mica2Dot log.

The archive is the collectors' data.txt.gz. Each line is eight single-space
fields. An empty field is a missing channel; collapsing whitespace would shift
the columns on those rows.
"""

from __future__ import annotations

import gzip
import hashlib
import struct
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data" / "intel-lab-data.txt.gz"
ARCHIVE_SHA256 = "d99288c8f406ca6604d359ceaa0d8adfffa79e7095061a1e27dc4399f48c7225"
ARCHIVE_BYTES = 34422518
ARCHIVE_MTIME = 1085604063  # 2004-05-26 20:41:03 UTC, from the gzip header
WINDOW_DECI = 600
REPLAY_MOTES = (1, 45, 50)


@dataclass(frozen=True)
class Sample:
    epoch: int
    stamp: str
    temperature: str
    humidity: str
    voltage: str


@dataclass
class MoteStat:
    n: int = 0
    exact_122153: int = 0
    temp_empty: int = 0


@dataclass
class Stats:
    rows: int = 0
    blank: int = 0
    bad_width: int = 0
    empty_mote: int = 0
    mote_outside: int = 0
    roster: int = 0
    empty_channel: int = 0
    temperature_readings: int = 0
    temp_empty_roster: int = 0
    exact_122153: int = 0
    exact_122134: int = 0
    nonroster_122153: int = 0
    pair_122153_humidity: int = 0
    humidity_below_0: int = 0
    humidity_above_100: int = 0
    voltage_below_2: int = 0
    voltage_above_3: int = 0
    stamp_min: str = ""
    stamp_max: str = ""
    motes_with_exact: int = 0
    top_temperature_tokens: tuple[tuple[str, int], ...] = ()


@dataclass
class LabLog:
    stats: Stats
    traces: dict[int, list[Sample]] = field(default_factory=dict)
    motes: dict[int, MoteStat] = field(default_factory=dict)


def deci_celsius(token: str) -> int:
    """Round half away from zero to an integer number of tenths of a degree."""
    return int((Decimal(token) * 10).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def outside_window(token: str) -> bool:
    if token == "":
        return True
    value = deci_celsius(token)
    return value < -WINDOW_DECI or value > WINDOW_DECI


def stamp_datetime(stamp: str) -> datetime:
    date, time = stamp.split(" ", 1)
    if "." in time:
        head, frac = time.split(".", 1)
        if len(frac) > 6:
            raise ValueError(f"fractional seconds longer than microseconds: {stamp}")
        time = f"{head}.{(frac + '000000')[:6]}"
        return datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M:%S.%f")
    return datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M:%S")


def clock_reversals(samples: list[Sample]) -> int:
    count = 0
    previous = None
    for sample in samples:
        current = stamp_datetime(sample.stamp)
        if previous is not None and current < previous:
            count += 1
        previous = current
    return count


def load(path: Path = ARCHIVE) -> LabLog:
    data = path.read_bytes()
    if len(data) != ARCHIVE_BYTES:
        raise ValueError(f"archive length {len(data)} != {ARCHIVE_BYTES}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != ARCHIVE_SHA256:
        raise ValueError("archive checksum does not match the pinned Intel Lab file")
    mtime = struct.unpack_from("<I", data, 4)[0]
    if mtime != ARCHIVE_MTIME:
        raise ValueError(f"gzip mtime {mtime} != {ARCHIVE_MTIME}")

    stats = Stats()
    traces: dict[int, list[Sample]] = {mote: [] for mote in REPLAY_MOTES}
    motes = {mote: MoteStat() for mote in range(1, 55)}
    stamp_min_dt: datetime | None = None
    stamp_max_dt: datetime | None = None
    temperatures: Counter[str] = Counter()

    with gzip.open(path, "rt", encoding="ascii", newline="\n") as handle:
        for raw in handle:
            line = raw.rstrip("\r\n")
            if line == "":
                stats.blank += 1
                continue
            stats.rows += 1
            parts = line.split(" ")
            if len(parts) != 8:
                stats.bad_width += 1
                continue
            date, time, epoch_s, mote_s, temp, humidity, _light, voltage = parts
            if temp == "" or humidity == "" or _light == "" or voltage == "":
                stats.empty_channel += 1
            stamp = f"{date} {time}"
            when = stamp_datetime(stamp)
            if stamp_min_dt is None or when < stamp_min_dt:
                stamp_min_dt = when
                stats.stamp_min = stamp
            if stamp_max_dt is None or when > stamp_max_dt:
                stamp_max_dt = when
                stats.stamp_max = stamp
            if mote_s == "":
                stats.empty_mote += 1
                if temp == "122.153":
                    stats.nonroster_122153 += 1
                continue
            mote = int(mote_s)
            if mote < 1 or mote > 54:
                stats.mote_outside += 1
                if temp == "122.153":
                    stats.nonroster_122153 += 1
                continue
            stats.roster += 1
            slot = motes[mote]
            slot.n += 1
            if temp == "":
                stats.temp_empty_roster += 1
                slot.temp_empty += 1
            else:
                stats.temperature_readings += 1
                temperatures[temp] += 1
                if temp == "122.153":
                    stats.exact_122153 += 1
                    slot.exact_122153 += 1
                    if humidity == "-3.91901":
                        stats.pair_122153_humidity += 1
                elif temp == "122.134":
                    stats.exact_122134 += 1
            if humidity != "":
                humidity_value = float(humidity)
                if humidity_value < 0:
                    stats.humidity_below_0 += 1
                elif humidity_value > 100:
                    stats.humidity_above_100 += 1
            if voltage != "":
                voltage_value = float(voltage)
                if voltage_value < 2:
                    stats.voltage_below_2 += 1
                elif voltage_value > 3:
                    stats.voltage_above_3 += 1
            if mote in traces:
                traces[mote].append(Sample(int(epoch_s), stamp, temp, humidity, voltage))

    stats.motes_with_exact = sum(1 for slot in motes.values() if slot.exact_122153)
    stats.top_temperature_tokens = tuple(temperatures.most_common(2))
    return LabLog(stats=stats, traces=traces, motes=motes)
