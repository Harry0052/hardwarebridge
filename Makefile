CC ?= cc
CFLAGS := -std=c11 -pedantic -Wall -Wextra -Werror -O2
.PHONY: demo test
build/hardwarebridge: src/monitor.h src/monitor.c src/host.c
	mkdir -p build
	$(CC) $(CFLAGS) src/monitor.c src/host.c -o $@
test: build/hardwarebridge
	python3 -m unittest discover -s tests -v
demo: test
	python3 tools/replay.py --web-output dist
	python3 -m http.server 8080 --directory dist
