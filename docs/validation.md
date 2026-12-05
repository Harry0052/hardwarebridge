# Validation

These figures are recomputed by `make test` from `data/intel-lab-data.txt.gz` and from the C11 binary `build/hardwarebridge`. They are properties of this file and this program.

## File

| Check | Result |
| --- | ---: |
| SHA-256 and length | matches the pin in `tools/lablog.py` (34,422,518 bytes) |
| Gzip mtime | 2004-05-26 20:41:03 UTC |
| Rows / empty mote id / mote id outside 1–54 / roster / empty channel | 2,313,682 / 526 / 9,866 / 2,303,290 / 93,879 |
| Temperature token `122.153` | 370,196 of 2,302,918 roster readings (16.075%), the most common token |
| Next most common temperature token | `21.8112` on 16,045 rows |
| Temperature token `122.134` | 2,399 rows |
| `122.153` paired with humidity `-3.91901` | 204,010 |
| Mote 1 clock steps that move backward | 3,472 of 43,046 |

The opening pair is the largest backward step on mote 1: epoch 2 is stamped 31 March 2004 and epoch 3 is stamped 28 February 2004.

## Host

`monitor.c` accepts a `RECORDED` sample only when the integer tenth of a degree is inside [−600, 600], which is −60.0°C to 60.0°C after rounding half away from zero. Three consecutive rejects set `degraded`. Two consecutive accepts clear it. The `late-fault` build uses four rejects. A separate Python oracle implements both thresholds. The test fails if the C binary disagrees with the oracle on status, acceptance, or the degraded flag.

| Replay | Polls | Fixed-build degraded polls | First miss versus the 3-reject contract |
| --- | ---: | ---: | --- |
| Mote 1, unmodified log | 43,047 | 3,648 | none on the fixed build; late-fault build at 23,098,000 ms |
| Mote 50, unmodified log | 15,741 | 0 | none |
| Mote 45, unmodified log | 53,245 | 0 | none; 20 samples fall outside the window, never three in a row |
| Seeded missing, stale, or range on the first three mote 50 samples | 12 | pattern `false, false, true, true, false` | late-fault build at 3,000 ms |
| Seeded single missing callback | 12 | 0 | none |

On mote 1 the late-fault disagreement is the logged sample `60.1292` (deci-degrees 601), epoch 34027, stamp `2004-03-23 12:29:31.030215`. The two received samples before it are `60.5016` at epoch 34024 and `60.1586` at epoch 34025. Those three values are above the firmware window. They are a different event from the repeated `122.153` token.

The longest out-of-window run on mote 1 is 1,079 received samples. Every token in that run is `122.153`. Epochs run from 47860 to 50138, so 1,200 epoch numbers in the span are absent from the log. The logged stamps at the ends are `2004-03-28 07:46:12.588012` and `2004-03-29 02:45:16.928225`, a difference of 18 hours, 59 minutes, 4.340213 seconds.

The seeded cases rewrite the callback. The range fixture copies the real mote 1 epoch 2 token `122.153` onto mote 50's first three samples, whose logged temperature is `16.676`. Those fixtures are how the 3-reject and 4-reject builds are compared. They are not additional field failures, and they are not a model of how often a mote fails.

## What this does not establish

The C host is a software contract on a log. The run here used the system C compiler and Python 3. It did not use a Mica2Dot, a weather board, TinyOS, or a logic analyzer. The ±60.0°C window is the acceptance rule in `monitor.c`. A reading of 60.13°C fails that rule; the rule is not a calibration of the Intel lab. Replay ticks are sample positions, 1 second apart in the replay clock. They are not the mote's clock and they are not the collectors' 31-second period. No safety, control, or timing-accuracy claim follows from a green test.
