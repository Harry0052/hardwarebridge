#ifndef HARDWAREBRIDGE_MONITOR_H
#define HARDWAREBRIDGE_MONITOR_H
#include <stdbool.h>
#include <stdint.h>

typedef enum { RECORDED=0, MISSING=1, STALE=2, OUT_OF_RANGE=3 } reading_status;
typedef struct { int16_t deci_c; reading_status status; } reading_t;
typedef reading_t (*sensor_poll_fn)(void *context, uint32_t tick_ms);
typedef struct { unsigned misses, recovery; bool degraded; } monitor_t;
typedef struct { reading_t observed; bool accepted, degraded; unsigned streak, recovery; } outcome_t;
/* RECORDED samples are accepted only when deci_c is inside [-600, 600] (tenths of a degree Celsius). */
outcome_t monitor_poll(monitor_t *state, sensor_poll_fn read, void *context, uint32_t tick_ms, bool late_fault);
#endif
