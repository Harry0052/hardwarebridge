# HardwareBridge

[Public replay demo](https://hardwarebridge-demo.harrymalhi.chatgpt.site) · [MIT source license](LICENSE) · [Data attribution](docs/data-sources.md)

Find the first failed recovery check in a toy temperature-monitor state machine. The comparison is produced by the actual portable C code, not hard-coded demonstration numbers.

```sh
make test                       # C11 + Python 3.10+, no downloads
make demo                       # open http://localhost:8080
python3 tools/replay.py --scenario stale --build late-fault
```

```mermaid
flowchart LR
  A[Observed temperature excerpt] --> B[Scenario and virtual clock]
  B --> C[C11 sensor callback and state machine]
  B --> D[Independent Python contract oracle]
  C --> E[Compare and export JSON Lines]
  D --> E
  E --> F[Static browser evidence viewer]
```

The four automated test groups cover nominal measurements, seeded regression timing, isolated loss, two-poll recovery, output determinism and bounds. A fixed-size state structure is private to each independent process; no shared mutable state or physical device access. See [validation limits](docs/validation.md). Use this only as a non-safety-critical software exercise.

Contributions: preserve the nominal reference, include an independent oracle and add a regression test for any state transition change. Do not submit private device records.
