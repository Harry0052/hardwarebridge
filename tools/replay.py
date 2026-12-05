"""Replay mote samples through the C11 host and an independent contract oracle."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.lablog import (
    ARCHIVE_SHA256,
    WINDOW_DECI,
    LabLog,
    Sample,
    clock_reversals,
    deci_celsius,
    load,
    outside_window,
    stamp_datetime,
)

BINARY = ROOT / "build" / "hardwarebridge"
# Keep these caps identical to the checks in src/host.c.
MAX_POLLS = 100_000
MAX_TICK_MS = 4_000_000_000
MODES = {"fixed": 3, "late-fault": 4}
REAL_CASES = ("mote1", "mote50", "mote45")
FIXTURE_CASES = ("missing", "stale", "range", "isolated")
CASES = REAL_CASES + FIXTURE_CASES


def classify(status: int, deci: int) -> tuple[int, bool]:
    """Match monitor.c: only a RECORDED sample can be reclassified as out of range."""
    if status == 0 and (deci < -WINDOW_DECI or deci > WINDOW_DECI):
        status = 3
    return status, status == 0


def contract_flags(rows: list[dict], threshold: int) -> list[dict]:
    misses = recovery = 0
    degraded = False
    flags = []
    for row in rows:
        status, accepted = classify(row["status"], row["deci_c"])
        if not accepted:
            recovery = 0
            if misses < 4:
                misses += 1
            if misses >= threshold:
                degraded = True
        else:
            misses = 0
            if degraded:
                recovery += 1
                if recovery >= 2:
                    degraded = False
                    recovery = 0
        flags.append({"status": status, "accepted": accepted, "degraded": degraded, "streak": misses, "recovery": recovery})
    return flags


def _row(index: int, sample: Sample, status: int, token: str, fixture: bool) -> dict:
    deci = deci_celsius(token) if token != "" else 0
    return {
        "tick_ms": (index + 1) * 1000,
        "epoch": sample.epoch,
        "logged_at": sample.stamp,
        "logged_temperature_c": sample.temperature,
        "temperature_c": token,
        "humidity": sample.humidity,
        "voltage": sample.voltage,
        "status": status,
        "deci_c": deci,
        "fixture": fixture,
    }


def rows_from_samples(samples: list[Sample], mutate=None) -> list[dict]:
    rows = []
    for index, sample in enumerate(samples):
        status = 0 if sample.temperature != "" else 1
        token = sample.temperature if sample.temperature != "" else "0"
        fixture = False
        if mutate is not None:
            status, token, fixture = mutate(index, sample, status, token)
        rows.append(_row(index, sample, status, token, fixture))
    return rows


def case_rows(log: LabLog, name: str) -> list[dict]:
    if name == "mote1":
        return rows_from_samples(log.traces[1])
    if name == "mote50":
        return rows_from_samples(log.traces[50])
    if name == "mote45":
        return rows_from_samples(log.traces[45])
    if name not in FIXTURE_CASES:
        raise ValueError("unsupported scenario")
    base = log.traces[50][:12]
    fault = log.traces[1][0]

    def mutate(index, sample, status, token):
        if name == "missing" and index < 3:
            return 1, "0", True
        if name == "stale" and index < 3:
            return 2, token, True
        if name == "range" and index < 3:
            return 0, fault.temperature, True
        if name == "isolated" and index == 1:
            return 1, "0", True
        return status, token, False

    return rows_from_samples(base, mutate)


def validate(rows: list[dict]) -> None:
    if not 1 <= len(rows) <= MAX_POLLS:
        raise ValueError("mode or size outside replay contract")
    last = 0
    for row in rows:
        tick, status, deci = row["tick_ms"], row["status"], row["deci_c"]
        if any(type(item) is not int for item in (tick, status, deci)):
            raise ValueError("row outside replay contract")
        if not last < tick <= MAX_TICK_MS or not 0 <= status <= 3 or not -32768 <= deci <= 32767:
            raise ValueError("row outside replay contract")
        last = tick


def replay(rows: list[dict], mode: str) -> dict:
    if mode not in MODES:
        raise ValueError("mode or size outside replay contract")
    validate(rows)
    if not BINARY.is_file():
        raise FileNotFoundError("build/hardwarebridge is missing; run make")
    payload = "".join(f"{row['tick_ms']} {row['status']} {row['deci_c']}\n" for row in rows)
    proc = subprocess.run(
        [BINARY, mode],
        input=payload,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"host exited {proc.returncode}: {proc.stderr.strip()}")
    observed = [json.loads(line) for line in proc.stdout.splitlines()]
    if len(observed) != len(rows):
        raise ValueError("C output count did not match input")
    fixed = contract_flags(rows, MODES["fixed"])
    actual_rule = contract_flags(rows, MODES[mode])
    merged = []
    first = None
    for source, got, expect, rule in zip(rows, observed, fixed, actual_rule):
        if got["status"] != rule["status"] or got["accepted"] != rule["accepted"] or got["degraded"] != rule["degraded"]:
            raise ValueError(f"C host diverged from the {mode} oracle at tick {source['tick_ms']}")
        if got["tick_ms"] != source["tick_ms"]:
            raise ValueError("C host tick did not match the input")
        row = {**source, **got, "expected_degraded": expect["degraded"]}
        if first is None and row["degraded"] != row["expected_degraded"]:
            first = row["tick_ms"]
        merged.append(row)
    degraded_polls = sum(1 for row in merged if row["degraded"])
    return {"first_violation_ms": first, "degraded_polls": degraded_polls, "observations": merged}


def longest_outside(samples: list[Sample]) -> dict | None:
    best = (0, 0)
    run = start = 0
    for index, sample in enumerate(samples):
        if outside_window(sample.temperature):
            if run == 0:
                start = index
            run += 1
            if run > best[0]:
                best = (run, start)
        else:
            run = 0
    if best[0] == 0:
        return None
    begin, length = best[1], best[0]
    chunk = samples[begin : begin + length]
    token = chunk[0].temperature if all(sample.temperature == chunk[0].temperature for sample in chunk) else ""
    span = stamp_datetime(chunk[-1].stamp) - stamp_datetime(chunk[0].stamp)
    return {
        "samples": length,
        "epoch_first": chunk[0].epoch,
        "epoch_last": chunk[-1].epoch,
        "missing_epochs": chunk[-1].epoch - chunk[0].epoch - (length - 1),
        "stamp_first": chunk[0].stamp,
        "stamp_last": chunk[-1].stamp,
        "span_seconds": span.total_seconds(),
        "token": token,
    }


def _chart(samples: list[Sample], buckets: int = 240) -> list[list[float | None]]:
    if not samples:
        return []
    bounds: list[list[float | None]] = [[None, None] for _ in range(buckets)]
    last = len(samples)
    for index, sample in enumerate(samples):
        if sample.temperature == "":
            continue
        slot = min(buckets - 1, index * buckets // last)
        value = float(sample.temperature)
        low, high = bounds[slot]
        bounds[slot][0] = value if low is None else min(low, value)
        bounds[slot][1] = value if high is None else max(high, value)
    return bounds


def _public_row(row: dict) -> dict:
    return {
        "tick_ms": row["tick_ms"],
        "epoch": row["epoch"],
        "logged_at": row["logged_at"],
        "logged_temperature_c": row["logged_temperature_c"],
        "temperature_c": row["temperature_c"],
        "humidity": row["humidity"],
        "status": row["status"],
        "accepted": row["accepted"],
        "degraded": row["degraded"],
        "expected_degraded": row["expected_degraded"],
        "fixture": row["fixture"],
    }


def build_report(log: LabLog | None = None) -> dict:
    log = load() if log is None else log
    stats = log.stats
    opening = log.traces[1][:2]
    without = sorted(mote for mote, slot in log.motes.items() if slot.exact_122153 == 0)
    cases = {}
    for name in CASES:
        prepared = case_rows(log, name)
        for mode in ("fixed", "late-fault"):
            result = replay(prepared, mode)
            violation = next((row for row in result["observations"] if row["degraded"] != row["expected_degraded"]), None)
            cases[f"{name}-{mode}"] = {
                "count": len(result["observations"]),
                "degraded_polls": result["degraded_polls"],
                "first_violation_ms": result["first_violation_ms"],
                "fixture": name in FIXTURE_CASES,
                "opening": [_public_row(row) for row in result["observations"][:12]],
                "violation": None if violation is None else _public_row(violation),
            }
    mote_rows = [
        {"mote": mote, "rows": slot.n, "exact_122153": slot.exact_122153, "temp_empty": slot.temp_empty}
        for mote, slot in sorted(log.motes.items())
    ]
    return {
        "exact_122153": stats.exact_122153,
        "temperature_readings": stats.temperature_readings,
        "next_token": "122.134",
        "next_token_count": stats.exact_122134,
        "pair_122153_humidity": stats.pair_122153_humidity,
        "humidity_token": "-3.91901",
        "motes_with_token": stats.motes_with_exact,
        "motes_without_token": without,
        "archive_rows": stats.rows,
        "roster_rows": stats.roster,
        "archive_sha256": ARCHIVE_SHA256,
        "stamp_min": stats.stamp_min,
        "stamp_max": stats.stamp_max,
        "humidity_below_0": stats.humidity_below_0,
        "humidity_above_100": stats.humidity_above_100,
        "voltage_below_2": stats.voltage_below_2,
        "voltage_above_3": stats.voltage_above_3,
        "window_deci": WINDOW_DECI,
        "mote1_reversals": clock_reversals(log.traces[1]),
        "mote1_steps": len(log.traces[1]) - 1,
        "mote1_longest": longest_outside(log.traces[1]),
        "mote50_span": _temperature_span(log.traces[50]),
        "motes": mote_rows,
        "series": {"1": _chart(log.traces[1]), "45": _chart(log.traces[45]), "50": _chart(log.traces[50])},
        "cases": cases,
    }


def _temperature_span(samples: list[Sample]) -> dict:
    from decimal import Decimal

    values = [(sample.temperature, Decimal(sample.temperature)) for sample in samples if sample.temperature]
    low = min(values, key=lambda item: item[1])[0]
    high = max(values, key=lambda item: item[1])[0]
    return {"rows": len(samples), "min_c": low, "max_c": high}


def write_site(directory: Path, report: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for local in (ROOT / "web").iterdir():
        if local.is_file():
            shutil.copyfile(local, directory / local.name)
    (directory / "reports.json").write_text(json.dumps(report, indent=2) + "\n")


def write_download(directory: Path, log: LabLog) -> None:
    result = replay(case_rows(log, "mote1"), "fixed")
    path = directory / "mote1-fixed.jsonl"
    with path.open("w", encoding="utf-8") as handle:
        for row in result["observations"]:
            handle.write(json.dumps(_public_row(row), separators=(",", ":")) + "\n")


def main() -> None:
    cli = ArgumentParser(description="Replay Intel Lab mote samples through the C11 host.")
    cli.add_argument("--scenario", choices=CASES, default="mote1")
    cli.add_argument("--build", choices=sorted(MODES), default="fixed")
    cli.add_argument("--web-output", type=Path)
    args = cli.parse_args()
    log = load()
    if args.web_output:
        report = build_report(log)
        write_site(args.web_output, report)
        write_download(args.web_output, log)
        return
    result = replay(case_rows(log, args.scenario), args.build)
    print(json.dumps({
        "scenario": args.scenario,
        "build": args.build,
        "polls": len(result["observations"]),
        "degraded_polls": result["degraded_polls"],
        "first_violation_ms": result["first_violation_ms"],
    }, indent=2))


if __name__ == "__main__":
    main()
