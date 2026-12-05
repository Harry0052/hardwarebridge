#include "monitor.h"
#include <errno.h>
#include <inttypes.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

static reading_t sensor_from_scenario(void *context, uint32_t tick_ms) {
  (void)tick_ms;
  return *(reading_t *)context;
}

int main(int argc, char **argv) {
  if (argc != 2 || (strcmp(argv[1], "fixed") != 0 && strcmp(argv[1], "late-fault") != 0)) return 64;
  const bool faulty = strcmp(argv[1], "late-fault") == 0;
  monitor_t monitor = {0};
  uint32_t tick = 0, previous = 0;
  char line[120];
  unsigned size = 0;
  while (fgets(line, sizeof(line), stdin)) {
    char *start = line, *next = NULL;
    if (!strchr(line, '\n')) return 65;
    long values[3];
    for (unsigned i = 0; i < 3; i++) {
      errno = 0;
      values[i] = strtol(start, &next, 10);
      if (errno || next == start) return 65;
      start = next;
    }
    /* Caps match tools/replay.py: 100000 polls, replay tick <= 4e9 ms. */
    if (strcmp(start, "\n") != 0 || ++size > 100000u || values[0] <= (long)previous ||
        values[0] > 4000000000LL || values[1] < 0 || values[1] > 3 ||
        values[2] < INT16_MIN || values[2] > INT16_MAX) return 65;
    tick = (uint32_t)values[0];
    const int status = (int)values[1], value = (int)values[2];
    previous = tick;
    reading_t input = { (int16_t)value, (reading_status)status };
    outcome_t out = monitor_poll(&monitor, sensor_from_scenario, &input, tick, faulty);
    printf("{\"tick_ms\":%" PRIu32 ",\"accepted\":%s,\"degraded\":%s,\"status\":%d,\"streak\":%u,\"recovery\":%u}\n",
           tick, out.accepted ? "true" : "false", out.degraded ? "true" : "false", out.observed.status, out.streak, out.recovery);
  }
  return !ferror(stdin) && size > 0 ? 0 : 65;
}
