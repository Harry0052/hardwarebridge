# HardwareBridge

**Live demo:** [https://harry0052.github.io/hardwarebridge/](https://harry0052.github.io/hardwarebridge/)

Earlier host: [hardwarebridge-demo.harrymalhi.chatgpt.site](https://hardwarebridge-demo.harrymalhi.chatgpt.site)

[![Host replay](https://github.com/Harry0052/hardwarebridge/actions/workflows/ci.yml/badge.svg)](https://github.com/Harry0052/hardwarebridge/actions/workflows/ci.yml)
[![MIT licence](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Language:** C11 and Python 3.

**370,196 of 2,302,918 temperature readings in the Intel Berkeley Mica2Dot log are the token `122.153` (16.075%).** It is the most common temperature token. The next is `21.8112`, on 16,045 rows. On 204,010 of the `122.153` rows the humidity token is `-3.91901`. Fifty-one of the fifty-four motes emit it. Mote 1's first sample is that pair, stamped 31 March 2004; the next epoch is 19.9884°C, stamped 28 February 2004, which is 32 days, 2:38:59.729701 earlier on the mote's clock. Source, licence and the full count table: [docs/data-sources.md](docs/data-sources.md).

![HardwareBridge demo, mote 1 trace and the 122.153 finding](docs/screenshot.png)

The C11 host replays received samples from that log. A separate Python oracle checks every transition. On the fixed build, mote 1 is degraded on **3,648 of 43,047** polls. The late-fault build, which waits for a fourth reject, first disagrees at replay tick **23,098,000 ms** on the logged sample **60.1292°C**. Mote 50 (15,741 samples, 13.9124°C to 30.9448°C) never enters the degraded state. Details and the limits of those numbers: [docs/validation.md](docs/validation.md).

```mermaid
flowchart LR
  A[Intel Lab data.txt.gz] --> B[Single-space parser]
  B --> C[Roster samples for one mote]
  C --> D[C11 monitor callback]
  C --> E[Python contract oracle]
  D --> F[Compare JSON lines]
  E --> F
  F --> G[Static page]
```

## Run

```sh
make test     # C11 host plus the Python checks. No network.
make demo     # writes dist/ and serves http://127.0.0.1:8080
python3 tools/ingest.py
python3 tools/replay.py --scenario mote1 --build late-fault
```

Needs a C11 compiler (`cc`) and Python 3.10 or newer. The web build also uses `node --check` on the page script. There are no package installs.

The seeded missing, stale, range and isolated scenarios rewrite the callback on the first samples of mote 50. The range case substitutes the logged token `122.153` from mote 1, epoch 2. They are contract fixtures. The field counts above come from the unmodified log.

## Layout

| Path | Role |
| --- | --- |
| `src/monitor.c` | Acceptance window and degraded-state rule |
| `src/host.c` | Stdin replay, JSON lines out |
| `tools/lablog.py` | Pinned archive and the measured counts |
| `tools/replay.py` | Oracle, fixtures, static site |
| `web/` | Page source copied into `dist/` |
| `docs/` | Data, validation, and this screenshot |

## Licence

Code is [MIT](LICENSE). The mote log is included under the collectors' reproduction grant; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
