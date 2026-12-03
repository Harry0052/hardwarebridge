#include "monitor.h"
outcome_t monitor_poll(monitor_t *s, sensor_poll_fn read, void *context, uint32_t tick_ms, bool late_fault) {
  reading_t obs = read(context, tick_ms);
  if (obs.status == RECORDED && (obs.deci_c < -600 || obs.deci_c > 600)) obs.status = OUT_OF_RANGE;
  bool accepted = obs.status == RECORDED;
  if (!accepted) {
    s->recovery = 0;
    if (s->misses < 4) s->misses++;
    if (s->misses >= (late_fault ? 4u : 3u)) s->degraded = true;
  } else {
    s->misses = 0;
    if (s->degraded) {
      s->recovery++;
      if (s->recovery >= 2) { s->degraded = false; s->recovery = 0; }
    }
  }
  return (outcome_t){ obs, accepted, s->degraded, s->misses, s->recovery };
}
