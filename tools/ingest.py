"""Rebuild the compact station temperature-only fixture from the original UCI zip."""
from decimal import Decimal
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

STEM = "PRSA_Data_Aotizhongxin_20130301-20170228.csv"
ROOT = Path(__file__).resolve().parents[1]


def ingest(src):
    if src.stat().st_size > 20 * 1024 * 1024:
        raise ValueError("archive exceeds allowed size")
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    if digest != "b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4": raise ValueError("archive checksum does not match approved source")
    with ZipFile(src) as archive:
        nested = next((x for x in archive.namelist() if x.rstrip("/").endswith(".zip")), None)
        if nested:
            with ZipFile(io.BytesIO(archive.read(nested))) as inner:
                f = next(x for x in inner.namelist() if x.endswith(STEM) and not x.startswith("__MACOSX"))
                content = inner.read(f)
        else:
            f = next(x for x in archive.namelist() if x.endswith(STEM) and not x.startswith("__MACOSX"))
            content = archive.read(f)
    trace = []
    for row in csv.DictReader(io.StringIO(content.decode("utf-8-sig"))):
        timestamp = "{year}-{month:02}-{day:02}T{hour:02}:00".format(**{key: int(row[key]) for key in ("year","month","day","hour")})
        value = None if row["TEMP"] == "NA" else int(Decimal(row["TEMP"])*10)
        trace.append([timestamp,value])
    return {"station":"Aotizhongxin","observation_units":"tenths of a degree Celsius",
            "archive_sha256":digest,"archive_rows":len(trace),"rows":trace[:4096]}


if __name__ == "__main__":
    (ROOT/"data/temperature.json").write_text(json.dumps(ingest(Path(sys.argv[1])),separators=(",",":"))+"\n")
