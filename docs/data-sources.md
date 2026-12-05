# Data sources

HardwareBridge replays one public log from embedded wireless sensors. The counts below are what `tools/lablog.py` measures from the pinned file. `make test` recomputes them.

## Intel Berkeley Research lab, Mica2Dot weather boards

- **What it is.** 54 Mica2Dot motes with weather boards, deployed in the Intel Berkeley Research lab. Each mote logged epoch, temperature (°C), humidity, light (lux) and battery voltage about every 31 seconds. Collection used TinyDB on TinyOS.
- **Who collected it.** Peter Bodik, Wei Hong, Carlos Guestrin, Sam Madden, Mark Paskin and Romain Thibaux. Intel Berkeley provided the hardware. The TinyOS work of Joe Polastre and Rob Szewczyk is part of the collectors' own acknowledgement.
- **Canonical page.** <http://db.csail.mit.edu/labdata/labdata.html> (Samuel Madden; page last modified 2 June 2004). The description quoted here is from that page, retrieved via the Internet Archive because the origin host returned HTTP 502 on 4 December 2026.
- **Licence.** The collectors' page says: "Permission is granted to use or reproduce this data in any format or venue, although we request that you acknowledge our hard efforts in any published work." It also says they make no warranty of quality or accuracy. This is a reproduction grant from the collectors. It is not an OSI software licence. The HardwareBridge source code is MIT.
- **File in this repository.** `data/intel-lab-data.txt.gz`, the collectors' `data.txt.gz`.
  - Bytes: 34,422,518
  - SHA-256: `d99288c8f406ca6604d359ceaa0d8adfffa79e7095061a1e27dc4399f48c7225`
  - Gzip original name: `data.txt`
  - Gzip mtime: 2004-05-26 20:41:03 UTC (`1085604063`)
- **How this copy was obtained.** On 4 December 2026, `https://db.csail.mit.edu/labdata/data.txt.gz` failed the TLS handshake and `http://db.csail.mit.edu/labdata/data.txt.gz` returned HTTP 502. The bytes above were downloaded from the Internet Archive identity capture `https://web.archive.org/web/20210307070806id_/http://db.csail.mit.edu/labdata/data.txt.gz`. That length, 34,422,518 bytes, is the same length a public 2021 `wget` of the live host recorded. The gzip mtime is 26 May 2004, nine weeks after the deployment window.

## Parse

Each line is eight fields split on a single space:

`date  time  epoch  moteid  temperature  humidity  light  voltage`

An empty field is a missing channel. Collapsing repeated spaces shifts the columns on those rows. A mote id outside 1–54, or an empty mote id, is counted and then left out of the roster. Temperatures sent to the C host are rounded half away from zero to integer tenths of a degree (`Decimal` `ROUND_HALF_UP`).

## Measured shape of this file

| Quantity | Count |
| --- | ---: |
| Data rows | 2,313,682 |
| Rows that do not split into eight fields | 0 |
| Rows with an empty mote id | 526 |
| Rows with a mote id outside 1–54 | 9,866 |
| Roster rows (motes 1–54) | 2,303,290 |
| Rows with at least one empty channel | 93,879 |
| Roster rows with an empty temperature | 372 |
| Roster temperature readings | 2,302,918 |
| Roster rows whose temperature token is `122.153` (the most common token) | 370,196 |
| Next most common temperature token, `21.8112` | 16,045 |
| Roster rows whose temperature token is `122.134` | 2,399 |
| `122.153` rows whose humidity token is `-3.91901` | 204,010 |
| Motes with at least one `122.153` | 51 |
| Motes with none | 5, 45 and 50 |
| Logged stamp minimum | 2004-02-28 00:58:15.315133 |
| Logged stamp maximum | 2004-04-05 11:02:32.715337 |

The five file-shape counts (2,313,682 / 526 / 9,866 / 2,303,290 / 93,879) are also the ones listed for `data.txt` by the Carnegie Mellon 06-763 assignment at <https://kitchingroup.cheme.cmu.edu/f26-06763/course/assignments/a02.html>. That page was used as a cross-check of the parse, not as the source of the temperature finding. The token counts come from this repository's parser.

The collectors describe humidity as ranging from 0–100% and voltage as ranging from 2–3. On roster rows, a binary64 parse of the printed token gives 295,183 humidity values below 0, 3,901 above 100, 2,110 voltage values below 2, and 636 above 3.

Mote 1 has 43,047 received rows. Its first two are epoch 2 (`122.153`, humidity `-3.91901`, voltage `2.03397`, stamp `2004-03-31 03:38:15.757551`) and epoch 3 (`19.9884`, stamp `2004-02-28 00:59:16.02785`). The logged clock goes backward by 32 days, 2 hours, 38 minutes, 59.729701 seconds. Of the 43,046 steps between successive mote 1 rows, 3,472 move the logged clock backward.

Mote 50 has 15,741 rows, no empty temperatures, and tokens from `13.9124` to `30.9448`. Mote 5 has 35 rows and an empty temperature on every one of them.

## What is replayed

The C host sees received roster rows for motes 1, 45 and 50, in file order. Epochs on those motes are non-decreasing in the file. The replay tick is 1,000 ms times the 1-based position in that mote's received log. Missing epoch numbers are reported as gaps. They are not filled with invented polls. The collectors' "once every 31 seconds" describes the deployment. This demo does not use that period as a clock, because the motes' own stamps are not monotonic.

## Reproduce

```sh
python3 tools/ingest.py
make test
```

Both commands read `data/intel-lab-data.txt.gz` and recompute the table above. Nothing is downloaded at test time.
