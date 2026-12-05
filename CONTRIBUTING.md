# Contributing

HardwareBridge is C11 and Python 3. Issues and pull requests are welcome.

## Run the checks

```sh
make test    # compiles the host and replays the pinned log
make site    # writes dist/ for the static demo
make demo    # serves dist/ at http://127.0.0.1:8080
```

`python3 tools/ingest.py` prints the archive fingerprint. A change to the parser should keep `make test` green. If you change a number in the README or the demo, the test that reads those strings should change with it, and the new number should come from the test run.

## Data

Do not add invented measurements, simulated traces, or private device logs. The replay file is `data/intel-lab-data.txt.gz`. Its SHA-256 is pinned in `tools/lablog.py`. Replacing it means updating the pin, `docs/data-sources.md`, and the tests together, with the source and licence written down.

The seeded missing, stale, range and isolated cases are callback fixtures on real mote 50 samples. Keep them labelled as fixtures. The range fixture must keep using a temperature token that occurs in the log.

## Code

Match the style of the file you are editing. The degraded-state rule lives in `src/monitor.c`. `tools/replay.py` has a second copy used as the oracle. If you change one, change the other and extend `tests/test_replay.py`.

The caps in `src/host.c` (100,000 polls, tick ≤ 4,000,000,000 ms) are repeated in `tools/replay.py`.

## Large file

`data/intel-lab-data.txt.gz` is about 33 MB and is marked binary in `.gitattributes`. pre-commit allows that file (`--maxkb=36000`) and rejects anything larger.

## Review

A pull request should say what changed for a reader of the demo, and should show the `make test` result when behaviour changed.
