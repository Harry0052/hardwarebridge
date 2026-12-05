"""Verify the pinned Intel Lab archive and print the measured counts."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.lablog import ARCHIVE_SHA256, load


def main() -> None:
    log = load()
    stats = log.stats
    json.dump(
        {
            "archive_sha256": ARCHIVE_SHA256,
            "rows": stats.rows,
            "blank": stats.blank,
            "bad_width": stats.bad_width,
            "empty_mote": stats.empty_mote,
            "mote_outside": stats.mote_outside,
            "roster": stats.roster,
            "empty_channel": stats.empty_channel,
            "temperature_readings": stats.temperature_readings,
            "exact_122153": stats.exact_122153,
            "exact_122134": stats.exact_122134,
            "pair_122153_humidity_-3.91901": stats.pair_122153_humidity,
            "motes_with_exact_122153": stats.motes_with_exact,
            "stamp_min": stats.stamp_min,
            "stamp_max": stats.stamp_max,
        },
        sys.stdout,
        indent=2,
    )
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
